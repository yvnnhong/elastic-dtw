# How DTW works

DTW (Dynamic Time Warping) compares two paths that were recorded at different times. One eagle might pass a place on day 50. The template path might pass that same place on day 60. DTW is allowed to line those two observations up. A plain point-by-point comparison cannot.

Each path is a list of latitude-longitude points:

```text
[(lat1, lon1), (lat2, lon2), (lat3, lon3)]
```

Latitude is the horizontal stripes. Longitude is the vertical wedges.

## The grid

Put path A down the rows and path B across the columns.

```text
            B0          B1
A0     [ A0 vs B0 ] [ A0 vs B1 ]
A1     [ A1 vs B0 ] [ A1 vs B1 ]
```

Every cell holds a distance in kilometers. The distance between two points is the haversine distance, the great-circle distance on a sphere of radius 6371 km.

## Filling a cell

The first cell is just the haversine between the first point of A and the first point of B.

Every later cell is:

```text
local haversine + the cheapest way to arrive there
```

The three legal arrivals are:

- from directly above (repeat a point of B)
- from directly left (repeat a point of A)
- from the diagonal (step forward in both paths)

"Cheapest" means `min` of those three cells.

## A small example

```text
A = [(40.0, -74.0), (41.0, -73.0)]
B = [(40.2, -74.1), (41.1, -73.2)]
```

The four local distances are about:

| | B0 (40.2, -74.1) | B1 (41.1, -73.2) |
|---|---|---|
| A0 (40.0, -74.0) | 23.8 km | 139.7 km |
| A1 (41.0, -73.0) | 128.6 km | 20.1 km |

The filled cost matrix, with a wide window, is about:

| | B0 | B1 |
|---|---|---|
| A0 | 23.8 | 163.6 |
| A1 | 152.4 | 43.9 |

The bottom-right cell, 43.9 km, is the DTW distance. It is 23.8 + 20.1. The winning path is the diagonal: A0 with B0, then A1 with B1. The other routes are much more expensive, so `min` ignores them.

## The window

The Sakoe-Chiba band stops the path from wandering far from the diagonal.

`window=30` means an observation can match a template observation at most 30 steps away from the diagonal. If these are daily GPS points, that is about 30 days of timing flexibility in either direction. It is a time limit, not a geographic limit. Cells outside the band are left at infinity and are never used.

## The path

Backtracking starts at the bottom-right cell and walks back to the top-left, always stepping to the cheaper of up, left, or diagonal. The result is a list of index pairs, such as `[(0, 0), (1, 1)]`. Those indices are then turned back into the original `(lat, lon)` points.