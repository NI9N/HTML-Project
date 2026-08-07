"""引擎 · 测量模块：输入视频 → 球逐帧轨迹 ball_track.jsonl
只做球检测 + 球场标定，不做姿态/球员/音频（那部分对单人高远球场景是冗余的，CPU 上也慢）。
复用 Good-Badminton 的 ShuttlecockTracker + CourtMapper + 球 YOLO 模型。
"""
import argparse
import json
import os
import sys
import time

GB_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "Good-Badminton"))
sys.path.insert(0, GB_ROOT)

os.environ.setdefault(
    "YOLO_CONFIG_DIR",
    os.path.join(os.environ.get("TEMP", "/tmp"), "good-badminton-ultralytics"),
)

import cv2  # noqa: E402
from ultralytics import YOLO  # noqa: E402
from badminton_analysis.court.mapper import CourtMapper, resolve_court_corners  # noqa: E402
from badminton_analysis.detection.shuttlecock import ShuttlecockTracker  # noqa: E402

CORNERS_FILE = "court_annotations.txt"


def load_corners(save_dir, frame):
    """优先复用已有标定，否则 headless 自动检测球场四角。"""
    annot = os.path.join(save_dir, CORNERS_FILE)
    if os.path.exists(annot):
        line = open(annot, encoding="utf-8").readline().strip()
        corners = eval(line.split("=", 1)[1])
        if corners and len(corners) == 4:
            return corners
    corners, _, _ = resolve_court_corners(frame)
    if corners is None or len(corners) != 4:
        raise RuntimeError("球场四角自动检测失败：请提供 %s（格式 corners=[(x,y)x4]）" % annot)
    return corners


def main():
    ap = argparse.ArgumentParser(description="引擎 · 测量模块：球跟踪")
    ap.add_argument("--video", required=True, help="输入视频路径")
    ap.add_argument("--output-dir", default=None, help="输出目录，默认 outputs/<视频名>")
    ap.add_argument("--ball-model", default=os.path.join(GB_ROOT, "weights", "yolo11s-ball.pt"))
    ap.add_argument("--conf", type=float, default=0.18)
    args = ap.parse_args()

    if not os.path.exists(args.video):
        raise SystemExit("输入视频不存在：" + args.video)
    if not os.path.exists(args.ball_model):
        raise SystemExit("球检测模型不存在：" + args.ball_model)

    video_name = os.path.splitext(os.path.basename(args.video))[0]
    save_dir = args.output_dir or os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "outputs", video_name
    )
    os.makedirs(save_dir, exist_ok=True)

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit("无法打开视频：" + args.video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        raise SystemExit("无法读取视频 FPS")
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    # 球场标定（用第一帧做模板）
    ok, first = cap.read()
    if not ok:
        raise SystemExit("视频为空")
    corners = load_corners(save_dir, first)
    court_mapper = CourtMapper(corners)
    print("[measure] corners =", corners)

    # 球跟踪器
    yolo_ball = YOLO(args.ball_model)
    tracker = ShuttlecockTracker(yolo_ball_model=yolo_ball, show_trajectory=False)

    track = []
    frame_idx = 0
    t0 = time.time()
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame_idx += 1
        px = tracker.detect_ball(frame, conf=args.conf)
        tracker.update_trajectory(px)
        if tracker.last_detection.get("accepted"):
            x, y = px
            court = court_mapper.image_to_court((x, y))
            track.append({
                "frame": frame_idx,
                "t": round(frame_idx / fps, 6),
                "image": [float(x), float(y)],
                "court": [float(court[0]), float(court[1])],
                "conf": tracker.last_detection.get("confidence"),
            })
        if frame_idx % 100 == 0:
            print("[measure] %d/%d frames, accepted=%d" % (frame_idx, total, len(track)))
    cap.release()

    track_path = os.path.join(save_dir, "ball_track.jsonl")
    with open(track_path, "w", encoding="utf-8") as f:
        for rec in track:
            f.write(json.dumps(rec, ensure_ascii=False))
            f.write("\n")

    # 标定信息落盘，供后续分析复用
    with open(os.path.join(save_dir, CORNERS_FILE), "w", encoding="utf-8") as f:
        f.write("corners=%s\n" % (corners,))

    print("[measure] 完成：%d 帧，%d 个有效球位置 → %s（%.1fs）" % (frame_idx, len(track), track_path, time.time() - t0))


if __name__ == "__main__":
    main()
