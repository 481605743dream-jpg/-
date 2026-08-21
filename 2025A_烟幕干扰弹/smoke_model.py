# -*- coding: utf-8 -*-
"""2025 高教社杯 A 题：烟幕干扰弹投放策略的物理模型与遮蔽时间计算。

约定：
- t=0 为警戒雷达发现导弹、控制中心下达任务的时刻；
- 原点为假目标，真目标为圆心 (0,200,0)、半径 7 m、高 10 m 的圆柱；
- 导弹沿指向假目标（原点）的直线以 300 m/s 匀速飞行；
- 无人机瞬时调整航向后做等高度匀速直线飞行；
- 烟幕弹投放后只受重力，起爆后云团中心以 3 m/s 匀速下沉；
- 有效遮蔽条件：导弹与真目标中心 (0,200,5) 的视线线段与以云团中心为球心、
  半径 10 m 的球相交，且时间处于起爆后 20 s 内。
"""

from __future__ import annotations

import numpy as np

G = 9.8          # 重力加速度 m/s^2
CLOUD_R = 10.0   # 云团有效半径 m
CLOUD_SINK = 3.0 # 云团下沉速度 m/s
CLOUD_LIFE = 20.0
MISSILE_V = 300.0
TARGET = np.array([0.0, 200.0, 5.0])   # 真目标中心参考点

DRONES = {
    "FY1": np.array([17800.0, 0.0, 1800.0]),
    "FY2": np.array([12000.0, 1400.0, 1400.0]),
    "FY3": np.array([6000.0, -3000.0, 700.0]),
    "FY4": np.array([11000.0, 2000.0, 1800.0]),
    "FY5": np.array([13000.0, -2000.0, 1300.0]),
}

MISSILES = {
    "M1": np.array([20000.0, 0.0, 2000.0]),
    "M2": np.array([19000.0, 600.0, 2100.0]),
    "M3": np.array([18000.0, -600.0, 1900.0]),
}


def heading_uv(theta_deg: float) -> np.ndarray:
    th = np.deg2rad(theta_deg)
    return np.array([np.cos(th), np.sin(th), 0.0])


def missile_pos(mkey: str, t: np.ndarray) -> np.ndarray:
    p0 = MISSILES[mkey]
    u = -p0 / np.linalg.norm(p0)
    return p0[None, :] + np.outer(np.asarray(t, dtype=float), MISSILE_V * u)


def bomb_cloud_center(drone_start: np.ndarray, theta_deg: float, v: float,
                      t_rel: float, tau: float, t: np.ndarray) -> np.ndarray:
    """返回 t 时刻云团中心坐标；t 需已含起爆后 20 s 窗口。"""
    t = np.asarray(t, dtype=float)
    u = heading_uv(theta_deg)
    release = drone_start + v * t_rel * u
    det = release + v * tau * u
    det[2] -= 0.5 * G * tau ** 2
    t_det = t_rel + tau
    c = np.broadcast_to(det[None, :], (len(t), 3)).copy()
    mask = (t >= t_det) & (t <= t_det + CLOUD_LIFE)
    c[mask, 2] -= CLOUD_SINK * (t[mask] - t_det)
    return c, mask


def point_segment_distance(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """点 p (N,3) 到线段 [a,b] (N,3) 的距离。"""
    ab = b - a
    ap = p - a
    t = np.einsum("ij,ij->i", ap, ab) / np.maximum(
        np.einsum("ij,ij->i", ab, ab), 1e-12)
    t = np.clip(t, 0.0, 1.0)
    proj = a + t[:, None] * ab
    return np.linalg.norm(p - proj, axis=1)


def single_bomb_mask(mkey: str, drone_start: np.ndarray, theta_deg: float,
                     v: float, t_rel: float, tau: float,
                     tmax: float = 80.0, dt: float = 0.02) -> tuple[np.ndarray, np.ndarray]:
    t = np.arange(0.0, tmax + dt, dt)
    pm = missile_pos(mkey, t)
    cloud, active = bomb_cloud_center(drone_start, theta_deg, v, t_rel, tau, t)
    d = point_segment_distance(cloud, pm, np.broadcast_to(TARGET, pm.shape))
    return active & (d <= CLOUD_R), t


def interval_duration(mask: np.ndarray, dt: float = 0.02) -> float:
    return float(np.count_nonzero(mask) * dt)


def union_duration(masks: list[np.ndarray], dt: float = 0.02) -> float:
    if not masks:
        return 0.0
    u = np.zeros_like(masks[0], dtype=bool)
    for m in masks:
        u |= m
    return float(np.count_nonzero(u) * dt)


def continuous_intervals(mask: np.ndarray, dt: float = 0.02) -> list[tuple[float, float]]:
    idx = np.flatnonzero(mask)
    if len(idx) == 0:
        return []
    starts, ends = [], []
    s = idx[0]
    prev = idx[0]
    for i in idx[1:]:
        if i - prev > 1:
            starts.append(s * dt)
            ends.append(prev * dt + dt)
            s = i
        prev = i
    starts.append(s * dt)
    ends.append(prev * dt + dt)
    return list(zip(starts, ends))
