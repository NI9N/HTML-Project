"""诊断：demo1 回合终结杀球——免标定落点锚定出拍速度
输入（视觉/Kimi 确认）：
  击球点 court=(2.30, 1.85)  @ t=32.20s（远端后场中线偏左，距底线约1.7-2m）
  落点   court=(0.78, 9.20)  @ t≈33.00s（近端中前场，左侧边线旁、前发球线之后约0.5m）
  击球高度 2.6m（原地后场头顶挥拍，非全力跳杀）
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_ball as ab

contact = (2.30, 1.85)   # 远端后场，杀球者脚下（Kimi 视觉确认）
land = (0.78, 9.20)      # 近端中前场落点（Kimi 视觉确认）
h0 = 2.6

print("=== demo1 回合终结杀球 · 免标定落点锚定出拍速度 ===")
print("击球点 court=(%.2f, %.2f)m  落点 court=(%.2f, %.2f)m" % (*contact, *land))
R = ((contact[0]-land[0])**2 + (contact[1]-land[1])**2) ** 0.5
print("水平距离 R = %.2f m" % R)

# 飞行时间：击球 t=32.20 → 落地 t≈33.00（Kimi 拼图确认触地帧），约 0.8s。
# 但球在近端前场中段已明显减速，纯重力下落段占比大；给 0.3-0.5s 三档敏感性。
print("\n--- 飞行时间敏感性（k=0.5, h0=%.1fm）---" % h0)
for T in (0.30, 0.40, 0.50, 0.80):
    r = ab.landing_anchored_exit_speed(contact, land, T, h0)
    if r is None:
        print("T=%.2fs -> 无解" % T)
        continue
    print("T=%.2fs -> v=%5.1f m/s(%4.0f km/h)  vx=%.1f vz=%.1f  [k∈0.3-0.7: %4.0f-%4.0f km/h]" % (
        T, r["speed_ms"], r["speed_kmh"], r["vx_ms"], r["vz_ms"],
        r["speed_kmh_range"][0], r["speed_kmh_range"][1]))

print("\n--- 阻力系数敏感性（T=0.40s, h0=%.1fm）---" % h0)
for k in (0.3, 0.5, 0.7):
    r = ab.landing_anchored_exit_speed(contact, land, 0.40, h0, k=k)
    print("k=%.1f -> v=%5.1f m/s(%4.0f km/h)  vx=%.1f vz=%.1f" % (
        k, r["speed_ms"], r["speed_kmh"], r["vx_ms"], r["vz_ms"]))
