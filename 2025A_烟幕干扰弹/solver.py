# -*- coding: utf-8 -*-
"""差分进化 + 局部细化求解器，用于各问的投放策略优化。"""

from __future__ import annotations

import numpy as np

import smoke_model as sm


def de_minimize(fun, bounds, pop=40, gens=60, seed=0, init=None):
    """最小化 fun（返回标量）。bounds 为 [(lo, hi), ...]；init 为可选初始解。"""
    rng = np.random.default_rng(seed)
    n = len(bounds)
    lo = np.array([b[0] for b in bounds], dtype=float)
    hi = np.array([b[1] for b in bounds], dtype=float)
    pop_arr = rng.uniform(lo, hi, size=(pop, n))
    if init is not None:
        k = min(len(init), pop)
        for i in range(k):
            pop_arr[i] = np.clip(np.asarray(init[i], dtype=float), lo, hi)

    fit = np.array([fun(x) for x in pop_arr])
    best_i = int(np.argmin(fit))
    best_x, best_f = pop_arr[best_i].copy(), fit[best_i]

    F, CR = 0.85, 0.9
    for gen in range(gens):
        for i in range(pop):
            idxs = [j for j in range(pop) if j != i]
            a, b, c = rng.choice(idxs, size=3, replace=False)
            mutant = pop_arr[a] + F * (pop_arr[b] - pop_arr[c])
            mask = rng.random(n) < CR
            if not np.any(mask):
                mask[rng.integers(0, n)] = True
            trial = np.where(mask, mutant, pop_arr[i])
            trial = np.clip(trial, lo, hi)
            ft = fun(trial)
            if ft < fit[i]:
                pop_arr[i] = trial
                fit[i] = ft
                if ft < best_f:
                    best_f = ft
                    best_x = trial.copy()
    return best_x, float(best_f)


def local_refine(fun, x0, bounds, rounds=6, scale0=0.25, seed=0):
    rng = np.random.default_rng(seed)
    lo = np.array([b[0] for b in bounds], dtype=float)
    hi = np.array([b[1] for b in bounds], dtype=float)
    span = hi - lo
    x = np.clip(np.asarray(x0, dtype=float), lo, hi)
    f = fun(x)
    scale = scale0
    for _ in range(rounds):
        improved = False
        for _try in range(40):
            y = x + rng.normal(0.0, 1.0, size=len(x)) * span * scale
            y = np.clip(y, lo, hi)
            fy = fun(y)
            if fy < f:
                x, f = y, fy
                improved = True
        if not improved:
            scale *= 0.5
    return x, float(f)


def make_payload(dkey, theta, v, t_rel, tau):
    d0 = sm.DRONES[dkey]
    u = sm.heading_uv(theta)
    release = d0 + v * t_rel * u
    det = release + v * tau * u
    det[2] -= 0.5 * sm.G * tau ** 2
    return release, det


def q2_optimize(mkey="M1", dkey="FY1", dt=0.02, de_pop=48, de_gens=70,
                runs=4, seed=0):
    bounds = [(0.0, 360.0), (70.0, 140.0), (0.0, 60.0), (0.5, 35.0)]

    def fun(x):
        theta, v, t_rel, tau = x
        mask, t = sm.single_bomb_mask(mkey, sm.DRONES[dkey], theta, v,
                                      t_rel, tau, dt=dt)
        return -sm.interval_duration(mask, dt)

    best_x, best_f = None, np.inf
    for r in range(runs):
        x, f = de_minimize(fun, bounds, pop=de_pop, gens=de_gens,
                           seed=seed + r * 101)
        x, f = local_refine(fun, x, bounds, rounds=6, seed=seed + 1000 + r)
        if f < best_f:
            best_f, best_x = f, x
    theta, v, t_rel, tau = best_x
    mask, t = sm.single_bomb_mask(mkey, sm.DRONES[dkey], theta, v,
                                  t_rel, tau, dt=dt)
    dur = sm.interval_duration(mask, dt)
    release, det = make_payload(dkey, theta, v, t_rel, tau)
    return {
        "mkey": mkey, "dkey": dkey, "theta": float(theta), "v": float(v),
        "t_rel": float(t_rel), "tau": float(tau),
        "t_det": float(t_rel + tau),
        "release": release.tolist(), "detonation": det.tolist(),
        "duration": dur, "intervals": sm.continuous_intervals(mask, dt),
    }


def _q3_fun(x, mkey, dkey, dt, release_penalty=500.0):
    theta, v = x[0], x[1]
    ts = x[2:5]
    taus = x[5:8]
    order = np.argsort(ts)
    ts, taus = ts[order], taus[order]
    gaps = np.diff(ts)
    pen = 0.0
    if len(gaps):
        gmin = gaps.min()
        if gmin < 1.0:
            pen += release_penalty * (1.0 - gmin)
    masks = []
    for t_rel, tau in zip(ts, taus):
        m, _ = sm.single_bomb_mask(mkey, sm.DRONES[dkey], theta, v,
                                   t_rel, tau, dt=dt)
        masks.append(m)
    return -(sm.union_duration(masks, dt) - pen)


def q3_optimize(mkey="M1", dkey="FY1", dt=0.02, de_pop=60, de_gens=80,
                runs=3, seed=10):
    bounds = [(0.0, 360.0), (70.0, 140.0),
              (0.0, 60.0), (0.0, 60.0), (0.0, 60.0),
              (0.5, 35.0), (0.5, 35.0), (0.5, 35.0)]
    fun = lambda x: _q3_fun(x, mkey, dkey, dt)
    best_x, best_f = None, np.inf
    for r in range(runs):
        x, f = de_minimize(fun, bounds, pop=de_pop, gens=de_gens,
                           seed=seed + r * 97)
        x, f = local_refine(fun, x, bounds, rounds=6, scale0=0.15,
                            seed=seed + 900 + r)
        if f < best_f:
            best_f, best_x = f, x
    return q3_build_result(best_x, mkey, dkey, dt)


def q3_build_result(x, mkey, dkey, dt):
    theta, v = x[0], x[1]
    ts = np.asarray(x[2:5])
    taus = np.asarray(x[5:8])
    order = np.argsort(ts)
    ts, taus = ts[order], taus[order]
    masks, rows = [], []
    for k, (t_rel, tau) in enumerate(zip(ts, taus)):
        mask, _ = sm.single_bomb_mask(mkey, sm.DRONES[dkey], theta, v,
                                      t_rel, tau, dt=dt)
        masks.append(mask)
        release, det = make_payload(dkey, theta, v, t_rel, tau)
        rows.append({
            "bomb": k + 1, "theta": float(theta), "v": float(v),
            "t_rel": float(t_rel), "tau": float(tau),
            "t_det": float(t_rel + tau), "release": release.tolist(),
            "detonation": det.tolist(),
            "duration": sm.interval_duration(mask, dt),
            "intervals": sm.continuous_intervals(mask, dt),
        })
    return {
        "mkey": mkey, "dkey": dkey, "theta": float(theta), "v": float(v),
        "bombs": rows, "union_duration": sm.union_duration(masks, dt),
        "total_bomb_duration": sum(r["duration"] for r in rows),
    }


def _q4_fun(x, dkeys, mkey, dt):
    masks = []
    for i, dk in enumerate(dkeys):
        theta, v, t_rel, tau = x[4 * i:4 * i + 4]
        m, _ = sm.single_bomb_mask(mkey, sm.DRONES[dk], theta, v,
                                   t_rel, tau, dt=dt)
        masks.append(m)
    return -sm.union_duration(masks, dt)


def q4_optimize(dkeys=("FY1", "FY2", "FY3"), mkey="M1", dt=0.02,
                de_pop=70, de_gens=80, runs=3, seed=20):
    n = len(dkeys)
    bounds = []
    for _ in range(n):
        bounds += [(0.0, 360.0), (70.0, 140.0), (0.0, 60.0), (0.5, 35.0)]
    fun = lambda x: _q4_fun(x, dkeys, mkey, dt)
    best_x, best_f = None, np.inf
    for r in range(runs):
        x, f = de_minimize(fun, bounds, pop=de_pop, gens=de_gens,
                           seed=seed + r * 61)
        x, f = local_refine(fun, x, bounds, rounds=6, scale0=0.15,
                            seed=seed + 700 + r)
        if f < best_f:
            best_f, best_x = f, x
    masks, rows = [], []
    for i, dk in enumerate(dkeys):
        theta, v, t_rel, tau = best_x[4 * i:4 * i + 4]
        mask, _ = sm.single_bomb_mask(mkey, sm.DRONES[dk], theta, v,
                                      t_rel, tau, dt=dt)
        masks.append(mask)
        release, det = make_payload(dk, theta, v, t_rel, tau)
        rows.append({
            "dkey": dk, "theta": float(theta), "v": float(v),
            "t_rel": float(t_rel), "tau": float(tau),
            "t_det": float(t_rel + tau), "release": release.tolist(),
            "detonation": det.tolist(),
            "duration": sm.interval_duration(mask, dt),
            "intervals": sm.continuous_intervals(mask, dt),
        })
    return {
        "mkey": mkey, "drones": rows,
        "union_duration": sm.union_duration(masks, dt),
        "total_bomb_duration": sum(r["duration"] for r in rows),
    }
