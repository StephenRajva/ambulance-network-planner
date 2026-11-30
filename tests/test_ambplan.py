import numpy as np
import pytest

from ambplan.city import HOURLY_PROFILE, City, speed_kmh, travel_min
from ambplan.fleet import ambulances_needed, erlang_c
from ambplan.placement import coverage_matrix, greedy, mclp
from ambplan.simulate import allocate_fleet, simulate


def test_hourly_profile_and_city():
    assert HOURLY_PROFILE.sum() == pytest.approx(1.0)
    c = City()
    assert c.demand_weight.sum() == pytest.approx(1.0)
    assert c.n_zones == 100 and c.n_sites == 81


def test_travel_time():
    # 2 km east + 1 km north = 3 km Manhattan x 1.2 road factor = 3.6 km at 35 km/h off-peak = 6.17 min + 1.5 turnout
    assert travel_min(0, 0, 2, 1, hour=3) == pytest.approx(1.5 + 3.6 / 35 * 60)
    assert speed_kmh(18) < speed_kmh(3)


def test_erlang_c_textbook_value():
    # offered load a = 2 Erlangs, 3 servers -> P(wait) = 4/9
    assert erlang_c(2.0, 60.0, 3) == pytest.approx(4 / 9, rel=1e-6)
    assert erlang_c(3.0, 60.0, 3) == 1.0              # unstable system
    assert ambulances_needed(2.0, 60.0, 0.1) == 5      # P(wait) with 4 servers is 0.174; with 5 it is 0.060


def test_mclp_beats_or_matches_greedy_and_hits_known_optimum():
    # 4 zones, 3 sites; site 0 covers zones 0,1; site 1 covers 2; site 2 covers 1,2,3
    w = np.array([0.4, 0.1, 0.3, 0.2])
    cover = np.array([[1, 0, 0], [1, 0, 1], [0, 1, 1], [0, 0, 1]], dtype=bool)
    sites, val = mclp(w, cover, 2)
    assert sorted(sites) == [0, 2] and val == pytest.approx(1.0)
    _, g = greedy(w, cover, 2)
    assert g <= val + 1e-9
    with pytest.raises(ValueError):
        mclp(w, cover, 0)


def test_allocation_one_per_station_then_by_demand():
    c = City()
    homes = allocate_fleet(c, [10, 40, 70], 7)
    assert len(homes) == 7 and set(homes) == {10, 40, 70}
    with pytest.raises(ValueError):
        allocate_fleet(c, [10, 40, 70], 2)


def test_simulation_is_reproducible_and_more_ambulances_help():
    c = City()
    w = c.demand_weight
    sites, _ = mclp(w, coverage_matrix(np.asarray(travel_min(c.x[:, None], c.y[:, None], c.site_x, c.site_y, 18)), 10), 5)
    a = simulate(c, sites, 6, 70, days=7, seed=3)
    b = simulate(c, sites, 6, 70, days=7, seed=3)
    assert np.array_equal(a.response_min, b.response_min)
    assert (a.response_min > 0).all() and 0 < a.utilisation < 1
    more = simulate(c, sites, 12, 70, days=7, seed=3)
    assert more.pct_within(10) >= a.pct_within(10)
