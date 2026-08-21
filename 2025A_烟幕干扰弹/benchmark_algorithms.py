# -*- coding: utf-8 -*-
"""在问题 2 目标上对 DE/SHADE/PSO/SA/GA 做等评估预算对比。"""

from __future__ import annotations

import json
import os

os.environ.setdefault("MPLCONFIGDIR", r"D:\数学建模\2025A_烟幕干扰弹\.mplcache")

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

import smoke_model as sm
from algorithms import de, shade, pso, sa, ga


BASE = r"D:\数学建模\2025A_烟幕干扰弹"
FIG = os.path.join(BASE, "figures")
BUDGET = 5000
SEEDS = list(range(8))
MILESTONES = [0, 250, 500, 1000, 2000, 3000, 4000, 5000]


def objective(x):
    theta, v, t_rel, tau = x
    z_d = sm.DRONES["FY1"][2] - 0.5 * sm.G * tau ** 2
    if z_d < 60.0:
        return 1000.0 + 1000.0 * (60.0 - z_d)
    mask, _ = sm.single_bomb_mask("M1", sm.DRONES["FY1"], theta, v,
                                  t_rel, tau, dt=0.02)
    return -sm.interval_duration(mask, 0.02)


BOUNDS = [(0.0, 360.0), (70.0, 140.0), (0.0, 60.0), (0.5, 35.0)]


def sample_history(history, milestones):
    out = []
    hi = 0
    for m in milestones:
        while hi < len(history) - 1 and history[hi][0] <= m:
            hi += 1
        out.append(float(history[hi - 1][1]))
    return out


def run_one(algo, seed):
    if algo == "DE":
        x, f, hist = de(objective, BOUNDS, budget=BUDGET, pop=40, seed=seed)
    elif algo == "SHADE":
        x, f, hist = shade(objective, BOUNDS, budget=BUDGET, pop=30, seed=seed)
    elif algo == "PSO":
        x, f, hist = pso(objective, BOUNDS, budget=BUDGET, pop=30, seed=seed)
    elif algo == "SA":
        x, f, hist = sa(objective, BOUNDS, budget=BUDGET, seed=seed)
    else:
        x, f, hist = ga(objective, BOUNDS, budget=BUDGET, pop=50, seed=seed)
    return -f, sample_history(hist, MILESTONES)


def main():
    algos = ["DE", "SHADE", "PSO", "SA", "GA"]
    bench_path = os.path.join(BASE, "benchmark.json")
    if os.path.exists(bench_path) and os.environ.get("FORCE_BENCH") != "1":
        summary = json.load(open(bench_path, encoding="utf-8"))["algorithms"]
        finals = {a: summary[a]["per_seed"] for a in algos}
    else:
        finals = {a: [] for a in algos}
        curves = {a: [] for a in algos}
        for a in algos:
            for seed in SEEDS:
                best, curve = run_one(a, seed)
                finals[a].append(best)
                curves[a].append(curve)
        summary = {}
        for a in algos:
            arr = np.array(finals[a])
            summary[a] = {
                "best": float(arr.max()),
                "mean": float(arr.mean()),
                "std": float(arr.std()),
                "min": float(arr.min()),
                "per_seed": [float(v) for v in arr],
                "mean_curve": [float(np.mean([c[i] for c in curves[a]]))
                               for i in range(len(MILESTONES))],
            }
        with open(bench_path, "w", encoding="utf-8") as f:
            json.dump({"milestones": MILESTONES, "algorithms": summary},
                      f, ensure_ascii=False, indent=2)

    # 收敛曲线对比
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    colors = {"DE": "#2980b9", "SHADE": "#c0392b", "PSO": "#27ae60",
              "SA": "#8e44ad", "GA": "#e67e22"}
    for a in algos:
        ax.plot(MILESTONES, summary[a]["mean_curve"], "-o", lw=1.8,
                ms=3.5, color=colors[a], label=f"{a}（均最优 {summary[a]['mean']:.2f} s）")
    ax.set_xlabel("函数评估次数")
    ax.set_ylabel("最优遮蔽时长 / s")
    ax.set_title("问题 2：五种算法收敛曲线对比（8 次随机种子平均）")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig9_algorithm_convergence.png"),
                dpi=160, bbox_inches="tight")
    plt.close(fig)

    # 箱线图
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    data = [finals[a] for a in algos]
    bp = ax.boxplot(data, patch_artist=True,
                    medianprops=dict(color="black", lw=1.5))
    ax.set_xticklabels(algos)
    for patch, color in zip(bp["boxes"], [colors[a] for a in algos]):
        patch.set_facecolor(color)
        patch.set_alpha(0.55)
    ax.set_ylabel("最优遮蔽时长 / s")
    ax.set_title("问题 2：各算法 8 次独立运行结果分布")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig10_algorithm_box.png"),
                dpi=160, bbox_inches="tight")
    plt.close(fig)

    for a in algos:
        s = summary[a]
        print(a, f"best={s['best']:.2f} mean={s['mean']:.2f} "
                 f"std={s['std']:.2f} min={s['min']:.2f}")


if __name__ == "__main__":
    main()
