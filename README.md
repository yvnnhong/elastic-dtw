# elastic-dtw

This is a Dynamic Time Warping library, written specifically for comparing latitude-longitude paths.

Each path is a list of `(lat, lon)` points. Comparing two paths returns the accumulated Haversine distance in kilometers, the cost matrix, and the alignment path. `r * (len(template) / len(individual))` is the diagonal of the resulting matrix. `W` is how far a cell may sit from it in either direction. 

Please note that `core.py`, `soft.py`, and `barycenter.py` only take lists of (lat, lon) as input, and only score them with the haversine. They do NOT take a generic 1-D series.

## Install

Not published yet. Still in progress. 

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

`distance_km` is the score. `index_path` is pairs of indexes into the two paths. `matched_points` is those same pairs as coordinates.

## Testing
From the project root:

```bash
pip install -e .
python -m pytest tests/test_core.py tests/test_soft.py
```

## Repository

```text
elastic-dtw/
├── README.md
├── pyproject.toml
├── docs/
│   └── how-dtw-works.md
│   └── how-soft-dtw-works.md
│   └── how-barycenter-works.md
├── src/elastic_dtw/
│   ├── __init__.py
│   ├── core.py
│   ├── soft.py
│   ├── barycenter.py
│   └── spark/
│       ├── __init__.py
│       ├── udfs.py
│       ├── pairwise.py
|       └── README.md # Explains when a user should use Spark. 
└── tests/   
        └── test_core.py
        └── test_soft.py
        └── test_barycenter.py
```

| Path | Role |
| --- | --- |
| `src/elastic_dtw/__init__.py` | Re-exports `DTW` for `from elastic_dtw import DTW`. |
| `src/elastic_dtw/core.py` | Compares two lat/lon paths and returns the distance, the matrix, and the path. |
| `src/elastic_dtw/soft.py` | Soft-DTW, a differentiable distance. |
| `src/elastic_dtw/barycenter.py` | DTW barycenter averaging. |
| `src/elastic_dtw/spark/__init__.py` | Spark entry point. Importing it requires PySpark. |
| `src/elastic_dtw/spark/udfs.py` | Pandas UDF that calls `DTW` on each pair. |
| `src/elastic_dtw/spark/pairwise.py` | One-to-many and all-pairs comparisons, including a broadcast reference path. |
| `tests/test_core.py` | Checks a known pair of paths against a known distance and path. |
| `docs/how-dtw-works.md` | Walkthrough of the cost matrix and the path. |
| `pyproject.toml` | Package name, dependencies, and install settings. |

## License

MIT 