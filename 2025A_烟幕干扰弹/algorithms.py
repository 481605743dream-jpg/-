# -*- coding: utf-8 -*-
"""多种启发式优化算法与区间覆盖工具，用于论文的算法对比与理论验证。"""

from __future__ import annotations

import numpy as np


def de(fun, bounds, budget=5000, pop=40, seed=0):
    rng = np.random.default_rng(seed)
    n = len(bounds)
    lo = np.array([b[0] for b in bounds], dtype=float)
    hi = np.array([b[1] for b in bounds], dtype=float)
    pop_arr = rng.uniform(lo, hi, size=(pop, n))
    fit = np.array([fun(x) for x in pop_arr])
    evals = pop
    best_i = int(np.argmin(fit))
    best_x, best_f = pop_arr[best_i].copy(), fit[best_i]
    history = [(evals, best_f)]
    F, CR = 0.85, 0.9
    while evals < budget:
        for i in range(pop):
            if evals >= budget:
                break
            idxs = [j for j in range(pop) if j != i]
            a, b, c = rng.choice(idxs, 3, replace=False)
            mutant = pop_arr[a] + F * (pop_arr[b] - pop_arr[c])
            mask = rng.random(n) < CR
            if not np.any(mask):
                mask[rng.integers(0, n)] = True
            trial = np.clip(np.where(mask, mutant, pop_arr[i]), lo, hi)
            ft = fun(trial)
            evals += 1
            if ft < fit[i]:
                pop_arr[i], fit[i] = trial, ft
                if ft < best_f:
                    best_f, best_x = ft, trial.copy()
            history.append((evals, best_f))
    return best_x, float(best_f), history


def shade(fun, bounds, budget=5000, pop=30, seed=0):
    rng = np.random.default_rng(seed)
    n = len(bounds)
    lo = np.array([b[0] for b in bounds], dtype=float)
    hi = np.array([b[1] for b in bounds], dtype=float)
    span = hi - lo
    H = 10
    MF = np.full(H, 0.5)
    MCR = np.full(H, 0.5)
    mem = 0
    X = rng.uniform(lo, hi, size=(pop, n))
    fit = np.array([fun(x) for x in X])
    evals = pop
    best_i = int(np.argmin(fit))
    best_x, best_f = X[best_i].copy(), fit[best_i]
    history = [(evals, best_f)]
    p = 0.15
    while evals < budget:
        S_F, S_CR, S_w = [], [], []
        order = np.argsort(fit)
        for i in range(pop):
            if evals >= budget:
                break
            ri = rng.integers(0, H)
            F = float(np.clip(rng.standard_cauchy() * 0.1 + MF[ri], 0, 1))
            CR = float(np.clip(rng.normal(MCR[ri], 0.1), 0, 1))
            pbest_idx = order[rng.integers(0, max(1, int(p * pop)))]
            idxs = [j for j in range(pop) if j != i]
            r1, r2 = rng.choice(idxs, 2, replace=False)
            mutant = X[i] + F * (X[pbest_idx] - X[i]) + F * (X[r1] - X[r2])
            mask = rng.random(n) < CR
            if not np.any(mask):
                mask[rng.integers(0, n)] = True
            trial = np.clip(np.where(mask, mutant, X[i]), lo, hi)
            ft = fun(trial)
            evals += 1
            if ft < fit[i]:
                S_F.append(F); S_CR.append(CR)
                S_w.append(fit[i] - ft)
                X[i], fit[i] = trial, ft
                if ft < best_f:
                    best_f, best_x = ft, trial.copy()
            history.append((evals, best_f))
        if S_F:
            w = np.array(S_w) / np.sum(S_w)
            MF[mem] = np.sum(w * np.array(S_F) ** 2) / np.sum(w * np.array(S_F))
            MCR[mem] = np.sum(w * np.array(S_CR) ** 2) / np.sum(w * np.array(S_CR))
            mem = (mem + 1) % H
    return best_x, float(best_f), history


def pso(fun, bounds, budget=5000, pop=30, seed=0):
    rng = np.random.default_rng(seed)
    n = len(bounds)
    lo = np.array([b[0] for b in bounds], dtype=float)
    hi = np.array([b[1] for b in bounds], dtype=float)
    span = hi - lo
    X = rng.uniform(lo, hi, size=(pop, n))
    V = rng.uniform(-0.1, 0.1, size=(pop, n)) * span
    fit = np.array([fun(x) for x in X])
    evals = pop
    pbest_x = X.copy(); pbest_f = fit.copy()
    g = int(np.argmin(fit))
    best_x, best_f = X[g].copy(), fit[g]
    history = [(evals, best_f)]
    w, c1, c2 = 0.7, 1.5, 1.5
    vmax = 0.2 * span
    while evals < budget:
        for i in range(pop):
            if evals >= budget:
                break
            r1 = rng.random(n); r2 = rng.random(n)
            V[i] = w * V[i] + c1 * r1 * (pbest_x[i] - X[i]) + c2 * r2 * (best_x - X[i])
            V[i] = np.clip(V[i], -vmax, vmax)
            X[i] = np.clip(X[i] + V[i], lo, hi)
            ft = fun(X[i])
            evals += 1
            if ft < pbest_f[i]:
                pbest_f[i], pbest_x[i] = ft, X[i].copy()
                if ft < best_f:
                    best_f, best_x = ft, X[i].copy()
            history.append((evals, best_f))
    return best_x, float(best_f), history


def sa(fun, bounds, budget=5000, seed=0, x0=None):
    rng = np.random.default_rng(seed)
    n = len(bounds)
    lo = np.array([b[0] for b in bounds], dtype=float)
    hi = np.array([b[1] for b in bounds], dtype=float)
    span = hi - lo
    x = rng.uniform(lo, hi) if x0 is None else np.clip(np.asarray(x0, float), lo, hi)
    f = fun(x)
    best_x, best_f = x.copy(), f
    history = [(1, best_f)]
    T0, T1 = 1.0, 1e-3
    evals = 1
    while evals < budget:
        T = T0 * (T1 / T0) ** (evals / budget)
        sigma = 0.12 * (1 - evals / budget) + 0.02
        y = np.clip(x + rng.normal(0, 1, n) * span * sigma, lo, hi)
        fy = fun(y)
        evals += 1
        if fy < f or rng.random() < np.exp((f - fy) / T):
            x, f = y, fy
            if f < best_f:
                best_f, best_x = f, x.copy()
        history.append((evals, best_f))
    return best_x, float(best_f), history


def ga(fun, bounds, budget=5000, pop=50, seed=0):
    rng = np.random.default_rng(seed)
    n = len(bounds)
    lo = np.array([b[0] for b in bounds], dtype=float)
    hi = np.array([b[1] for b in bounds], dtype=float)
    span = hi - lo
    X = rng.uniform(lo, hi, size=(pop, n))
    fit = np.array([fun(x) for x in X])
    evals = pop
    g = int(np.argmin(fit))
    best_x, best_f = X[g].copy(), fit[g]
    history = [(evals, best_f)]
    alpha = 0.5
    while evals < budget:
        newX = np.empty_like(X)
        newX[0] = X[g]  # 精英保留
        new_fit = np.full(pop, np.inf)
        new_fit[0] = fit[g]
        for i in range(1, pop):
            if evals >= budget:
                break
            def sel():
                cands = rng.integers(0, pop, size=3)
                return X[cands[np.argmin(fit[cands])]].copy()
            p1, p2 = sel(), sel()
            gmin = np.minimum(p1, p2)
            gmax = np.maximum(p1, p2)
            child = rng.uniform(gmin - alpha * (gmax - gmin),
                                gmax + alpha * (gmax - gmin))
            child = np.clip(child, lo, hi)
            mut = rng.random(n) < 0.2
            if mut.any():
                child[mut] = np.clip(
                    child[mut] + rng.normal(0, 1, int(mut.sum())) * span[mut] * 0.05,
                    lo[mut], hi[mut])
            newX[i] = child
            ft = fun(child)
            evals += 1
            new_fit[i] = ft
            if ft < best_f:
                best_f, best_x = ft, newX[i].copy()
        X, fit = newX, new_fit
        g = int(np.argmin(fit))
        history.append((evals, best_f))
    return best_x, float(best_f), history


def max_k_interval_coverage(intervals, K):
    """区间最大 k 覆盖：按右端点排序的动态规划，返回 (最大覆盖长度, 选中区间下标)。"""
    segs = sorted([(a, b) for a, b in intervals if b > a], key=lambda s: s[1])
    n = len(segs)
    ends = [s[1] for s in segs]
    starts = [s[0] for s in segs]
    if n == 0 or K <= 0:
        return 0.0, []
    dp = [[-1e18] * (K + 1) for _ in range(n)]
    choice = [[[] for _ in range(K + 1)] for _ in range(n)]
    for i in range(n):
        dp[i][1] = ends[i] - starts[i]
        choice[i][1] = [i]
    for i in range(n):
        for j in range(2, K + 1):
            best, best_choice = -1e18, []
            a, b = starts[i], ends[i]
            for r in range(i):
                cand = dp[r][j - 1] + (b - max(a, ends[r]))
                if cand > best:
                    best = cand
                    best_choice = choice[r][j - 1][:] + [i]
            dp[i][j] = best
            choice[i][j] = best_choice
    best, best_choice = 0.0, []
    for i in range(n):
        for j in range(1, K + 1):
            if dp[i][j] > best:
                best = dp[i][j]
                best_choice = choice[i][j][:]
    return best, best_choice
