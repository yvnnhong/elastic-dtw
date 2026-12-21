# How Soft-DTW works

Soft-DTW is the same grid as ordinary DTW, with one change.

Ordinary DTW fills a cell as:

```text
local haversine + min(up, left, diagonal)
```

Soft-DTW fills a cell as:

```text
local haversine + softmin(up, left, diagonal)
```

`min` picks the single cheapest previous cell and throws the other two away. `softmin` blends the three. The cheapest cell still counts the most. The other two still count a little.

## The formula

```text
softmin(a, b, c) = -gamma * log(exp(-a/gamma) + exp(-b/gamma) + exp(-c/gamma))
```

`gamma` is how much blending you allow. It must be greater than 0.

- A small gamma, such as 0.1, stays close to ordinary DTW.
- A large gamma, such as 10, mixes the paths more.
- As gamma goes toward 0, softmin becomes ordinary min, so Soft-DTW becomes ordinary DTW.

Cells outside the Sakoe-Chiba band stay at infinity. Infinity is ignored by the soft minimum, same as a cell that DTW refuses to step on.

## Why it exists

`min` is not smooth. You cannot use ordinary DTW as a loss and take a gradient through it. Soft-DTW is smooth, so you can. Cuturi and Blondel introduced it in 2017 for that reason. It is also the distance used when you want to average several paths.

There is no single backtrack path. Every allowed path contributes a little. If you want the one cheapest path, use `core.py`.

## Identical series do not score exactly 0

The soft minimum sits slightly below the hard minimum. Two copies of the same path can therefore score a small negative number. That is expected.

If you want a score that is 0 when the paths match, use the divergence:

```text
soft(A, B) - 0.5 * soft(A, A) - 0.5 * soft(B, B)
```

## Example

```text
A = [(40.0, -74.0), (41.0, -73.0)]
B = [(40.2, -74.1), (41.1, -73.2)]

soft = SoftDTW(A, B, W=1, gamma=1.0)
distance, matrix = soft.soft_dynamic_time_warping()
corrected = soft.soft_dtw_divergence()
```

`W` is the same window as in ordinary DTW. It is a time limit, measured in observations, not a geographic limit.