import math
import pytest
from elastic_dtw.soft import SoftDTW


def test_init():
    A = [(0.0, 0.0), (1.0, 1.0)]
    B = [(0.5, 0.5), (1.5, 1.5)]
    soft = SoftDTW(A, B, W=1, gamma=1.0)
    assert soft.individual_path == A
    assert soft.template_path == B
    assert soft.ROWS == 2
    assert soft.COLS == 2
    assert soft.window == 1
    assert soft.gamma == 1.0


def test_gamma_must_be_positive():
    with pytest.raises(ValueError):
        SoftDTW([(0.0, 0.0)], [(0.0, 0.0)], W=0, gamma=0)
    with pytest.raises(ValueError):
        SoftDTW([(0.0, 0.0)], [(0.0, 0.0)], W=0, gamma=-1.0)


def test_haversine_same_point():
    soft = SoftDTW([(0.0, 0.0)], [(0.0, 0.0)], W=0, gamma=1.0)
    dist = soft._get_haversine_km((0.0, 0.0), (0.0, 0.0))
    assert dist == pytest.approx(0.0)


def test_haversine_known_distance():
    soft = SoftDTW([(0.0, 0.0)], [(1.0, 0.0)], W=0, gamma=1.0)
    dist = soft._get_haversine_km((0.0, 0.0), (1.0, 0.0))
    assert dist == pytest.approx(111.19, rel=1e-2)


def test_identical_series_small_gamma():
    A = [(40.7128, -74.0060), (40.7580, -73.9855)]
    B = [(40.7128, -74.0060), (40.7580, -73.9855)]
    soft = SoftDTW(A, B, W=1, gamma=1e-6)
    distance, dp = soft.soft_dynamic_time_warping()
    assert distance == pytest.approx(0.0, abs=1e-4)
    assert dp[1][1] == pytest.approx(0.0, abs=1e-4)


def test_divergence_identical_is_zero():
    A = [(40.0, -74.0), (41.0, -73.0)]
    B = [(40.0, -74.0), (41.0, -73.0)]
    soft = SoftDTW(A, B, W=1, gamma=1.0)
    assert soft.soft_dtw_divergence() == pytest.approx(0.0, abs=1e-6)


def test_different_series():
    A = [(0.0, 0.0), (1.0, 0.0)]
    B = [(0.5, 0.0), (1.5, 0.0)]
    soft = SoftDTW(A, B, W=2, gamma=1.0)
    distance, dp = soft.soft_dynamic_time_warping()
    assert math.isfinite(distance)
    assert soft.soft_dtw_divergence() > 0.0


def test_softmin_three_equal_values():
    soft = SoftDTW([(0.0, 0.0)], [(0.0, 0.0)], W=0, gamma=1.0)
    assert soft._softmin(0.0, 0.0, 0.0) == pytest.approx(-math.log(3.0))


def test_softmin_ignores_infinity():
    soft = SoftDTW([(0.0, 0.0)], [(0.0, 0.0)], W=0, gamma=1.0)
    assert soft._softmin(float("inf"), 5.0, float("inf")) == pytest.approx(5.0)


def test_softmin_all_infinity():
    soft = SoftDTW([(0.0, 0.0)], [(0.0, 0.0)], W=0, gamma=1.0)
    assert soft._softmin(float("inf"), float("inf"), float("inf")) == float("inf")


def test_returns_matrix():
    A = [(0.0, 0.0), (1.0, 1.0)]
    B = [(0.0, 0.0), (1.0, 1.0)]
    soft = SoftDTW(A, B, W=1, gamma=1.0)
    distance, dp = soft.soft_dynamic_time_warping()
    assert isinstance(dp, list)
    assert len(dp) == 2
    assert len(dp[0]) == 2
    assert distance == dp[-1][-1]


def test_in_band():
    soft = SoftDTW([(0.0, 0.0)] * 5, [(0.0, 0.0)] * 5, W=1, gamma=1.0)
    assert soft._in_band(0, 0) is True
    assert soft._in_band(2, 2) is True
    assert soft._in_band(0, 4) is False
    assert soft._in_band(4, 0) is False


def test_single_point():
    A = [(0.0, 0.0)]
    B = [(0.0, 0.0)]
    soft = SoftDTW(A, B, W=0, gamma=1.0)
    distance, dp = soft.soft_dynamic_time_warping()
    assert distance == pytest.approx(0.0)
    assert dp == [[0.0]]