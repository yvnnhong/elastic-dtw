```markdown
# elastic-dtw

Dynamic Time Warping for Python.

Compare two series that may be stretched or compressed in time. The result is a distance and the alignment path that produced it. Series can be one-dimensional or multi-dimensional. GPS tracks are multi-dimensional series; pass a Haversine distance and the same algorithm applies.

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

For latitude/longitude tracks, shape `(n, 2)`:

```python
from elastic_dtw import DTW
from elastic_dtw.distance import haversine

result = DTW(dist=haversine, window=50).compute(track_a, track_b)
```

`window` is a Sakoe-Chiba radius. It limits how far the alignment can leave the diagonal.

## Roadmap

**Now**

- Two series in, distance and path out
- Euclidean distance by default
- Optional window
- Works for 1D series and for multi-dimensional points, including lat/lon via Haversine

**Next**

- Manhattan and squared Euclidean distances
- Sakoe-Chiba and Itakura windows as explicit constraint objects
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
|---|---|
| `src/elastic_dtw/__init__.py` | Public imports: `DTW` and `Alignment`. |
| `src/elastic_dtw/core.py` | Runs DTW on two series and returns the distance and the path. |
| `src/elastic_dtw/alignment.py` | The result: distance, path, and later warp and plot helpers. |
| `src/elastic_dtw/distance.py` | Point-to-point distances: Euclidean, Manhattan, squared Euclidean, Haversine. |
| `src/elastic_dtw/constraints/window.py` | Sakoe-Chiba and Itakura limits on the alignment. |
| `src/elastic_dtw/constraints/step.py` | Which steps the path is allowed to take. |
| `src/elastic_dtw/variants/derivative.py` | Derivative DTW. |
| `src/elastic_dtw/variants/soft.py` | Soft-DTW. |
| `src/elastic_dtw/barycenter.py` | DTW barycenter averaging. |
| `src/elastic_dtw/matrix.py` | Pairwise distances over a collection of series. |
| `src/elastic_dtw/preprocessing.py` | Z-normalization and differencing. |
| `src/elastic_dtw/plot.py` | Cost-matrix and alignment plots. |
| `src/elastic_dtw/spark/udfs.py` | Spark pandas UDF around `DTW.compute`. |
| `src/elastic_dtw/spark/pairwise.py` | One-to-many and all-pairs comparisons on Spark, including a broadcast reference track. |
| `docs/how-dtw-works.md` | Walkthrough of the cost matrix and the path. |

## License

TBD
```