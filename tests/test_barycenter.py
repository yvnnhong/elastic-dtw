import pytest
from elastic_dtw.barycenter import Barycenter


def test_identical_paths_stay_the_same():
    A = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
    B = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
    path = Barycenter([A, B], W=1, max_iter=5).compute()
    assert path == [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]


def test_one_path_is_returned_unchanged():
    A = [(40.0, -74.0), (41.0, -73.0)]
    path = Barycenter([A], W=1).compute()
    assert path == [(40.0, -74.0), (41.0, -73.0)]


def test_shifted_paths_meet_in_the_middle():
    A = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
    B = [(0.5, 0.0), (1.5, 0.0), (2.5, 0.0)]
    path = Barycenter([A, B], W=2, max_iter=10).compute()
    assert path[0][0] == pytest.approx(0.25)
    assert path[1][0] == pytest.approx(1.25)
    assert path[2][0] == pytest.approx(2.25)
    assert path[0][1] == pytest.approx(0.0)
    assert path[1][1] == pytest.approx(0.0)
    assert path[2][1] == pytest.approx(0.0)


def test_lat_lon_example():
    A = [(40.0, -74.0), (41.0, -73.0), (42.0, -72.0)]
    B = [(40.2, -74.1), (41.2, -73.1), (42.2, -72.1)]
    path = Barycenter([A, B], W=2, max_iter=10).compute()
    assert path[0][0] == pytest.approx(40.1)
    assert path[0][1] == pytest.approx(-74.05)
    assert path[1][0] == pytest.approx(41.1)
    assert path[1][1] == pytest.approx(-73.05)
    assert path[2][0] == pytest.approx(42.1)
    assert path[2][1] == pytest.approx(-72.05)


def test_longitude_wraps_the_right_way():
    A = [(0.0, 179.0)]
    B = [(0.0, -179.0)]
    path = Barycenter([A, B], W=0, max_iter=5).compute()
    assert path[0][0] == pytest.approx(0.0)
    assert path[0][1] == pytest.approx(180.0)


def test_result_keeps_the_median_length():
    short = [(0.0, 0.0), (1.0, 0.0)]
    middle = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
    long = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)]
    path = Barycenter([short, middle, long], W=2, max_iter=5).compute()
    assert len(path) == 3


def test_does_not_change_the_input_path():
    A = [(40.0, -74.0), (41.0, -73.0)]
    B = [(40.2, -74.1), (41.2, -73.1)]
    original = [(40.0, -74.0), (41.0, -73.0)]
    Barycenter([A, B], W=1, max_iter=5).compute()
    assert A == original


def test_empty_series_raises():
    with pytest.raises(ValueError):
        Barycenter([], W=1)


def test_max_iter_must_be_at_least_one():
    A = [(0.0, 0.0), (1.0, 0.0)]
    with pytest.raises(ValueError):
        Barycenter([A], W=1, max_iter=0)


def test_stores_barycenter_on_the_object():
    A = [(0.0, 0.0), (1.0, 0.0)]
    B = [(0.0, 0.0), (1.0, 0.0)]
    average = Barycenter([A, B], W=1)
    path = average.compute()
    assert average.barycenter == path