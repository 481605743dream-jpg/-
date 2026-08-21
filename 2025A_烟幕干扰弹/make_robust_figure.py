# -*- coding: utf-8 -*-
"""生成问题 2 确定性策略与鲁棒策略的误差分布对比图。"""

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

import robust_optimization as ro


BASE = r"D:\数学建模\2025A_烟幕干扰弹"
FIG = os.path.join(BASE, "figures")


def main():
    rob = json.load(open(os.path.join(BASE, "robust_q2.json"), encoding="utf-8"))
    q2 = json.load(open(os.path.join(BASE, "q2_result.json"), encoding="utf-8"))
    scenarios = ro.make_scenarios(1000, seed=123)

    det, rbs = [], []
    for drone0, missile0, dth, dv, dtr, dtau in scenarios:
        det.append(ro.duration_of(missile0, drone0,
                                  q2["theta"] + dth, q2["v"] + dv,
                                  q2["t_rel"] + dtr, q2["tau"] + dtau))
        rbs.append(ro.duration_of(missile0, drone0,
                                  rob["robust_strategy"]["theta"] + dth,
                                  rob["robust_strategy"]["v"] + dv,
                                  rob["robust_strategy"]["t_rel"] + dtr,
                                  rob["robust_strategy"]["tau"] + dtau))
    det, rbs = np.array(det), np.array(rbs)

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.6))
    for ax, arr, title in zip(axes, (det, rbs),
                              ("确定性最优策略", "均值鲁棒策略")):
        ax.hist(arr, bins=24, color="#3498db", edgecolor="white", alpha=0.9)
        ax.axvline(np.mean(arr), color="#c0392b", ls="--", lw=1.4,
                   label=f"均值 {np.mean(arr):.2f} s")
        ax.set_xlabel("有效遮蔽时长 / s")
        ax.set_ylabel("频数")
        ax.set_title(f"{title}（1000 次蒙特卡洛）")
        ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig12_robust_compare.png"),
                dpi=160, bbox_inches="tight")
    plt.close(fig)
    print("saved fig12_robust_compare.png")


if __name__ == "__main__":
    main()
