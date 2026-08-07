"""引擎 · 分析模块：ball_track.jsonl → 击球点/出拍速度/落点 → session_result.json（测量部分）

测量原理（第一性）：
- 球场 homography 是「地面平面」映射；空中的球投影到地面会被放大 H/(H-h) 倍（H=相机高, h=球高），
  球越接近相机地平线越爆（实测高球 court 坐标会飞到 -20m 外，球场才 13.4m 长）。
  所以地面投影只用于「贴地」的落点，空中球一概不用它算速度/位置。
- 出拍速度：单应把相机位姿固定到只剩焦距 f 一个自由度（Zhang 自解在本机位病态），
  把 f 与弹道参数一起做非线性最小二乘——球在重力+线性阻力下的整段像素弧本身就是标定物
  （与 MonoTrack 同思路）。拟合段 = 上一拍到下一拍接触的完整飞行弧（比赛/训练里球不必然
  落地，可能被回击），不做落点假设。
- 落点/到位率：由拟合弹道外推球落地(z=0)的场地位置（物理预测），不是图像速度启发式。
- 击球侧别用「接触点场地坐标 vs 网线」判定，不受高度失真影响。
"""
import argparse
import json
import math
import os

import cv2
import numpy as np

MIN_IMG_SPEED = 400         # 击球检测最小图像速度 px/s
NMS_WINDOW_FRAMES = 12      # 同一拍局部最大值的抑制窗口
SPEED_CAP_MS = 120.0        # 初速超 432km/h 视为拟合失败（远超羽毛球记录上限）
REPROJ_MAX_PX = 8.0         # 弹道拟合再投影 RMS 超此值视为未收敛 → None
COURT_LENGTH = 13.4         # 全场长度 m（单双打一致）
COURT_WIDTH = 6.1           # 默认双打边线宽 m；单打场地 5.18，用 --court-width 覆盖
FIT_T_END_CAP = 2.6         # 拟合段最长飞行时间 s
FIT_MIN_FRAMES = 6          # 拟合至少需要的轨迹帧数
FOCAL_RANGE = (1000.0, 6000.0)
DRAG_K_RANGE = (0.10, 0.80)
F_STARTS = [1000.0, 1400.0, 1800.0, 2200.0, 2600.0, 3000.0, 3600.0, 4200.0]  # 焦距多起点
K_STARTS = [0.18, 0.35, 0.55]   # 阻力系数多起点
NET_Y = COURT_LENGTH / 2.0
DEEP_DIST_M = 1.5
MID_DIST_M = 3.5
CONTACT_HEIGHT_M = 2.5      # 高远球击球点高度默认估值（可 --contact-height 覆盖）


def load_track(path):
    recs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs


def read_corners_and_mid(save_dir):
    """读取 court_annotations.txt，返回 (corners, mid_height)。"""
    path = os.path.join(save_dir, "court_annotations.txt")
    corners, mid = None, None
    if os.path.exists(path):
        lines = [l.strip() for l in open(path, encoding="utf-8") if l.strip()]
        for line in lines:
            if line.startswith("corners="):
                corners = eval(line.split("=", 1)[1])
            elif line.startswith("mid_height="):
                mid = eval(line.split("=", 1)[1])
    return corners, mid


def estimate_camera_pose(corners, img_w, img_h, contact_h=CONTACT_HEIGHT_M,
                         court_w=COURT_WIDTH, court_l=COURT_LENGTH):
    """从 homography 反解相机位姿（K, R, t, C, H）与高度修正因子。

    返回 dict：H=相机高(m), K, R, t, C(相机在场地系坐标), factor=(H-h)/H。
    解不出/异常时 H 用 fallback，factor 用 0.7。
    """
    fallback_H = 8.0
    Hm = None
    try:
        court_pts = np.array([[0, 0], [court_w, 0], [court_w, court_l], [0, court_l]], dtype=np.float32)
        img_pts = np.array(corners, dtype=np.float32)
        Hm, _ = cv2.findHomography(court_pts, img_pts)
        cx, cy = img_w / 2.0, img_h / 2.0
        h1, h2, h3 = Hm[:, 0], Hm[:, 1], Hm[:, 2]

        def rcomp(h):
            return np.array([h[0] - cx * h[2], h[1] - cy * h[2], h[2]])

        r1n, r2n = rcomp(h1), rcomp(h2)
        u1, v1, w1 = r1n
        u2, v2, w2 = r2n
        f2s = []
        if abs(w1 * w2) > 1e-9:
            f2 = -(u1 * u2 + v1 * v2) / (w1 * w2)
            if f2 > 0:
                f2s.append(f2)
        if abs(w1 ** 2 - w2 ** 2) > 1e-9:
            f2 = -(u1 ** 2 + v1 ** 2 - u2 ** 2 - v2 ** 2) / (w1 ** 2 - w2 ** 2)
            if f2 > 0:
                f2s.append(f2)
        if not f2s:
            raise ValueError("no focal")
        f = math.sqrt(sum(f2s) / len(f2s))
        K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1.0]])
        Ki = np.linalg.inv(K)
        r1 = Ki @ h1
        r2 = Ki @ h2
        t = Ki @ h3
        s = (np.linalg.norm(r1) + np.linalg.norm(r2)) / 2
        if s < 1e-6:
            raise ValueError("bad scale")
        r1n, r2n, tn = r1 / s, r2 / s, t / s
        r3 = np.cross(r1n, r2n)
        r3 /= np.linalg.norm(r3)
        R = np.column_stack([r1n, r2n, r3])
        C = -R.T @ tn
        H = abs(C[2])
        if not (2.0 <= H <= 15.0):
            H = fallback_H
            R = t = C = None  # 位姿不可信，只给因子
    except Exception:
        H = fallback_H
        R = t = C = None
    factor = max(0.2, min(1.0, (H - contact_h) / H))
    Hinv = np.linalg.inv(Hm) if Hm is not None else None
    C_xy = [float(C[0]), float(C[1])] if C is not None else None
    return {"H": H, "K": K if "K" in dir() else None, "R": R, "t": tn if R is not None else None,
            "C": C, "Hinv": Hinv, "C_xy": C_xy, "factor": factor}


def ground_at_height(pose, pixel, h):
    """求图像像素对应「高度 h 处球」的真实地面位置 (x, y) 米。

    P=逆 homography 把球像素映射到地面交点（被高度放大的位置），C_xy=相机足点。
    球沿射线在 z=h 处，其地面正投影 G 是 P 与 C_xy 的加权平均：
    G = (h/H)·C_xy + (1 - h/H)·P_xy，H=相机高。h=0 时 G=P（球贴地，homography 精确）。
    """
    Hinv = pose.get("Hinv")
    C_xy = pose.get("C_xy")
    H = pose.get("H")
    if Hinv is None or C_xy is None or H is None or H <= h:
        return None
    s = Hinv @ np.array([pixel[0], pixel[1], 1.0])
    if abs(s[2]) < 1e-9:
        return None
    P = [s[0] / s[2], s[1] / s[2]]
    lam = 1.0 - h / H
    return [lam * P[0] + (1.0 - lam) * C_xy[0], lam * P[1] + (1.0 - lam) * C_xy[1]]


def image_speeds(recs):
    out = [0.0] * len(recs)
    for i in range(1, len(recs)):
        p0, p1 = recs[i - 1]["image"], recs[i]["image"]
        dt = recs[i]["t"] - recs[i - 1]["t"]
        out[i] = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / dt if dt > 0 else 0.0
    return out


def detect_shots(recs, ispeeds):
    """图像速度局部最大值 + NMS → 每拍一个代表帧（图像速度不受高度失真影响）。"""
    n = len(recs)
    used = [False] * n
    order = sorted(range(n), key=lambda i: ispeeds[i], reverse=True)
    shots = []
    for i in order:
        if used[i] or ispeeds[i] < MIN_IMG_SPEED:
            continue
        lo, hi = max(0, i - NMS_WINDOW_FRAMES), min(n, i + NMS_WINDOW_FRAMES)
        if any(used[j] for j in range(lo, hi)):
            continue
        used[i] = True
        shots.append(i)
    shots.sort()
    return shots


def project_court_point(pose, X):
    """3D 球场坐标 (x, y, z) → 图像像素。X 为 np.array([x, y, z])。"""
    K, R, t = pose.get("K"), pose.get("R"), pose.get("t")
    if K is None or R is None or t is None:
        return None
    p = K @ (R @ X + t)
    if abs(p[2]) < 1e-9:
        return None
    return p[:2] / p[2]


def pose_for_focal(corners, img_w, img_h, f, court_w=COURT_WIDTH, court_l=COURT_LENGTH):
    """给定焦距 f 重建相机位姿（Zhang 分解）。单应只固定到 f 一个自由度，
    这里显式给定 f，得到一致的 K/R/t/C。f 明显越界时返回 None。"""
    if not (FOCAL_RANGE[0] <= f <= FOCAL_RANGE[1]):
        return None
    court_pts = np.array([[0, 0], [court_w, 0], [court_w, court_l], [0, court_l]],
                         dtype=np.float32)
    img_pts = np.array(corners, dtype=np.float32)
    Hm, _ = cv2.findHomography(court_pts, img_pts)
    cx, cy = img_w / 2.0, img_h / 2.0
    K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1.0]])
    Ki = np.linalg.inv(K)
    r1 = Ki @ Hm[:, 0]
    r2 = Ki @ Hm[:, 1]
    t = Ki @ Hm[:, 2]
    s = (np.linalg.norm(r1) + np.linalg.norm(r2)) / 2
    if s < 1e-6:
        return None
    r1n, r2n, tn = r1 / s, r2 / s, t / s
    r3 = np.cross(r1n, r2n)
    norm = np.linalg.norm(r3)
    if norm < 1e-9:
        return None
    r3 /= norm
    R = np.column_stack([r1n, r2n, r3])
    C = -R.T @ tn
    return {"K": K, "R": R, "t": tn, "C": C,
            "Hinv": np.linalg.inv(Hm), "C_xy": [float(C[0]), float(C[1])], "H": float(abs(C[2]))}


_pose_cache = {}


def _pose_for(corners, img_w, img_h, f, court_w, court_l):
    """按焦距查缓存重建相机位姿（同视频的 corners/w/h 固定，位姿只随 f 变化）。"""
    key = (tuple(map(tuple, corners)), img_w, img_h, f, court_w, court_l)
    if key not in _pose_cache:
        _pose_cache[key] = pose_for_focal(corners, img_w, img_h, f, court_w, court_l)
    return _pose_cache[key]


def _ballistic_positions(theta, t0_pix, contact_h, times, corners, img_w, img_h, court_w, court_l):
    """线性阻力弹道：接触点 contact_h 高处、[vx,vy,vz] 初速 → 各时刻世界点 (x,y,z)。"""
    vx, vy, vz, k, f = theta
    pose = _pose_for(corners, img_w, img_h, f, court_w, court_l)
    if pose is None:
        return None, None
    tp = ground_at_height(pose, t0_pix, contact_h)
    if tp is None:
        return None, None
    x0, y0 = tp[0], tp[1]
    g = 9.8
    ek = np.exp(-k * times)
    xs = x0 + (vx / k) * (1 - ek)
    ys = y0 + (vy / k) * (1 - ek)
    zs = contact_h + (vz / k) * (1 - ek) - (g / k) * (times - (1 - ek) / k)
    return pose, np.stack([xs, ys, zs], axis=1)


def _reproj(pose, pts):
    pr = [project_court_point(pose, X) for X in pts]
    if any(p is None for p in pr):
        return None
    return np.array(pr)


def _make_residual(times, obs, t0_pix, contact_h, corners, img_w, img_h, court_w, court_l):
    """残差 = 像素再投影误差 + 不穿地软惩罚（z_min<0 时）。"""
    def res(theta):
        pose, pts = _ballistic_positions(theta, t0_pix, contact_h, times, corners,
                                         img_w, img_h, court_w, court_l)
        if pose is None:
            return None
        pr = _reproj(pose, pts)
        if pr is None:
            return None
        r = pr - obs
        z_min = float(np.min(pts[:, 2]))
        return np.concatenate([r.reshape(-1), [max(0.0, -z_min) * 8.0]])
    return res


def _gn(res, theta0, n_iter=25):
    theta = theta0.copy()
    for _ in range(n_iter):
        rr = res(theta)
        if rr is None:
            return None
        if float(np.sqrt(np.mean(rr * rr))) < 1e-4:
            break
        eps = np.array([1e-3, 1e-3, 1e-3, 1e-3, 10.0])
        J = np.zeros((len(rr), 5))
        for k2 in range(5):
            thp = theta.copy()
            thp[k2] += eps[k2]
            rp = res(thp)
            if rp is None:
                return None
            J[:, k2] = (rp - rr) / eps[k2]
        try:
            delta = -np.linalg.lstsq(J, rr, rcond=None)[0]
        except np.linalg.LinAlgError:
            break
        theta += np.clip(delta, [-60, -60, -60, -0.3, -800], [60, 60, 60, 0.3, 800])
        theta[3] = min(max(theta[3], DRAG_K_RANGE[0]), DRAG_K_RANGE[1])
        theta[4] = min(max(theta[4], FOCAL_RANGE[0]), FOCAL_RANGE[1])
        if theta[2] < 0.05:
            theta[2] = 0.05
    return theta


def ballistic_exit_speed(recs, si, si_next, corners, img_w, img_h, contact_h,
                         f0, court_w=COURT_WIDTH, court_l=COURT_LENGTH, speed_cap=SPEED_CAP_MS):
    """整段（接触→下一拍接触）弹道拟合 → (初速 m/s, theta) 或 None。

    比赛/训练里球不必然落地（可能被对手/自己回击），所以拟合段 = 上一拍到下一拍的
    完整飞行弧，不做落点假设。单应把相机位姿固定到只剩焦距 f 一个自由度（Zhang 自解
    在本机位病态），故把 f 与 [vx,vy,vz,k] 一起非线性最小二乘——球在重力+线性阻力下的
    整段像素弧本身就是标定物（与 MonoTrack 同思路）。vz 初值用顶点时间（vz≈g·t_ap），
    vx/vy 初值用接触→下一拍接触的场地位移；多起点 (f,k) 跳出病态局部解。最终再投影
    RMS 超限 / 初速超限 → None（报告显示 —，宁可没有不可信数据）。
    """
    if si_next is not None and si_next <= si + 2:
        return None
    t0 = recs[si]["t"]
    t_end = t0 + FIT_T_END_CAP
    if si_next is not None:
        t_end = min(t_end, recs[si_next]["t"] - 0.2)
    times, obs = [], []
    seen = set()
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
    if len(times) < FIT_MIN_FRAMES:
        return None
    times = np.array(times)
    obs = np.array(obs)
    T = float(times[-1])
    if T < 0.25 or T > 4.0:
        return None

    t0_pix = np.array(recs[si]["image"], dtype=float)
    # 顶点时间（段内图像 y 最小帧），vz 初值来源
    apex_j = si
    for j in range(si, min(len(recs), si + 400)):
        if recs[j]["t"] >= t_end:
            break
        if recs[j]["image"][1] < recs[apex_j]["image"][1]:
            apex_j = j
    t_ap = max(0.15, recs[apex_j]["t"] - t0)
    g = 9.8

    # 下一拍接触点场地位置（vx/vy 初值方向 + 段长参考）
    gt_next = None
    if si_next is not None:
        pose_n = _pose_for(corners, img_w, img_h, f0, court_w, court_l)
        if pose_n is not None:
            gt_next = ground_at_height(pose_n, np.array(recs[si_next]["image"], dtype=float), contact_h)

    best, best_rms = None, float("inf")
    for f in F_STARTS:
        pose_s = _pose_for(corners, img_w, img_h, f, court_w, court_l)
        if pose_s is None:
            continue
        tp = ground_at_height(pose_s, t0_pix, contact_h)
        if tp is None:
            continue
        x0, y0 = tp[0], tp[1]
        if gt_next is not None:
            dx, dy = gt_next[0] - x0, gt_next[1] - y0
        else:
            dx, dy = 0.0, 0.0
        bump = 0.35 * T / (1 - math.exp(-0.35 * T))
        for k0 in K_STARTS:
            vx = (dx / T) * bump if (dx or dy) else 0.0
            vy = (dy / T) * bump if (dx or dy) else 0.0
            vz = max(g * t_ap * 1.15, 2.0)  # 略上抬，保证阻力衰减后仍够到顶点
            res = _make_residual(times, obs, t0_pix, contact_h, corners, img_w, img_h, court_w, court_l)
            theta = _gn(res, np.array([vx, vy, vz, k0, f], dtype=float))
            if theta is None:
                continue
            # 鲁棒：去掉 >max(3×中位,6px) 的外点后重拟合一次
            pose, pts = _ballistic_positions(theta, t0_pix, contact_h, times, corners,
                                             img_w, img_h, court_w, court_l)
            pr = _reproj(pose, pts)
            if pr is not None:
                per = np.sqrt(np.sum((pr - obs) ** 2, axis=1))
                med = float(np.median(per))
                keep = per <= max(3.0 * med, 6.0)
                if 0 < keep.sum() < len(per):
                    res2 = _make_residual(times[keep], obs[keep], t0_pix, contact_h,
                                          corners, img_w, img_h, court_w, court_l)
                    theta = _gn(res2, theta)
            pose, pts = _ballistic_positions(theta, t0_pix, contact_h, times, corners,
                                             img_w, img_h, court_w, court_l)
            pr = _reproj(pose, pts)
            if pr is None:
                continue
            rms = float(np.sqrt(np.mean((pr - obs) ** 2)))
            if rms < best_rms:
                best_rms = rms
                best = theta
    if best is None:
        return None
    if best_rms > REPROJ_MAX_PX:
        return None
    speed = math.sqrt(best[0] ** 2 + best[1] ** 2 + best[2] ** 2)
    if speed <= 0 or speed > speed_cap:
        return None
    return speed, best


def predict_landing(theta, t0_pix, contact_h, corners, img_w, img_h, court_w, court_l, max_t=6.0):
    """由拟合弹道外推球落地(z=0)的场地位置 (x, y) 与飞行时间 t，超时未落地 → None。

    与击球点/球速同一条弹道，落点/到位率 = 物理预测，不用图像速度启发式。
    """
    vx, vy, vz, k, f = theta
    pose = _pose_for(corners, img_w, img_h, f, court_w, court_l)
    if pose is None:
        return None
    tp = ground_at_height(pose, t0_pix, contact_h)
    if tp is None:
        return None
    x0, y0 = tp[0], tp[1]
    g = 9.8

    def zt(t):
        ek = math.exp(-k * t)
        return contact_h + (vz / k) * (1 - ek) - (g / k) * (t - (1 - ek) / k)

    lo, hi = 0.05, max_t
    if zt(hi) > 0:
        return None
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if zt(mid) > 0:
            lo = mid
        else:
            hi = mid
    t = 0.5 * (lo + hi)
    ek = math.exp(-k * t)
    return x0 + (vx / k) * (1 - ek), y0 + (vy / k) * (1 - ek), t


def landing_anchored_exit_speed(contact_court, land_court, flight_t, contact_h,
                                k=0.5, g=9.8, drag_range=(0.30, 0.70)):
    """免标定落点锚定出拍速度：由 (击球点地面坐标, 落点地面坐标, 飞行时间, 击球高, 阻力) 闭式反演。

    适用于任何「贴地落点」可测的球（训练多球/回合终结杀球）。落点用地面 homography（可靠），
    击球点用球员站位（杀球=脚下）或击球瞬间球的地面投影。相机位姿、焦距、镜头畸变全部绕开。

    线性阻力下球在 t 时刻位移：x = v·(1-e^{-kt})/k。反演：
      vx = R·k/(1-e^{-kT})
      vz = (g/k·(T-(1-e^{-kT})/k) - h0)·k/(1-e^{-kT})
    返回 (speed_ms, vx, vz)，并对 k 在 drag_range 内做敏感性，附速度范围 (min_speed, max_speed)。
    """
    R = math.hypot(land_court[0] - contact_court[0], land_court[1] - contact_court[1])
    if R <= 0 or flight_t <= 0.05 or contact_h <= 0:
        return None

    def solve(kk):
        ek = math.exp(-kk * flight_t)
        denom = 1.0 - ek
        if denom <= 1e-9:
            return None
        vx = R * kk / denom
        vz = (g / kk * (flight_t - (1 - ek) / kk) - contact_h) * kk / denom
        return (math.hypot(vx, vz), vx, vz)

    r = solve(k)
    if r is None:
        return None
    speeds = [solve(kk)[0] for kk in drag_range if solve(kk)]
    lo, hi = (min(speeds), max(speeds)) if speeds else (r[0], r[0])
    return {
        "range_m": R,
        "flight_s": flight_t,
        "contact_h": contact_h,
        "drag_k": k,
        "speed_ms": r[0],
        "speed_kmh": r[0] * 3.6,
        "vx_ms": r[1],
        "vz_ms": r[2],
        "speed_kmh_range": (lo * 3.6, hi * 3.6),
    }


def depth_of(land_y):
    land_y = min(max(land_y, 0.0), COURT_LENGTH)
    return min(land_y, COURT_LENGTH - land_y)


def zone_of(depth):
    if depth <= DEEP_DIST_M:
        return "deep"
    if depth <= MID_DIST_M:
        return "mid"
    return "short"


def land_label(zone):
    return {"deep": "后场", "mid": "中场", "short": "前场"}[zone]


def imwrite_unicode(path, img):
    """cv2.imwrite 不支持非 ASCII 路径（Windows 静默失败），用 imencode+字节写绕开。"""
    ok, buf = cv2.imencode(os.path.splitext(path)[1], img)
    if ok:
        with open(path, "wb") as f:
            f.write(buf.tobytes())
    return ok


def grab_contact_frames(video_path, recs, shots, frames_dir):
    os.makedirs(frames_dir, exist_ok=True)
    cap = cv2.VideoCapture(video_path)
    paths = []
    for idx, si in enumerate(shots):
        cap.set(cv2.CAP_PROP_POS_FRAMES, recs[si]["frame"] - 1)
        ok, frame = cap.read()
        name = "S%02d.png" % (idx + 1)
        if ok:
            imwrite_unicode(os.path.join(frames_dir, name), frame)
        paths.append(name)
    cap.release()
    return paths


def build_shots(recs, shots, screen_paths, mid_height, pose, corners, img_w, img_h, contact_h,
                court_w=COURT_WIDTH, court_l=COURT_LENGTH, speed_cap=SPEED_CAP_MS):
    f0 = pose.get("K")[0, 0] if pose.get("K") is not None else 2500.0
    out = []
    for idx, si in enumerate(shots):
        r = recs[si]
        si_next = shots[idx + 1] if idx + 1 < len(shots) else None
        fit = ballistic_exit_speed(recs, si, si_next, corners, img_w, img_h, contact_h, f0,
                                   court_w, court_l, speed_cap)
        spd = fit[0] if fit else None
        theta = fit[1] if fit else None
        land = None
        if theta is not None:
            lp = predict_landing(theta, np.array(r["image"], dtype=float), contact_h,
                                 corners, img_w, img_h, court_w, court_l)
            if lp is not None:
                land = (lp[0], lp[1])
        land_y = land[1] if land else None
        # 击球点真实地面位置（按击球高度校正高度失真）
        gt = ground_at_height(pose, r["image"], contact_h)
        near = (gt[1] > NET_Y) if gt else ((r["image"][1] > mid_height) if mid_height is not None else False)
        depth = depth_of(land_y) if land_y is not None else None
        out.append({
            "id": "S%02d" % (idx + 1),
            "t": r["t"],
            "type": "高远球" if near else "回球",
            "ballSpeed": {
                "ms": round(spd, 2) if spd is not None else None,
                "kmh": round(spd * 3.6, 1) if spd is not None else None,
            },
            "contact": {
                "xM": round(gt[0], 2) if gt else round(r["court"][0], 2),
                "yM": round(gt[1], 2) if gt else round(r["court"][1], 2),
                "heightM": contact_h if gt else None,
                "landZone": land_label(zone_of(depth)) if depth is not None else None,
                "depth": zone_of(depth) if depth is not None else None,
            },
            "screenshot": screen_paths[idx] if idx < len(screen_paths) else None,
            "confidence": r.get("conf"),
        })
    return out


def build_summary(shots):
    speeds = [s["ballSpeed"]["kmh"] for s in shots if s["ballSpeed"]["kmh"] is not None]
    player_clears = [s for s in shots if s["type"] == "高远球"]
    deeps = [s for s in player_clears if s["contact"]["depth"] == "deep"]
    return {
        "shotCount": len(player_clears),
        "detectedShots": len(shots),
        "maxSpeedKmh": round(max(speeds), 1) if speeds else 0,
        "avgSpeedKmh": round(sum(speeds) / len(speeds), 1) if speeds else 0,
        "deepClearRatio": round(len(deeps) / len(player_clears), 2) if player_clears else None,
        "avgContactHeightM": None,
    }


def main():
    ap = argparse.ArgumentParser(description="引擎 · 分析模块：球轨迹 → 击球点/球速/落点")
    ap.add_argument("--video", required=True)
    ap.add_argument("--track", required=True)
    ap.add_argument("--output-dir", default=None)
    ap.add_argument("--contact-height", type=float, default=CONTACT_HEIGHT_M)
    ap.add_argument("--court-width", type=float, default=COURT_WIDTH,
                    help="标定四角对应场地宽 m（双打 6.1 / 单打 5.18）")
    ap.add_argument("--court-length", type=float, default=COURT_LENGTH)
    ap.add_argument("--speed-cap", type=float, default=SPEED_CAP_MS,
                    help="初速上限 m/s，超过视为拟合失败（专业比赛可调高）")
    args = ap.parse_args()

    video_name = os.path.splitext(os.path.basename(args.video))[0]
    save_dir = args.output_dir or os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "outputs", video_name
    )
    frames_dir = os.path.join(save_dir, "frames")

    recs = load_track(args.track)
    if not recs:
        raise SystemExit("球轨迹为空，无法分析")
    ispeeds = image_speeds(recs)

    corners, mid_height = read_corners_and_mid(save_dir)
    if not corners:
        raise SystemExit("缺少球场标定 %s" % os.path.join(save_dir, "court_annotations.txt"))

    cap = cv2.VideoCapture(args.video)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()

    pose = estimate_camera_pose(corners, width, height, args.contact_height,
                                args.court_width, args.court_length)
    print("[analyze] 相机高 H=%.1fm，场地 %.1f×%.1fm，高度修正因子=%.2f（击球点按 %.1fm 估）" % (
        pose["H"], args.court_width, args.court_length, pose["factor"], args.contact_height))

    shots_idx = detect_shots(recs, ispeeds)
    screen_paths = grab_contact_frames(args.video, recs, shots_idx, frames_dir)

    shots = build_shots(recs, shots_idx, screen_paths, mid_height, pose, corners, width, height,
                        args.contact_height, args.court_width, args.court_length, args.speed_cap)
    summary = build_summary(shots)

    fps = recs[0]["frame"] / recs[0]["t"] if recs[0]["t"] else 30.0

    result = {
        "schemaVersion": "1.0",
        "meta": {
            "createdAt": None,
            "video": {"name": os.path.basename(args.video), "fps": round(fps, 2),
                      "durationSec": round(recs[-1]["t"], 2), "width": width, "height": height},
            "player": {},
            "camera": {"angle": "high", "distanceM": None, "heightM": round(pose["H"], 2),
                       "courtWidthM": args.court_width, "courtLengthM": args.court_length,
                       "contactHeightAssumedM": args.contact_height},
            "engine": {"name": "badminton-ai-engine", "version": "0.1.0"},
        },
        "shots": shots,
        "summary": summary,
    }
    result_path = os.path.join(save_dir, "session_result.json")
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("[analyze] 检测到 %d 拍，球员侧 %d 拍（高远球）" % (len(shots), summary["shotCount"]))
    print("[analyze] 最高 %.1f km/h，平均 %.1f km/h，到位率 %s" % (
        summary["maxSpeedKmh"], summary["avgSpeedKmh"],
        ("%.0f%%" % (summary["deepClearRatio"] * 100)) if summary["deepClearRatio"] is not None else "N/A"))
    print("[analyze] → " + result_path)


if __name__ == "__main__":
    main()
