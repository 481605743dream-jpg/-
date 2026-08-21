# -*- coding: utf-8 -*-
"""按圆柱真目标 + 协同遮蔽判据重算问题 3/4/5 的策略与时长。"""

from __future__ import annotations

import itertools
import json
import os

import numpy as np

import smoke_model as sm
import cylinder_model as cm
import solver
import solve_q5


BASE = r"D:\数学建模\2025A_烟幕干扰弹"
DT_SEARCH = 0.05
DT_FINAL = 0.02


def alt_penalty(dkey, taus):
    zs = [sm.DRONES[dkey][2] - 0.5 * sm.G * t ** 2 for t in np.atleast_1d(taus)]
    bad = min(zs)
    return 1000.0 * (60.0 - bad) if bad < 60.0 else 0.0


def q3_fun(x):
    theta, v = x[0], x[1]
    ts = np.asarray(x[2:5]); taus = np.asarray(x[5:8])
    order = np.argsort(ts)
    ts, taus = ts[order], taus[order]
    pen = alt_penalty("FY1", taus)
    if len(ts) > 1 and np.diff(ts).min() < 1.0:
        pen += 500.0 * (1.0 - np.diff(ts).min())
    bombs = [("FY1", theta, v, tr, tau) for tr, tau in zip(ts, taus)]
    return -cm.multi_duration("M1", bombs, dt=DT_SEARCH) + pen


def q4_fun(x):
    bombs = []
    for i, dk in enumerate(("FY1", "FY2", "FY3")):
        theta, v, tr, tau = x[4 * i:4 * i + 4]
        bombs.append((dk, theta, v, tr, tau))
    pen = sum(alt_penalty(dk, [x[4 * i + 3]]) for i, dk in enumerate(("FY1", "FY2", "FY3")))
    return -cm.multi_duration("M1", bombs, dt=DT_SEARCH) + pen


def q3_solve(seed=200):
    bounds = [(0.0, 360.0), (70.0, 140.0),
              (0.0, 60.0), (0.0, 60.0), (0.0, 60.0),
              (0.5, 35.0), (0.5, 35.0), (0.5, 35.0)]
    best_x, best_f = None, np.inf
    for r in range(3):
        x, f = solver.de_minimize(q3_fun, bounds, pop=40, gens=50, seed=seed + r)
        x, f = solver.local_refine(q3_fun, x, bounds, rounds=5, scale0=0.1, seed=seed + 90 + r)
        if f < best_f:
            best_f, best_x = f, x
    theta, v = best_x[0], best_x[1]
    ts = np.asarray(best_x[2:5]); taus = np.asarray(best_x[5:8])
    order = np.argsort(ts)
    ts, taus = ts[order], taus[order]
    bombs = [("FY1", theta, v, tr, tau) for tr, tau in zip(ts, taus)]
    mask, _ = cm.multi_cloud_mask("M1", bombs, dt=DT_FINAL)
    rows = []
    single_masks = []
    for k, (tr, tau) in enumerate(zip(ts, taus), start=1):
        m, _ = cm.single_cloud_mask("M1", "FY1", theta, v, tr, tau, dt=DT_FINAL)
        single_masks.append(m)
        release, det = solver.make_payload("FY1", theta, v, tr, tau)
        rows.append({"bomb": k, "theta": float(theta), "v": float(v),
                     "t_rel": float(tr), "tau": float(tau), "t_det": float(tr + tau),
                     "release": release.tolist(), "detonation": det.tolist(),
                     "duration": sm.interval_duration(m, DT_FINAL),
                     "intervals": cm.continuous_intervals(m, DT_FINAL)})
    return {"mkey": "M1", "dkey": "FY1", "theta": float(theta), "v": float(v),
            "bombs": rows,
            "cooperative_duration": sm.interval_duration(mask, DT_FINAL),
            "single_union_duration": sm.union_duration(single_masks, DT_FINAL),
            "single_total": sum(r["duration"] for r in rows)}


def q4_solve(seed=300):
    bounds = []
    for _ in range(3):
        bounds += [(0.0, 360.0), (70.0, 140.0), (0.0, 60.0), (0.5, 35.0)]
    best_x, best_f = None, np.inf
    for r in range(2):
        x, f = solver.de_minimize(q4_fun, bounds, pop=50, gens=50, seed=seed + r)
        x, f = solver.local_refine(q4_fun, x, bounds, rounds=5, scale0=0.1, seed=seed + 90 + r)
        if f < best_f:
            best_f, best_x = f, x
    bombs = []
    rows = []
    for i, dk in enumerate(("FY1", "FY2", "FY3")):
        theta, v, tr, tau = best_x[4 * i:4 * i + 4]
        bombs.append((dk, theta, v, tr, tau))
        m, _ = cm.single_cloud_mask("M1", dk, theta, v, tr, tau, dt=DT_FINAL)
        release, det = solver.make_payload(dk, theta, v, tr, tau)
        rows.append({"dkey": dk, "theta": float(theta), "v": float(v),
                     "t_rel": float(tr), "tau": float(tau), "t_det": float(tr + tau),
                     "release": release.tolist(), "detonation": det.tolist(),
                     "duration": sm.interval_duration(m, DT_FINAL),
                     "intervals": cm.continuous_intervals(m, DT_FINAL)})
    mask, _ = cm.multi_cloud_mask("M1", bombs, dt=DT_FINAL)
    return {"mkey": "M1", "drones": rows,
            "cooperative_duration": sm.interval_duration(mask, DT_FINAL),
            "single_total": sum(r["duration"] for r in rows)}


def single_cap(dkey, mkey, seed):
    bounds = [(0.0, 360.0), (70.0, 140.0), (0.0, 60.0), (0.5, 35.0)]
    def fun(x):
        theta, v, tr, tau = x
        return -cm.single_duration(mkey, dkey, theta, v, tr, tau, dt=DT_SEARCH) + alt_penalty(dkey, [tau])
    init = solve_q5.SEEDS.get((dkey, mkey))
    x, f = solver.de_minimize(fun, bounds, pop=30, gens=40, seed=seed,
                              init=[init] if init else None)
    x, f = solver.local_refine(fun, x, bounds, rounds=4, seed=seed + 700)
    return x, -f


def q5_solve(seed=400):
    # 能力矩阵
    cap = {}
    for dk in ("FY1", "FY2", "FY3", "FY4", "FY5"):
        for mk in ("M1", "M2", "M3"):
            x, dur = single_cap(dk, mk, seed + hash((dk, mk)) % 500)
            cap[(dk, mk)] = {"x": x.tolist(), "duration": dur}
    # 分配
    best_assign, best_score = None, -1.0
    drones = ["FY1", "FY2", "FY3", "FY4", "FY5"]
    for assign in itertools.product(range(3), repeat=5):
        if len(set(assign)) < 3:
            continue
        score = 0.0
        for j, mk in enumerate(("M1", "M2", "M3")):
            score += max(cap[(drones[i], mk)]["duration"] for i in range(5) if assign[i] == j)
        if score > best_score:
            best_score, best_assign = score, assign
    per = {}
    for j, mk in enumerate(("M1", "M2", "M3")):
        dlist = [drones[i] for i in range(5) if best_assign[i] == j]
        all_bombs = []
        for dk in dlist:
            si = cap[(dk, mk)]["x"]
            # 每机 3 弹协同优化（近似）
            bounds = [(0.0, 360.0), (70.0, 140.0),
                      (0.0, 60.0), (0.0, 60.0), (0.0, 60.0),
                      (0.5, 35.0), (0.5, 35.0), (0.5, 35.0)]
            def fun(x):
                th, v = x[0], x[1]
                ts = np.asarray(x[2:5]); taus = np.asarray(x[5:8])
                order = np.argsort(ts)
                ts, taus = ts[order], taus[order]
                pen = alt_penalty(dk, taus)
                if np.diff(ts).min() < 1.0:
                    pen += 500.0 * (1.0 - np.diff(ts).min())
                bs = [(dk, th, v, tr, tau) for tr, tau in zip(ts, taus)]
                return -cm.multi_duration(mk, bs, dt=DT_SEARCH) + pen
            inits = []
            th, v, tr, tau = si
            for gap in (1.0, 1.5, 2.0):
                inits.append([th, v, max(0, tr - 0.5), tr, tr + 0.5, tau, tau, tau])
                inits.append([th, v, tr, tr + gap, tr + 2 * gap, tau, tau, tau])
            bx, bf = None, np.inf
            for r in range(2):
                x, f = solver.de_minimize(fun, bounds, pop=30, gens=40, seed=seed + j * 20 + r, init=inits)
                x, f = solver.local_refine(fun, x, bounds, rounds=4, scale0=0.1, seed=seed + j * 100 + r)
                if f < bf:
                    bf, bx = f, x
            th, v = bx[0], bx[1]
            ts = np.asarray(bx[2:5]); taus = np.asarray(bx[5:8])
            order = np.argsort(ts)
            ts, taus = ts[order], taus[order]
            all_bombs += [(dk, th, v, float(tr), float(tau)) for tr, tau in zip(ts, taus)]
        mask, _ = cm.multi_cloud_mask(mk, all_bombs, dt=DT_FINAL)
        per[mk] = {"drones": dlist, "bombs": all_bombs,
                   "cooperative_duration": sm.interval_duration(mask, DT_FINAL)}
    return {"capability_matrix": {f"{d}-{m}": cap[(d, m)] for d in drones for m in ("M1", "M2", "M3")},
            "assignment": list(best_assign), "per_missile": per,
            "total_cooperative_duration": sum(v["cooperative_duration"] for v in per.values())}


if __name__ == "__main__":
    q3 = q3_solve()
    print("Q3 cooperative:", q3["cooperative_duration"], q3["single_total"])
    q4 = q4_solve()
    print("Q4 cooperative:", q4["cooperative_duration"], q4["single_total"])
    q5 = q5_solve()
    print("Q5 cooperative:", q5["total_cooperative_duration"])
    for name, obj in (("q3c_result.json", q3), ("q4c_result.json", q4), ("q5c_result.json", q5)):
        with open(os.path.join(BASE, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
