"""Station placement: the Maximal Covering Location Problem (MCLP).

Choose k station sites to maximise the share of demand that can be reached within the response target.
  max  sum_i w_i z_i
  s.t. z_i <= sum_{j in N(i)} y_j     (zone i is covered only if a chosen site can reach it in time)
       sum_j y_j = k,   y, z binary
Solved exactly with SciPy's MILP (HiGHS); a greedy heuristic is included for comparison.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


def coverage_matrix(times: np.ndarray, target_min: float) -> np.ndarray:
    return times <= target_min


def mclp(weights: np.ndarray, cover: np.ndarray, k: int) -> tuple[list[int], float]:
    n_z, n_s = cover.shape
    if not 1 <= k <= n_s:
        raise ValueError("k must be between 1 and the number of candidate sites")
    c = np.concatenate([np.zeros(n_s), -weights])               # variables: y (sites) then z (zones)
    a_cov = np.hstack([-cover.astype(float), np.eye(n_z)])        # z_i - sum y_j <= 0
    a_k = np.concatenate([np.ones(n_s), np.zeros(n_z)])[None, :]
    res = milp(c, constraints=[LinearConstraint(a_cov, -np.inf, 0), LinearConstraint(a_k, k, k)],
               integrality=np.ones(n_s + n_z), bounds=Bounds(0, 1))
    if not res.success:
        raise RuntimeError(res.message)
    sites = [int(j) for j in np.flatnonzero(res.x[:n_s] > 0.5)]
    return sites, float(weights[cover[:, sites].any(axis=1)].sum())


def greedy(weights: np.ndarray, cover: np.ndarray, k: int) -> tuple[list[int], float]:
    covered = np.zeros(cover.shape[0], dtype=bool)
    sites: list[int] = []
    for _ in range(k):
        gains = [(weights[cover[:, j] & ~covered].sum(), j) for j in range(cover.shape[1]) if j not in sites]
        best = max(gains)[1]
        sites.append(best)
        covered |= cover[:, best]
    return sites, float(weights[covered].sum())
