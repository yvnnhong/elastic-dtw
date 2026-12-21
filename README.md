# elastic-dtw

Dynamic Time Warping for Python.

Supports univariate and multivariate series, window constraints, custom local distances (including Haversine for GPS tracks), and optional PySpark for large pairwise comparisons.

## Install

```bash
pip install elastic-dtw
```

## Quick start

```python
import numpy as np
from elastic_dtw import dtw

x = np.array([1, 2, 3, 4, 5])
y = np.array([1, 2, 2, 3, 4, 5])

result = dtw(x, y)
print(result.distance)
print(result.path)
```

## Features

- Distance-only or full warping path
- Univariate and multivariate series
- Sakoe-Chiba and Itakura windows
- Custom local distances (Euclidean, Manhattan, Haversine, or any callable)
- Optional Soft-DTW and DTW Barycenter Averaging
- Optional PySpark helpers for large collections of tracks

## Status

Early. Core algorithm and basic API are under construction.