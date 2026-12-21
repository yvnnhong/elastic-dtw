# main dtw() (univariate + multivariate)
from dataclasses import dataclass
import numpy as np
from typing import Callable

@dataclass
class Alignment:
    distance: float
    path: np.ndarray | None = None

class DTW:
    """
    Compute DTW between two series.

    x, y: shape (n,) or (n, d)
    dist: function that takes two points and returns a float.
          If None, uses Euclidean.
    window: optional Sakoe-Chiba radius (int).
    """
    def __init__(
        self,
        dist: Callable[[np.ndarray, np.ndarray], float] | None = None,
        window: int | None = None,
    ):
        self.dist = dist if dist is not None else self._euclidean
        self.window = window

    @staticmethod
    def _euclidean(a: np.ndarray, b: np.ndarray) -> float:
        return float(np.linalg.norm(a - b))

    def compute(self, x: np.ndarray, y: np.ndarray) -> Alignment:
        n, m = len(x), len(y)
        cost = np.full((n + 1, m + 1), np.inf)
        cost[0, 0] = 0.0

        for i in range(1, n + 1):
            j_start = 1 if self.window is None else max(1, i - self.window)
            j_end = m if self.window is None else min(m, i + self.window)

            for j in range(j_start, j_end + 1):
                d = self.dist(x[i - 1], y[j - 1])
                cost[i, j] = d + min(
                    cost[i - 1, j],
                    cost[i, j - 1],
                    cost[i - 1, j - 1],
                )

        path = self._traceback(cost, n, m)
        return Alignment(distance=float(cost[n, m]), path=path)

    def _traceback(self, cost: np.ndarray, n: int, m: int) -> np.ndarray:
        path = []
        i, j = n, m
        while i > 0 and j > 0:
            path.append((i - 1, j - 1))
            candidates = [
                (cost[i - 1, j], i - 1, j),
                (cost[i, j - 1], i, j - 1),
                (cost[i - 1, j - 1], i - 1, j - 1),
            ]
            _, i, j = min(candidates, key=lambda t: t[0])
        path.reverse()
        return np.array(path)