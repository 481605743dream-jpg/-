# -*- coding: utf-8 -*-
"""问题 2 的鲁棒投放策略：在位置/姿态/时序误差下最大化期望遮蔽时长。"""

from __future__ import annotations

import json
import os

import numpy as np

import smoke_model as sm
from algorithms import sa


BASE = r"D:\数学建模\2025A_烟幕干扰弹"


def scenario_mask(missile0, drone0, theta, v, t_rel, tau, dt=0.02):
    t = np.arange(0.0, 80.0 + dt, dt)
    u = sm.heading_uv(theta)
    release = drone0 + v * t_rel * u
    det = release + v * tau * u
    det[2] -= 0.5 * sm.G * tau ** 2
    t_det = t_rel + tau
    c = np.broadcast_to(det[None, :], (len(t), 3)).copy()
    active = (t >= t_det) & (t <= t_det + sm.CLOUD_LIFE)
    c[active, 2] -= sm.CLOUD_SINK * (t[active] - t_det)
    u_m = -missile0 / np.linalg.norm(missile0)
    pm = missile0[None, :] + np.outer(t, sm.MISSILE_V * u_m)
    d = sm.point_segment_distance(c, pm, np.broadcast_to(sm.TARGET, pm.shape))
    return active & (d <= sm.CLOUD_R)


def duration_of(missile0, drone0, theta, v, t_rel, tau, dt=0.02):
    m = scenario_mask(missile0, drone0, theta, v, t_rel, tau, dt)
    return sm.interval_duration(m, dt)


def make_scenarios(n, seed=1):
    rng = np.random.default_rng(seed)
    d0 = sm.DRONES["FY1"]
    m0 = sm.MISSILES["M1"]
    scenarios = []
    for _ in range(n):
        scenarios.append((
            d0 + rng.uniform(-10, 10, 3),
            m0 + rng.uniform(-20, 20, 3),
            rng.uniform(-0.3, 0.3),
            rng.uniform(-1, 1),
            rng.uniform(-0.05, 0.05),
            rng.uniform(-0.02, 0.02),
        ))
    return scenarios


def robust_fun(scenarios):
    def fun(x):
        theta, v, t_rel, tau = x
        z_d = sm.DRONES["FY1"][2] - 0.5 * sm.G * tau ** 2
        if z_d < 60.0:
            return 1000.0 + 1000.0 * (60.0 - z_d)
        total = 0.0
        for drone0, missile0, dth, dv, dtr, dtau in scenarios:
            total += duration_of(missile0, drone0, theta + dth, v + dv,
                                 t_rel + dtr, tau + dtau)
        return -total / len(scenarios)
    return fun


def main():
    q2 = json.load(open(os.path.join(BASE, "q2_result.json"), encoding="utf-8"))
    x0 = [q2["theta"], q2["v"], q2["t_rel"], q2["tau"]]
    scenarios = make_scenarios(160, seed=7)
    bounds = [(0.0, 360.0), (70.0, 140.0), (0.0, 60.0), (0.5, 35.0)]
    x, f, _ = sa(robust_fun(scenarios), bounds, budget=2500, seed=11, x0=x0)
    theta, v, t_rel, tau = x

    nom = duration_of(sm.MISSILES["M1"], sm.DRONES["FY1"], theta, v, t_rel, tau)
    test_scenarios = make_scenarios(1000, seed=99)
    vals = []
    for drone0, missile0, dth, dv, dtr, dtau in test_scenarios:
        vals.append(duration_of(missile0, drone0, theta + dth, v + dv,
                                t_rel + dtr, tau + dtau))
    vals = np.array(vals)
    det_vals = []
    for drone0, missile0, dth, dv, dtr, dtau in test_scenarios:
        det_vals.append(duration_of(missile0, drone0,
                                    q2["theta"] + dth, q2["v"] + dv,
                                    q2["t_rel"] + dtr, q2["tau"] + dtau))
    det_vals = np.array(det_vals)

    out = {
        "robust_strategy": {"theta": float(theta), "v": float(v),
                            "t_rel": float(t_rel), "tau": float(tau),
                            "nominal": nom},
        "robust": {
            "mean": float(vals.mean()), "std": float(vals.std()),
            "min": float(vals.min()), "max": float(vals.max()),
            "p5": float(np.percentile(vals, 5)),
            "p95": float(np.percentile(vals, 95)),
        },
        "deterministic": {
            "nominal": q2["duration"],
            "mean": float(det_vals.mean()), "std": float(det_vals.std()),
            "min": float(det_vals.min()), "max": float(det_vals.max()),
            "p5": float(np.percentile(det_vals, 5)),
            "p95": float(np.percentile(det_vals, 95)),
        },
    }
    with open(os.path.join(BASE, "robust_q2.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
