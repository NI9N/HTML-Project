"""交互式球场标定：弹窗显示视频指定帧，点球场四角 → court_annotations.txt
点任意顺序的四个角，自动归类为 远左/远右/近右/近左（对应球场坐标 [0,0]/[W,0]/[W,L]/[0,L]）。
操作：点满4角后按 S 保存，ESC 清空重来。
"""
import argparse
import os
import sys

import cv2


def main():
    ap = argparse.ArgumentParser(description="交互式球场四角标定")
    ap.add_argument("--video", required=True, help="输入视频路径")
    ap.add_argument("--frame", type=int, default=0, help="用第几帧做模板（默认0）")
    ap.add_argument("--output", default=None, help="输出 court_annotations.txt 路径")
    args = ap.parse_args()

    video_name = os.path.splitext(os.path.basename(args.video))[0]
    save_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "outputs", video_name)
    out_path = args.output or os.path.join(save_dir, "court_annotations.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    cap = cv2.VideoCapture(args.video)
    cap.set(cv2.CAP_PROP_POS_FRAMES, args.frame)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise SystemExit("读帧失败: %s" % args.video)
    img = frame.copy()

    clicks = []

    def on_mouse(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            clicks.append((x, y))
            print("[annotate] %d/4 (%d, %d)" % (len(clicks), x, y))

    win = "标注球场四角 - 点4个角后按 S 保存, ESC 重来"
    cv2.namedWindow(win)
    cv2.setMouseCallback(win, on_mouse)
    print("[annotate] 依次点击球场的四个角（任意顺序）。用第 %d 帧做模板。" % args.frame)

    saved = False
    while True:
        disp = img.copy()
        for i, (x, y) in enumerate(clicks):
            cv2.circle(disp, (x, y), 7, (0, 0, 255), -1)
            cv2.putText(disp, str(i + 1), (x + 10, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.imshow(win, disp)
        k = cv2.waitKey(1) & 0xFF
        if len(clicks) >= 4 and (k == ord("s") or k == ord("S") or k == 13):
            saved = True
            break
        if k == 27:
            clicks = []
            print("[annotate] 已清空，重新点")
        if len(clicks) > 4:
            clicks = clicks[:4]
    cv2.destroyAllWindows()
    if not saved:
        print("[annotate] 取消，未保存")
        sys.exit(1)

    # 归类：y 小的两个为远角（画面高处），y 大的两个为近角；同组内按 x 分左右
    by_y = sorted(clicks, key=lambda p: p[1])
    far, near = sorted(by_y[:2], key=lambda p: p[0]), sorted(by_y[2:], key=lambda p: p[0])
    far_l, far_r = far
    near_l, near_r = near
    corners = [far_l, far_r, near_r, near_l]  # 对应球场 [0,0][W,0][W,L][0,L]

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("corners=%s\n" % (corners,))
    print("[annotate] 已保存: %s" % out_path)
    print("[annotate] corners = %s" % (corners,))


if __name__ == "__main__":
    main()
