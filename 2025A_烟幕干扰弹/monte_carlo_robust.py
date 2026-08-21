# -*- coding: utf-8 -*-
"""对问题 2/3 最优策略做蒙特卡洛鲁棒性分析。"""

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


BASE = r"D:\数学建模\2025A_烟幕干扰弹"
FIG = os.path.join(BASE, "figures")
N = 400


def load(name):
    return json.load(open(os.path.join(BASE, name), encoding="utf-8"))


def perturb(rng, lo, hi):
    return rng.uniform(lo, hi)


def q2_samples(rng):
    q2 = load("q2_result.json")
    base_d = sm.DRONES["FY1"].copy()
    base_m = sm.MISSILES["M1"].copy()
    out = []
    for _ in range(N):
        sm.DRONES["FY1"] = base_d + rng.uniform(-10, 10, 3)
        sm.MISSILES["M1"] = base_m + rng.uniform(-20, 20, 3)
        theta = q2["theta"] + rng.uniform(-0.3, 0.3)
        v = q2["v"] + rng.uniform(-1, 1)
        t_rel = q2["t_rel"] + rng.uniform(-0.05, 0.05)
        tau = q2["tau"] + rng.uniform(-0.02, 0.02)
        mask, _ = sm.single_bomb_mask("M1", sm.DRONES["FY1"], theta, v,
                                      t_rel, tau, dt=0.02)
        out.append(sm.interval_duration(mask, 0.02))
    sm.DRONES["FY1"] = base_d
    sm.MISSILES["M1"] = base_m
    return np.array(out)


def q3_samples(rng):
    q3 = load("q3_result.json")
    base_d = sm.DRONES["FY1"].copy()
    base_m = sm.MISSILES["M1"].copy()
    out = []
    for _ in range(N):
        sm.DRONES["FY1"] = base_d + rng.uniform(-10, 10, 3)
        sm.MISSILES["M1"] = base_m + rng.uniform(-20, 20, 3)
        theta = q3["theta"] + rng.uniform(-0.3, 0.3)
        v = q3["v"] + rng.uniform(-1, 1)
        masks = []
        for b in q3["bombs"]:
            t_rel = b["t_rel"] + rng.uniform(-0.05, 0.05)
            tau = b["tau"] + rng.uniform(-0.02, 0.02)
            m, _ = sm.single_bomb_mask("M1", sm.DRONES["FY1"], theta, v,
                                       t_rel, tau, dt=0.02)
            masks.append(m)
        out.append(sm.union_duration(masks, 0.02))
    sm.DRONES["FY1"] = base_d
    sm.MISSILES["M1"] = base_m
    return np.array(out)


def stats(arr):
    return {
        "mean": float(arr.mean()), "std": float(arr.std()),
        "min": float(arr.min()), "max": float(arr.max()),
        "p5": float(np.percentile(arr, 5)),
        "p95": float(np.percentile(arr, 95)),
    }


def main():
    rng = np.random.default_rng(42)
    a2 = q2_samples(rng)
    a3 = q3_samples(rng)
    res = {"Q2": stats(a2), "Q3": stats(a3)}
    with open(os.path.join(BASE, "robustness.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.6))
    for ax, arr, title in zip(axes, (a2, a3), ("问题 2 单弹", "问题 3 三弹并集")):
        ax.hist(arr, bins=24, color="#3498db", edgecolor="white", alpha=0.9)
        ax.axvline(np.mean(arr), color="#c0392b", ls="--", lw=1.4,
                   label=f"均值 {np.mean(arr):.2f} s")
        ax.set_xlabel("有效遮蔽时长 / s")
        ax.set_ylabel("频数")
        ax.set_title(f"{title}（{N} 次蒙特卡洛）")
        ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig11_robustness.png"),
                dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
