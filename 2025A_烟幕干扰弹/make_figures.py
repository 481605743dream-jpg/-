# -*- coding: utf-8 -*-
"""生成论文图表并计算灵敏度/收敛性数据。"""

from __future__ import annotations

import json
import os

os.environ.setdefault("MPLCONFIGDIR", r"D:\数学建模\2025A_烟幕干扰弹\.mplcache")

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

import smoke_model as sm
import solver


BASE = r"D:\数学建模\2025A_烟幕干扰弹"
FIG = os.path.join(BASE, "figures")
os.makedirs(FIG, exist_ok=True)
os.makedirs(os.path.dirname(os.environ["MPLCONFIGDIR"]), exist_ok=True)


def load(name):
    return json.load(open(os.path.join(BASE, name), encoding="utf-8"))


def savefig(fig, name):
    path = os.path.join(FIG, name)
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print("saved", path)


def fig_3d_scene(q2):
    fig = plt.figure(figsize=(8.2, 6.2))
    ax = fig.add_subplot(111, projection="3d")
    # 目标圆柱
    th = np.linspace(0, 2 * np.pi, 60)
    for z in (0, 10):
        ax.plot(7 * np.cos(th), 200 + 7 * np.sin(th), z, color="#c0392b", lw=1.2)
    ax.plot([0, 0], [200, 200], [0, 10], color="#c0392b", lw=1.2)
    ax.scatter([0], [0], [0], marker="*", s=220, c="black", label="假目标（原点）")
    ax.scatter([0], [200], [5], marker="o", s=80, c="#c0392b", label="真目标中心")

    for mk, p0 in sm.MISSILES.items():
        p = sm.missile_pos(mk, np.linspace(0, 50, 60))
        ax.plot(p[:, 0], p[:, 1], p[:, 2], "--", color="#2980b9", lw=1.1)
        ax.scatter(*p0, s=70, c="#2980b9")
        ax.text(p0[0] + 150, p0[1], p0[2] + 80, mk, color="#2980b9")
    for dk, p0 in sm.DRONES.items():
        ax.scatter(*p0, s=55, c="#27ae60", marker="^")
        ax.text(p0[0] + 150, p0[1], p0[2] + 60, dk, color="#27ae60")

    d0 = sm.DRONES["FY1"]
    rel = np.array(q2["release"])
    det = np.array(q2["detonation"])
    u = sm.heading_uv(q2["theta"])
    fly = np.vstack([d0, d0 + 2.0 * q2["v"] * u])
    ax.plot(fly[:, 0], fly[:, 1], fly[:, 2], color="#e67e22", lw=2, label="FY1 航迹（示意）")
    ax.plot([rel[0], det[0]], [rel[1], det[1]], [rel[2], det[2]], color="#8e44ad",
            lw=2, label="Q2 弹道")
    ax.scatter(*det, s=180, c="#e74c3c", marker="o", label="Q2 起爆点")
    ax.set_xlabel("x / m"); ax.set_ylabel("y / m"); ax.set_zlabel("z / m")
    ax.set_box_aspect((1.2, 0.55, 0.5))
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("坐标系、导弹/无人机初始位置与 FY1 投放示意")
    savefig(fig, "fig1_3d_scene.png")


def fig_distance_time(q1, q2):
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6))
    for ax, res, title in zip(axes, (q1, q2), ("问题 1", "问题 2")):
        t = np.arange(0, 30, 0.02)
        mask, _ = sm.single_bomb_mask(res["mkey"], sm.DRONES[res["dkey"]],
                                      res["theta"], res["v"], res["t_rel"],
                                      res["tau"], dt=0.02)
        pm = sm.missile_pos(res["mkey"], t)
        cloud, active = sm.bomb_cloud_center(sm.DRONES[res["dkey"]],
                                             res["theta"], res["v"],
                                             res["t_rel"], res["tau"], t)
        d = sm.point_segment_distance(cloud, pm,
                                      np.broadcast_to(sm.TARGET, pm.shape))
        d[~active] = np.nan
        ax.plot(t, d, color="#2980b9", lw=1.6)
        ax.axhline(10, color="#c0392b", ls="--", lw=1.2)
        ax.axvspan(res["intervals"][0][0], res["intervals"][0][1],
                   color="#f5b041", alpha=0.35)
        ax.set_xlabel("t / s"); ax.set_ylabel("d(t) / m")
        ax.set_xlim(0, 30); ax.set_ylim(0, 120)
        ax.set_title(f"{title}：遮蔽距离 d(t) 与有效窗口", fontsize=11)
        ax.text(0.6, 0.9, f"有效时长 {res['duration']:.2f} s",
                transform=ax.transAxes, fontsize=10,
                bbox=dict(boxstyle="round", fc="#fef9e7"))
    fig.tight_layout()
    savefig(fig, "fig2_distance_time.png")


def gantt(ax, items, title, xlim=(0, 36)):
    y = 0
    colors = ["#3498db", "#e67e22", "#27ae60", "#9b59b6", "#e74c3c", "#16a085"]
    labels = []
    for it in items:
        for seg in it["intervals"]:
            ax.barh(y, seg[1] - seg[0], left=seg[0], height=0.55,
                    color=colors[y % len(colors)], edgecolor="black", lw=0.4)
        labels.append(it["label"])
        y += 1
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlabel("t / s")
    ax.set_xlim(*xlim)
    ax.set_title(title, fontsize=11)
    ax.grid(axis="x", alpha=0.3)


def fig_q3_gantt(q3):
    fig, ax = plt.subplots(figsize=(8.6, 2.4))
    items = [{"label": f"弹 {b['bomb']}（{b['duration']:.2f} s）",
              "intervals": b["intervals"]} for b in q3["bombs"]]
    gantt(ax, items, f"问题 3：FY1 三弹有效遮蔽时段（并集 {q3['union_duration']:.2f} s）",
          xlim=(0, 10))
    fig.tight_layout()
    savefig(fig, "fig3_q3_gantt.png")


def fig_q4_gantt(q4):
    fig, ax = plt.subplots(figsize=(8.6, 2.6))
    items = [{"label": f"{d['dkey']}（{d['duration']:.2f} s）",
              "intervals": d["intervals"]} for d in q4["drones"]]
    gantt(ax, items, f"问题 4：三机遮蔽时段（并集 {q4['union_duration']:.2f} s）",
          xlim=(0, 36))
    fig.tight_layout()
    savefig(fig, "fig4_q4_gantt.png")


def fig_q5_capability(q5):
    cap = q5["capability_matrix"]
    drones = ["FY1", "FY2", "FY3", "FY4", "FY5"]
    missiles = ["M1", "M2", "M3"]
    data = np.array([[cap[f"{d}-{m}"]["duration"] for m in missiles]
                     for d in drones])
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    im = ax.imshow(data, cmap="YlOrRd", vmin=0, vmax=5)
    ax.set_xticks(range(3)); ax.set_xticklabels(missiles)
    ax.set_yticks(range(5)); ax.set_yticklabels(drones)
    for i in range(5):
        for j in range(3):
            ax.text(j, i, f"{data[i, j]:.2f}", ha="center", va="center",
                    fontsize=11)
    ax.set_title("5×3 单弹能力矩阵（s）")
    fig.colorbar(im, ax=ax, shrink=0.85)
    fig.tight_layout()
    savefig(fig, "fig5_q5_capability.png")


def fig_q5_gantt(q5):
    fig, ax = plt.subplots(figsize=(9.0, 3.4))
    items = []
    for mkey in ("M1", "M2", "M3"):
        for b in q5["per_missile"][mkey]["rows"]:
            if b["duration"] <= 0:
                continue
            items.append({"label": f"{b['dkey']}-{mkey}（{b['duration']:.2f} s）",
                          "intervals": b["intervals"]})
    gantt(ax, items,
          f"问题 5：各弹遮蔽时段（M1 {q5['per_missile']['M1']['union_duration']:.2f} s，"
          f"M2 {q5['per_missile']['M2']['union_duration']:.2f} s，"
          f"M3 {q5['per_missile']['M3']['union_duration']:.2f} s）",
          xlim=(0, 30))
    fig.tight_layout()
    savefig(fig, "fig6_q5_gantt.png")


def sensitivity(q2):
    """对问题 2 最优策略做参数扰动，统计同策略下的遮蔽时长。"""
    rows = []
    orig = sm.CLOUD_R, sm.CLOUD_SINK, sm.TARGET.copy(), sm.MISSILE_V

    def eval_strategy():
        m, _ = sm.single_bomb_mask(q2["mkey"], sm.DRONES[q2["dkey"]],
                                   q2["theta"], q2["v"], q2["t_rel"],
                                   q2["tau"], dt=0.02)
        return sm.interval_duration(m, 0.02)

    base = eval_strategy()
    for r in (8.0, 9.0, 10.0, 11.0, 12.0):
        sm.CLOUD_R = r
        rows.append({"参数": "云团半径", "取值": f"{r:.0f} m",
                     "时长": eval_strategy()})
    sm.CLOUD_R = orig[0]
    for w in (2.0, 2.5, 3.0, 3.5, 4.0):
        sm.CLOUD_SINK = w
        rows.append({"参数": "云团下沉速度", "取值": f"{w:.1f} m/s",
                     "时长": eval_strategy()})
    sm.CLOUD_SINK = orig[1]
    for z in (0.0, 5.0, 10.0):
        sm.TARGET = np.array([0.0, 200.0, z])
        rows.append({"参数": "目标参考点高度", "取值": f"z={z:.0f} m",
                     "时长": eval_strategy()})
    sm.TARGET = orig[2]
    for v in (280.0, 300.0, 320.0):
        sm.MISSILE_V = v
        rows.append({"参数": "导弹速度", "取值": f"{v:.0f} m/s",
                     "时长": eval_strategy()})
    sm.MISSILE_V = orig[3]
    for r_ in rows:
        r_["变化"] = r_["时长"] - base
    return {"base": base, "rows": rows}


def fig_sensitivity(sens):
    rows = sens["rows"]
    fig, axes = plt.subplots(2, 2, figsize=(9.4, 6.4))
    groups = [
        ("云团半径", axes[0, 0]),
        ("云团下沉速度", axes[0, 1]),
        ("目标参考点高度", axes[1, 0]),
        ("导弹速度", axes[1, 1]),
    ]
    for (key, ax) in groups:
        sub = [r for r in rows if r["参数"] == key]
        vals = [r["取值"] for r in sub]
        durs = [r["时长"] for r in sub]
        ax.bar(vals, durs, color="#3498db", edgecolor="black", lw=0.5)
        ax.axhline(sens["base"], color="#c0392b", ls="--", lw=1.1)
        for i, v in enumerate(durs):
            ax.text(i, v + 0.05, f"{v:.2f}", ha="center", fontsize=9)
        ax.set_ylabel("有效遮蔽时长 / s")
        ax.set_title(key, fontsize=11)
    fig.suptitle("问题 2 最优策略的参数灵敏度分析", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    savefig(fig, "fig7_sensitivity.png")


def de_history(fun, bounds, pop=40, gens=60, seed=0):
    rng = np.random.default_rng(seed)
    n = len(bounds)
    lo = np.array([b[0] for b in bounds])
    hi = np.array([b[1] for b in bounds])
    pop_arr = rng.uniform(lo, hi, size=(pop, n))
    fit = np.array([fun(x) for x in pop_arr])
    history = [float(fit.min())]
    best_x = pop_arr[int(np.argmin(fit))].copy()
    F, CR = 0.85, 0.9
    for _ in range(gens):
        for i in range(pop):
            idxs = [j for j in range(pop) if j != i]
            a, b, c = rng.choice(idxs, 3, replace=False)
            mutant = pop_arr[a] + F * (pop_arr[b] - pop_arr[c])
            mask = rng.random(n) < CR
            if not np.any(mask):
                mask[rng.integers(0, n)] = True
            trial = np.clip(np.where(mask, mutant, pop_arr[i]), lo, hi)
            ft = fun(trial)
            if ft < fit[i]:
                pop_arr[i], fit[i] = trial, ft
        history.append(float(fit.min()))
    return history


def fig_convergence():
    bounds = [(0.0, 360.0), (70.0, 140.0), (0.0, 60.0), (0.5, 35.0)]
    def fun(x):
        theta, v, t_rel, tau = x
        m, _ = sm.single_bomb_mask("M1", sm.DRONES["FY1"], theta, v,
                                   t_rel, tau, dt=0.02)
        return -sm.interval_duration(m, 0.02)
    hist = de_history(fun, bounds, pop=40, gens=60, seed=1)
    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    ax.plot(np.arange(len(hist)), [-h for h in hist], color="#8e44ad", lw=1.8)
    ax.set_xlabel("进化代数")
    ax.set_ylabel("最优遮蔽时长 / s")
    ax.set_title("问题 2：差分进化收敛曲线")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    savefig(fig, "fig8_convergence.png")
    return hist


if __name__ == "__main__":
    q1 = load("q1_result.json")
    q2 = load("q2_result.json")
    q3 = load("q3_result.json")
    q4 = load("q4_result.json")
    q5 = load("q5_result.json")

    fig_3d_scene(q2)
    fig_distance_time(q1, q2)
    fig_q3_gantt(q3)
    fig_q4_gantt(q4)
    fig_q5_capability(q5)
    fig_q5_gantt(q5)

    sens = sensitivity(q2)
    fig_sensitivity(sens)
    hist = fig_convergence()

    with open(os.path.join(BASE, "sensitivity.json"), "w", encoding="utf-8") as f:
        json.dump(sens, f, ensure_ascii=False, indent=2)
    with open(os.path.join(BASE, "convergence.json"), "w", encoding="utf-8") as f:
        json.dump(hist, f)
    print("sensitivity:", json.dumps(sens, ensure_ascii=False))
    print("convergence last:", hist[-1])
