"""A synthetic city: zones on a grid, call demand by zone and hour, and travel times.

Everything here is synthetic and seeded. The service area is a 10 km x 10 km grid of 1 km zones with three dense
centres (think business district, old town, new residential sector) on top of a low base density.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Share of daily calls by hour of day (evening and late-morning peaks); sums to 1
HOURLY_PROFILE = np.array([2.2, 1.8, 1.5, 1.4, 1.5, 2.0, 3.0, 4.2, 5.0, 5.4, 5.6, 5.5,
                           5.2, 5.0, 4.9, 5.0, 5.3, 5.8, 6.2, 6.0, 5.4, 4.6, 3.6, 2.9])
HOURLY_PROFILE = HOURLY_PROFILE / HOURLY_PROFILE.sum()
PEAK_HOURS = set(range(8, 12)) | set(range(17, 21))


@dataclass
class City:
    size_km: int = 10
    seed: int = 11

    def __post_init__(self) -> None:
        rng = np.random.default_rng(self.seed)
        n = self.size_km
        xs, ys = np.meshgrid(np.arange(n) + 0.5, np.arange(n) + 0.5)
        self.x, self.y = xs.ravel(), ys.ravel()           # zone centroids (km)
        centres = [(3.2, 3.5, 1.4, 1.0), (7.0, 6.5, 1.8, 0.8), (4.0, 8.2, 1.2, 0.6)]  # x, y, spread, weight
        dens = 0.08 + sum(w * np.exp(-((self.x - cx) ** 2 + (self.y - cy) ** 2) / (2 * s ** 2)) for cx, cy, s, w in centres)
        dens *= rng.uniform(0.85, 1.15, dens.size)
        self.demand_weight = dens / dens.sum()              # share of calls per zone
        # candidate station sites: every 1 km (zone corners inside the area)
        cx, cy = np.meshgrid(np.arange(1, n) + 0.0, np.arange(1, n) + 0.0)
        self.site_x, self.site_y = cx.ravel(), cy.ravel()

    @property
    def n_zones(self) -> int:
        return self.x.size

    @property
    def n_sites(self) -> int:
        return self.site_x.size


def speed_kmh(hour: int) -> float:
    """Average ambulance road speed: slower in peak hours."""
    return 24.0 if hour in PEAK_HOURS else 35.0


def travel_min(x1, y1, x2, y2, hour: int, road_factor: float = 1.2, turnout_min: float = 1.5):
    """Response time = turnout (crew to vehicle) + Manhattan distance x road factor / speed."""
    dist = (np.abs(np.asarray(x1) - x2) + np.abs(np.asarray(y1) - y2)) * road_factor
    return turnout_min + dist / speed_kmh(hour) * 60.0


def zone_site_times(city: City, hour: int) -> np.ndarray:
    """Matrix [zone, site] of response minutes for a given hour."""
    return travel_min(city.x[:, None], city.y[:, None], city.site_x[None, :], city.site_y[None, :], hour)
