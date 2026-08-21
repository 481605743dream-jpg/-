# -*- coding: utf-8 -*-
"""按专家讲评修正后的圆柱真目标遮蔽判据：
真目标被遮蔽 <=> 上下底面圆周上的每一点都被某个烟幕遮蔽。
"""

from __future__ import annotations

import numpy as np

import smoke_model as sm


RC = 7.0
HC = 10.0
CENTER_XY = (0.0, 200.0)
NTHETA = 36


def target_points(nth=NTHETA):
    th = np.linspace(0.0, 2.0 * np.pi, nth, endpoint=False)
    pts = []
    for zc in (0.0, HC):
        for t in th:
            pts.append([RC * np.cos(t), CENTER_XY[1] + RC * np.sin(t), zc])
    return np.asarray(pts, dtype=float)


PTS = target_points()


def cloud_and_missile(dkey, mkey, theta, v, t_rel, tau, t, dt):
    u = sm.heading_uv(theta)
    release = sm.DRONES[dkey] + v * t_rel * u
    det = release + v * tau * u
    det[2] -= 0.5 * sm.G * tau ** 2
    t_det = t_rel + tau
    C = np.broadcast_to(det[None, :], (len(t), 3)).copy()
    active = (t >= t_det) & (t <= t_det + sm.CLOUD_LIFE)
    C[active, 2] -= sm.CLOUD_SINK * (t[active] - t_det)
    pm = sm.missile_pos(mkey, t)
    return C, pm, active


def segment_distance_matrix(C, pm, pts=PTS):
    """C:(N,3), pm:(N,3), pts:(M,3) -> (N,M) 点到线段距离。"""
    ab = pts[None, :, :] - pm[:, None, :]
    ap = C[:, None, :] - pm[:, None, :]
    denom = np.einsum("nmp,nmp->nm", ab, ab)
    s = np.einsum("nmp,nmp->nm", ap, ab) / np.maximum(denom, 1e-12)
    s = np.clip(s, 0.0, 1.0)
    proj = pm[:, None, :] + s[:, :, None] * ab
    return np.linalg.norm(C[:, None, :] - proj, axis=2)


def single_cloud_mask(mkey, dkey, theta, v, t_rel, tau,
                      tmax=80.0, dt=0.02):
    t = np.arange(0.0, tmax + dt, dt)
    C, pm, active = cloud_and_missile(dkey, mkey, theta, v, t_rel, tau, t, dt)
    d = segment_distance_matrix(C, pm)
    max_d = d.max(axis=1)
    return active & (max_d <= sm.CLOUD_R), t


def multi_cloud_mask(mkey, bombs, tmax=80.0, dt=0.02):
    """bombs: 列表 [(dkey, theta, v, t_rel, tau), ...]；协同遮蔽判据。"""
    t = np.arange(0.0, tmax + dt, dt)
    dists = []
    for dkey, theta, v, t_rel, tau in bombs:
        C, pm, active = cloud_and_missile(dkey, mkey, theta, v, t_rel, tau, t, dt)
        d = segment_distance_matrix(C, pm)
        d = np.where(active[:, None], d, np.inf)
        dists.append(d)
    if not dists:
        return np.zeros_like(t, dtype=bool), t
    dists = np.stack(dists, axis=0)  # (K,N,M)
    min_d = dists.min(axis=0)        # (N,M)
    max_min = min_d.max(axis=1)      # (N,)
    return max_min <= sm.CLOUD_R, t


def single_duration(mkey, dkey, theta, v, t_rel, tau,
                    tmax=80.0, dt=0.02):
    mask, _ = single_cloud_mask(mkey, dkey, theta, v, t_rel, tau, tmax, dt)
    return sm.interval_duration(mask, dt)


def multi_duration(mkey, bombs, tmax=80.0, dt=0.02):
    mask, _ = multi_cloud_mask(mkey, bombs, tmax, dt)
    return sm.interval_duration(mask, dt)


def continuous_intervals(mask, dt=0.02):
    return sm.continuous_intervals(mask, dt)
