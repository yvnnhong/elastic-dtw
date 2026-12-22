# How the barycenter works

The barycenter is the average path of several latitude-longitude paths.

A plain average pairs them by index. Point 1 with point 1, point 2 with point 2. That smears the shape when one path is late. One eagle may pass a place on day 50. Another may pass it on day 60. Those two observations are the same place, and they should be averaged together.

DTW Barycenter Averaging (DBA) does that. Petitjean, Ketterlin, and Gancarski published it in 2011. It uses the ordinary DTW in `core.py`, not Soft-DTW. The soft version needs a gradient, and this file does not.

## One round

Start with one of the input paths. If the paths have different lengths, the start is the one whose length sits in the middle. The result keeps that length.
Barycenter DTW starts from one real input path, the one whose length is the median. It does not average the lengths. 

Then repeat:

1. Align. Run DTW from every input path to the current average. Keep the backtrack path.
2. Update. Each point of the average collects the input points that were matched to it. Replace that point with their mean.

Latitude uses an ordinary mean. Longitude uses a circular mean, so 179 and -179 meet at 180 instead of at 0.

`W` is the same Sakoe-Chiba window as in `core.py`. It is a time limit, measured in observations, not a geographic limit.

The loop stops when a round does not move any point by 1 meter, or when `max_iter` is reached. The default is 10 rounds.

This is a local average. A different start can finish in a different place.

## A small example

```text
A = [(40.0, -74.0), (41.0, -73.0), (42.0, -72.0)]
B = [(40.2, -74.1), (41.2, -73.1), (42.2, -72.1)]
```

Both paths have length 3, so the start is A.

DTW matches them on the diagonal:

- (40.0, -74.0) with (40.2, -74.1)
- (41.0, -73.0) with (41.2, -73.1)
- (42.0, -72.0) with (42.2, -72.1)

The mean of each pair is:

```text
[(40.1, -74.05), (41.1, -73.05), (42.1, -72.05)]
```

The next round aligns both paths to that mean and the mean does not move, so the loop stops.

## How to use it

```text
from elastic_dtw.barycenter import Barycenter

A = [(40.0, -74.0), (41.0, -73.0), (42.0, -72.0)]
B = [(40.2, -74.1), (41.2, -73.1), (42.2, -72.1)]

average = Barycenter([A, B], W=2, max_iter=10)
path = average.compute()
```

`path` is a list of `(lat, lon)` points.