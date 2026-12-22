# barycenter file.
# DTW Barycenter Averaging (Petitjean, Ketterlin, and Gancarski, 2011).
import math
from elastic_dtw.core import DTW


class Barycenter:
    def __init__(
        self,
        series: list[list[tuple[float, float]]],
        W: int,
        max_iter: int = 10,
    ):
        """
        Average several latitude-longitude paths under ordinary DTW.

        A plain average lines the paths up by index. If one eagle is a day
        late, day 50 gets averaged with the wrong place and the shape is
        smeared. DBA aligns first, then averages.

        series is a list of paths. Each path is a list of (lat, lon) points.
        W is the Sakoe-Chiba window passed straight through to DTW in core.py.
        max_iter is how many align-then-average rounds to run. The default is 10.
        The loop also stops early when a round does not move any point.

        The result has the same length as the starting path. The starting path
        is the input path whose length is in the middle. This is the hard-DTW
        average. It is not the soft-DTW barycenter.

        Example:
            A = [(40.0, -74.0), (41.0, -73.0), (42.0, -72.0)]
            B = [(40.2, -74.1), (41.2, -73.1), (42.2, -72.1)]
            average = Barycenter([A, B], W=2, max_iter=10)
            path = average.compute()
        """
        if len(series) == 0:
            raise ValueError("series must contain at least one path")
        if max_iter < 1:
            raise ValueError("max_iter must be at least 1")
        self.series = series
        self.window: int = W
        self.max_iter: int = max_iter

    def compute(self) -> list[tuple[float, float]]:
        """
        Returns the average path as a list of (lat, lon) points.

        One round does two things:

        1. Align. For every input path, run DTW against the current average
           and keep the backtrack path.
        2. Update. For each point of the average, collect every input point
           that the alignment paired with it, and replace that average point
           with their mean.

        Latitude is an ordinary mean. Longitude is a circular mean, so
        179 and -179 meet near 180 instead of near 0.

        The average is a local result. A different starting path can finish
        in a different place. It is not guaranteed to be the single best
        average of the whole set.

        Example:
            A = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
            B = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
            path = Barycenter([A, B], W=1).compute()
            # path is A, because the two inputs are the same
        """
        current = self._copy_path(self._starting_path())
        for _ in range(self.max_iter):
            updated = self._one_round(current)
            if self._did_not_move(current, updated):
                current = updated
                break
            current = updated
        self.barycenter = current
        return current

    def _starting_path(self) -> list[tuple[float, float]]:
        """
        The input path whose length sits in the middle.
        If two paths share that length, the earlier one in the list is used.
        """
        lengths = []
        for path in self.series:
            lengths.append(len(path))
        ordered = sorted(lengths)
        middle_length = ordered[(len(ordered) - 1) // 2]
        for path in self.series:
            if len(path) == middle_length:
                return path
        return self.series[0]

    def _one_round(
        self, current: list[tuple[float, float]]
    ) -> list[tuple[float, float]]:
        """
        Align every series to `current`, then average the matched points.

        DTW is called with the series on the rows and the current average
        on the columns. A backtrack pair (r, c) means series[r] is matched
        to average[c].
        """
        buckets = []
        for _ in range(len(current)):
            buckets.append([])

        for path in self.series:
            dtw = DTW(path, current, self.window)
            dtw.dynamic_time_warping()
            alignment = dtw.backtrack()
            for r, c in alignment:
                buckets[c].append(path[r])

        updated = []
        for c in range(len(current)):
            if len(buckets[c]) == 0:
                updated.append(current[c])
            else:
                updated.append(self._mean_lat_lon(buckets[c]))
        return updated

    def _mean_lat_lon(
        self, points: list[tuple[float, float]]
    ) -> tuple[float, float]:
        """
        Mean of a list of (lat, lon) points.
        Latitude is arithmetic. Longitude is circular.
        """
        lat_sum = 0.0
        sin_sum = 0.0
        cos_sum = 0.0
        count = len(points)
        for lat, lon in points:
            lat_sum = lat_sum + lat
            lon_radians = math.radians(lon)
            sin_sum = sin_sum + math.sin(lon_radians)
            cos_sum = cos_sum + math.cos(lon_radians)
        mean_lat = lat_sum / count
        mean_lon = math.degrees(math.atan2(sin_sum, cos_sum))
        return (mean_lat, mean_lon)

    def _did_not_move(
        self,
        before: list[tuple[float, float]],
        after: list[tuple[float, float]],
    ) -> bool:
        """
        True when every point moved by less than 1 meter.
        """
        for i in range(len(before)):
            if self._get_haversine_km(before[i], after[i]) >= 0.001:
                return False
        return True

    def _copy_path(
        self, path: list[tuple[float, float]]
    ) -> list[tuple[float, float]]:
        copied = []
        for lat, lon in path:
            copied.append((lat, lon))
        return copied

    def _get_haversine_km(
        self, p1: tuple[float, float], p2: tuple[float, float]
    ) -> float:
        """
        Kilometers between two (lat, lon) points on a sphere of radius 6371 km.
        Same formula as core.py.
        """
        lat1, lon1 = math.radians(p1[0]), math.radians(p1[1])
        lat2, lon2 = math.radians(p2[0]), math.radians(p2[1])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        R = 6371
        return R * c