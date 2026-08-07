"""诊断：demo1 段式弹道拟合——每个 f 的相机高、每拍最优 rms/速度/拟合失败原因"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_ball as ab

SAVE = r"E:\Hello World\项目测试\02--羽毛球\引擎MVP\outputs\demo1"
CW, CL = 5.18, 13.4
recs = ab.load_track(os.path.join(SAVE, "ball_track.jsonl"))
corners, mid = ab.read_corners_and_mid(SAVE)
img_w, img_h = 1280, 720

# 每个 f 的相机高
print("=== f → 相机高 H ===")
for f in [800, 1000, 1400, 1800, 2200, 2919, 3600, 4200, 6000]:
    p = ab._pose_for(corners, img_w, img_h, f, CW, CL)
    print("f=%5d H=%7.1f C_xy=%s" % (f, p["H"] if p else -1,
                                      ("(%.1f,%.1f)" % tuple(p["C_xy"])) if p and p["C_xy"] else "-"))

ispeeds = ab.image_speeds(recs)
shots = ab.detect_shots(recs, ispeeds)
print("\n=== 每拍拟合 ===")
f0 = 2919.0
for idx, si in enumerate(shots):
    si_next = shots[idx + 1] if idx + 1 < len(shots) else None
    r = recs[si]
    fit = ab.ballistic_exit_speed(recs, si, si_next, corners, img_w, img_h,
                                  ab.CONTACT_HEIGHT_M, f0, CW, CL, 120.0)
    if fit is None:
        print("S%02d t=%.2f img=(%d,%d) → None" % (idx + 1, r["t"], r["image"][0], r["image"][1]))
        continue
    spd, theta = fit
    vx, vy, vz, k, f = theta
    # 该 theta 的 rms
    times, obs = [], []
    seen = set()
    t0 = r["t"]
    t_end = t0 + ab.FIT_T_END_CAP
    if si_next is not None:
        t_end = min(t_end, recs[si_next]["t"] - 0.2)
    for j in range(si, len(recs)):
        t = recs[j]["t"]
        if t >= t_end:
            break
        if t < t0:
            continue
        px = tuple(recs[j]["image"])
        if px in seen:
            continue
        seen.add(px)
        times.append(t - t0)
        obs.append(np.array(px, dtype=float))
    times = np.array(times)
    obs = np.array(obs)
    pose, pts = ab._ballistic_positions(theta, np.array(r["image"], dtype=float),
                                        ab.CONTACT_HEIGHT_M, times, corners, img_w, img_h, CW, CL)
    pr = ab._reproj(pose, pts)
    rms = float(np.sqrt(np.mean((pr - obs) ** 2)))
    print("S%02d t=%.2f spd=%5.1f m/s(%4.0f km/h) rms=%6.1f px n=%d T=%.2f vz=%5.1f k=%.2f f=%5d" % (
        idx + 1, r["t"], spd, spd * 3.6, rms, len(times), float(times[-1]), vz, k, f))
