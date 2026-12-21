# elastic-dtw

Dynamic Time Warping for two latitude-longitude paths.

Each path is a list of `(lat, lon)` points. The class returns the accumulated Haversine distance in kilometers, the cost matrix, and the alignment path. The window is a Sakoe-Chiba band measured in points, not in kilometers. It limits how far the match can drift in time. It does not limit geographic distance.

## Install

Not published yet.

```bash
pip install -e .
```

## Usage

```python
from elastic_dtw import DTW

individual = [(64.1, -21.9), (64.2, -21.5), (64.4, -21.0)]
template = [(64.0, -22.0), (64.2, -21.4), (64.5, -20.8)]

dtw = DTW(individual, template, W=2)
distance_km, matrix = dtw.dynamic_time_warping()
index_path = dtw.backtrack()
matched_points = dtw.convert_path_indices_to_original_coordinates()
```

`distance_km` is the score. `index_path` is pairs of indexes into the two paths. `matched_points` is those same pairs as `(lat, lon)` coordinates.

`DTW` is defined in `core.py` and re-exported from `src/elastic_dtw/__init__.py`.

## Roadmap

**Now**

- Two lat/lon paths and a window
- Accumulated Haversine distance in kilometers
- Cost matrix
- Index path and the matching coordinates

**Next**

- Tests for a known distance and a known path
- Package import (`from elastic_dtw import DTW`)

**Later**

- A second local distance, only if this one is no longer enough
- Pairwise comparison of many paths
- Plots of the path
- Optional PySpark helpers for very large collections
- A written walkthrough of the cost matrix

## Files

| Path | Role |
| --- | --- |
| `src/elastic_dtw/__init__.py` | Re-exports `DTW` for `from elastic_dtw import DTW`. |
| `src/elastic_dtw/core.py` | Compares two lat/lon paths and returns the distance, the matrix, and the path. |
| `tests/test_core.py` | Checks a known pair of paths against a known distance and path. |
| `docs/how-dtw-works.md` | Walkthrough of the cost matrix and the path. |

## License

TBD