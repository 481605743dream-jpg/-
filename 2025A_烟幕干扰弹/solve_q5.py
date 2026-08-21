# -*- coding: utf-8 -*-
"""问题 5：5 架无人机（每架至多 3 弹）对 M1/M2/M3 的投放策略求解。

流程：
1. 计算 5x3 单弹能力矩阵；
2. 枚举无人机->导弹分配（每导弹至少 1 机），用能力矩阵选最优分配；
3. 对分配中的每架无人机，用带初始解的差分进化优化至多 3 枚弹；
4. 按导弹合并遮蔽窗口，得到总有效遮蔽时长。
"""

from __future__ import annotations

import itertools
import json
import time

import numpy as np

import smoke_model as sm
import solver


DT = 0.02
ALT_MIN = 60.0   # 起爆点高度下限，避免云团在地下
MISSILES = ["M1", "M2", "M3"]
DRONES = ["FY1", "FY2", "FY3", "FY4", "FY5"]

# 各“无人机-导弹”组合的物理合理初始解（theta, v, t_rel, tau）
SEEDS = {
    ("FY1", "M1"): [5.8, 130.0, 0.3, 0.5],
    ("FY2", "M1"): [306.38, 140.0, 7.8, 4.32],
    ("FY2", "M2"): [242.15, 112.05, 5.79, 4.45],
    ("FY2", "M3"): [240.0, 140.0, 13.0, 1.3],
    ("FY3", "M1"): [87.6, 124.0, 21.2, 3.66],
    ("FY3", "M2"): [270.0, 130.0, 30.0, 3.0],
    ("FY3", "M3"): [111.3, 126.0, 19.1, 5.53],
    ("FY4", "M1"): [270.0, 140.0, 3.0, 12.0],
    ("FY4", "M2"): [270.0, 140.0, 0.5, 10.9],
    ("FY4", "M3"): [270.0, 140.0, 5.0, 11.4],
    ("FY5", "M1"): [133.0, 115.0, 18.0, 6.1],
    ("FY5", "M2"): [134.0, 140.0, 20.0, 5.2],
    ("FY5", "M3"): [151.0, 140.0, 14.4, 6.1],
}


def altitude_penalty(dkey, taus):
    h = sm.DRONES[dkey][2]
    zs = [h - 0.5 * sm.G * t ** 2 for t in np.atleast_1d(taus)]
    bad = min(zs)
    if bad < ALT_MIN:
        return 1000.0 * (ALT_MIN - bad)
    return 0.0


def single_best(dkey, mkey, seed, init=None, pop=40, gens=60):
    bounds = [(0.0, 360.0), (70.0, 140.0), (0.0, 60.0), (0.5, 35.0)]
    def fun(x):
        theta, v, t_rel, tau = x
        ap = altitude_penalty(dkey, [tau])
        if ap > 0:
            return 1000.0 + ap
        m, _ = sm.single_bomb_mask(mkey, sm.DRONES[dkey], theta, v,
                                   t_rel, tau, dt=DT)
        return -sm.interval_duration(m, DT)
    x, f = solver.de_minimize(fun, bounds, pop=pop, gens=gens, seed=seed,
                              init=[init] if init is not None else None)
    x, f = solver.local_refine(fun, x, bounds, rounds=5, seed=seed + 500)
    return x, -f


def multi_bomb_best(dkey, mkey, seed, single_init, runs=2, pop=45, gens=75):
    bounds = [(0.0, 360.0), (70.0, 140.0),
              (0.0, 60.0), (0.0, 60.0), (0.0, 60.0),
              (0.5, 35.0), (0.5, 35.0), (0.5, 35.0)]
    fun = lambda x: solver._q3_fun(x, mkey, dkey, DT) + \
        altitude_penalty(dkey, x[5:8])
    th, v, tr, tau = single_init
    inits = []
    for gap in (1.0, 1.5, 2.0):
        inits.append([th, v, max(0.0, tr - 0.5), tr, tr + 0.5, tau, tau, tau])
        inits.append([th, v, max(0.0, tr), tr + gap, tr + 2 * gap,
                      tau, tau, tau])
        inits.append([th, v, max(0.0, tr), tr + gap, tr + 2 * gap,
                      max(0.5, tau - 1), tau, tau + 1])
    for dv in (10.0, 20.0):
        inits.append([th, min(140.0, v + dv), max(0.0, tr), tr + 1.0,
                      tr + 2.0, tau, tau, tau])
        inits.append([th, max(70.0, v - dv), max(0.0, tr), tr + 1.0,
                      tr + 2.0, tau, tau, tau])

    best_x, best_f = None, np.inf
    for r in range(runs):
        x, f = solver.de_minimize(fun, bounds, pop=pop, gens=gens,
                                  seed=seed + r * 53, init=inits)
        x, f = solver.local_refine(fun, x, bounds, rounds=7, scale0=0.12,
                                   seed=seed + 900 + r)
        if f < best_f:
            best_f, best_x = f, x
    return solver.q3_build_result(best_x, mkey, dkey, DT)


def solve(seed=100, quick=False):
    t0 = time.time()
    # 1) 能力矩阵
    cap = {}
    for dkey in DRONES:
        for mkey in MISSILES:
            init = SEEDS.get((dkey, mkey))
            x, dur = single_best(dkey, mkey, seed + hash((dkey, mkey)) % 1000,
                                 init=init, pop=36 if quick else 40,
                                 gens=55 if quick else 65)
            cap[(dkey, mkey)] = {"x": x.tolist(), "duration": dur}
            print("cap", dkey, mkey, round(dur, 2), [round(v, 2) for v in x])

    # 2) 分配枚举：5 机 -> 3 导弹，每导弹至少 1 机
    best_assign, best_score = None, -1.0
    for assign in itertools.product(range(3), repeat=5):
        if len(set(assign)) < 3:
            continue
        score = 0.0
        for j, mkey in enumerate(MISSILES):
            vals = [cap[(DRONES[i], mkey)]["duration"]
                    for i in range(5) if assign[i] == j]
            score += max(vals)
        if score > best_score:
            best_score, best_assign = score, assign
    print("assignment:", best_assign, "proxy score:", round(best_score, 2))

    # 3) 逐导弹、逐机优化至多 3 弹
    per_missile = {}
    for j, mkey in enumerate(MISSILES):
        dlist = [DRONES[i] for i in range(5) if best_assign[i] == j]
        all_masks = []
        rows = []
        for dkey in dlist:
            si = cap[(dkey, mkey)]["x"]
            res = multi_bomb_best(dkey, mkey, seed + 1000 + j * 7 + DRONES.index(dkey),
                                  si, runs=1 if quick else 2,
                                  pop=40 if quick else 45,
                                  gens=65 if quick else 75)
            masks = []
            for b in res["bombs"]:
                m, _ = sm.single_bomb_mask(mkey, sm.DRONES[dkey], b["theta"],
                                           b["v"], b["t_rel"], b["tau"], dt=DT)
                masks.append(m)
            all_masks.extend(masks)
            for k, b in enumerate(res["bombs"]):
                rows.append({
                    "dkey": dkey, "bomb": k + 1, "theta": b["theta"],
                    "v": b["v"], "t_rel": b["t_rel"], "tau": b["tau"],
                    "t_det": b["t_det"], "release": b["release"],
                    "detonation": b["detonation"],
                    "duration": b["duration"], "intervals": b["intervals"],
                })
        per_missile[mkey] = {
            "drones": dlist,
            "union_duration": sm.union_duration(all_masks, DT),
            "rows": rows,
        }
        print("missile", mkey, "drones", dlist,
              "union", round(per_missile[mkey]["union_duration"], 2))

    total = sum(v["union_duration"] for v in per_missile.values())
    return {
        "capability_matrix": {f"{d}-{m}": cap[(d, m)] for d in DRONES for m in MISSILES},
        "assignment": list(best_assign),
        "per_missile": per_missile,
        "total_union_duration": total,
        "elapsed": round(time.time() - t0, 1),
    }


if __name__ == "__main__":
    res = solve(seed=100, quick=False)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    with open(r"D:\数学建模\2025A_烟幕干扰弹\q5_result.json", "w",
              encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
