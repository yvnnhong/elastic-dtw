import math
import pytest
from elastic_dtw.core import DTW


def test_init():
    A = [(0.0, 0.0), (1.0, 1.0)]
    B = [(0.5, 0.5), (1.5, 1.5)]
    dtw = DTW(A, B, W=1)
    assert dtw.individual_path == A
    assert dtw.template_path == B
    assert dtw.ROWS == 2
    assert dtw.COLS == 2
    assert dtw.window == 1


def test_haversine_same_point():
    dtw = DTW([(0.0, 0.0)], [(0.0, 0.0)], W=0)
    dist = dtw._get_haversine_km((0.0, 0.0), (0.0, 0.0))
    assert dist == pytest.approx(0.0)


def test_haversine_known_distance():
    # Approximately 111.19 km per degree of latitude at equator
    dtw = DTW([(0.0, 0.0)], [(1.0, 0.0)], W=0)
    dist = dtw._get_haversine_km((0.0, 0.0), (1.0, 0.0))
    assert dist == pytest.approx(111.19, rel=1e-2)


def test_identical_series_zero_distance():
    A = [(40.7128, -74.0060), (40.7580, -73.9855)]
    B = [(40.7128, -74.0060), (40.7580, -73.9855)]
    dtw = DTW(A, B, W=1)
    distance, dp = dtw.dynamic_time_warping()
    assert distance == pytest.approx(0.0)
    assert dp[1][1] == pytest.approx(0.0)


def test_simple_two_point_series():
    A = [(0.0, 0.0), (1.0, 0.0)]
    B = [(0.0, 0.0), (1.0, 0.0)]
    dtw = DTW(A, B, W=1)
    distance, dp = dtw.dynamic_time_warping()
    assert distance == pytest.approx(0.0)


def test_different_series():
    A = [(0.0, 0.0), (1.0, 0.0)]
    B = [(0.5, 0.0), (1.5, 0.0)]
    dtw = DTW(A, B, W=2)
    distance, dp = dtw.dynamic_time_warping()
    assert distance > 0.0
    assert math.isfinite(distance)


def test_window_restricts_path():
    A = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)]
    B = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)]
    dtw_narrow = DTW(A, B, W=0)
    distance_narrow, _ = dtw_narrow.dynamic_time_warping()
    dtw_wide = DTW(A, B, W=3)
    distance_wide, _ = dtw_wide.dynamic_time_warping()
    # Identical series should both be zero regardless of window
    assert distance_narrow == pytest.approx(0.0)
    assert distance_wide == pytest.approx(0.0)


def test_backtrack_identical():
    A = [(0.0, 0.0), (1.0, 0.0)]
    B = [(0.0, 0.0), (1.0, 0.0)]
    dtw = DTW(A, B, W=1)
    dtw.dynamic_time_warping()
    path = dtw.backtrack()
    assert path[0] == (0, 0)
    assert path[-1] == (1, 1)
    assert len(path) >= 2


def test_convert_path_to_coordinates():
    A = [(40.0, -74.0), (41.0, -73.0)]
    B = [(40.5, -74.5), (41.5, -73.5)]
    dtw = DTW(A, B, W=1)
    dtw.dynamic_time_warping()
    dtw.backtrack()
    coords = dtw.convert_path_indices_to_original_coordinates()
    assert len(coords) >= 2
    assert coords[0] == ((40.0, -74.0), (40.5, -74.5))
    assert coords[-1] == ((41.0, -73.0), (41.5, -73.5))


def test_single_point():
    A = [(0.0, 0.0)]
    B = [(0.0, 0.0)]
    dtw = DTW(A, B, W=0)
    distance, dp = dtw.dynamic_time_warping()
    assert distance == pytest.approx(0.0)
    path = dtw.backtrack()
    assert path == [(0, 0)]


def test_in_band():
    dtw = DTW([(0.0, 0.0)] * 5, [(0.0, 0.0)] * 5, W=1)
    assert dtw._in_band(0, 0) is True
    assert dtw._in_band(2, 2) is True
    assert dtw._in_band(0, 4) is False
    assert dtw._in_band(4, 0) is False


def test_returns_matrix():
    A = [(0.0, 0.0), (1.0, 1.0)]
    B = [(0.0, 0.0), (1.0, 1.0)]
    dtw = DTW(A, B, W=1)
    distance, dp = dtw.dynamic_time_warping()
    assert isinstance(dp, list)
    assert len(dp) == 2
    assert len(dp[0]) == 2
    assert distance == dp[-1][-1]
