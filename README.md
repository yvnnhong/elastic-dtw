# elastic-dtw

Dynamic Time Warping for Python.

Compare two series that may be stretched or compressed in time. The result is a distance and the alignment path that produced it. A series can be one-dimensional or multi-dimensional. A GPS track is a multi-dimensional series: pass a Haversine distance and the same algorithm applies.

## Install

Not published yet.

```bash
pip install -e .
```

## Usage

```python
import numpy as np
from elastic_dtw import DTW

x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
y = np.array([1.0, 2.0, 2.0, 3.0, 4.0, 5.0])

result = DTW().compute(x, y)
print(result.distance)
print(result.path)
```

Latitude and longitude tracks use shape `(n, 2)`. `window` is a Sakoe-Chiba radius.

```python
from elastic_dtw import DTW
from elastic_dtw.distance import haversine

result = DTW(dist=haversine, window=50).compute(track_a, track_b)
```

`DTW` and `Alignment` are imported from the package root. They are defined in `core.py` and `alignment.py`, then re-exported by `src/elastic_dtw/__init__.py`.

## Roadmap

**Now**

- Two series in, distance and path out
- Euclidean distance by default
- Optional window
- Multi-dimensional points, including lat/lon via Haversine

**Next**

- Manhattan and squared Euclidean
- Sakoe-Chiba and Itakura as constraint objects
- Step patterns
- Open-begin and open-end matching
- Pairwise distance matrix for a collection that fits in memory

**Later**

- Derivative DTW
- Soft-DTW
- DTW barycenter averaging
- Alignment plots
- Optional PySpark helpers for very large collections of tracks

## Package

| Path | Role |
| --- | --- |
| `src/elastic_dtw/__init__.py` | Re-exports `DTW` and `Alignment` for `from elastic_dtw import DTW`. |
| `src/elastic_dtw/core.py` | Runs DTW on two series and returns the distance and the path. |
| `src/elastic_dtw/alignment.py` | Holds the result: distance, path, and later warp and plot helpers. |
| `src/elastic_dtw/distance.py` | Point distances: Euclidean, Manhattan, squared Euclidean, and Haversine. |
| `src/elastic_dtw/constraints/window.py` | Sakoe-Chiba and Itakura limits on the alignment. |
| `src/elastic_dtw/constraints/step.py` | Which steps the path is allowed to take. |
| `src/elastic_dtw/variants/derivative.py` | Derivative DTW. |
| `src/elastic_dtw/variants/soft.py` | Soft-DTW. |
| `src/elastic_dtw/barycenter.py` | DTW barycenter averaging. |
| `src/elastic_dtw/matrix.py` | Pairwise distances over a collection of series. |
| `src/elastic_dtw/preprocessing.py` | Z-normalization and differencing. |
| `src/elastic_dtw/plot.py` | Cost-matrix and alignment plots. |
| `src/elastic_dtw/spark/udfs.py` | Spark pandas UDF around `DTW.compute`. |
| `src/elastic_dtw/spark/pairwise.py` | One-to-many and all-pairs comparisons on Spark. |
| `docs/how-dtw-works.md` | Walkthrough of the cost matrix and the path. |

## License

TBD