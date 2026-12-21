import math

class SoftDTW:
    def __init__(
        self,
        A: list[tuple[float, float]],
        B: list[tuple[float, float]],
        W: int,
        gamma: float,
    ):
        """
        Soft-DTW between two latitude-longitude series.

        A and B are lists of (lat, lon) points, for example
        [(lat1, lon1), (lat2, lon2), (lat3, lon3)].
        A goes on the rows. B goes on the columns.

        This is the same algorithm as DTW in core.py, with one change.
        DTW picks the single cheapest previous cell with min().
        Soft-DTW blends the three previous cells with a soft minimum.
        The cheapest cell still counts the most. The other two still count a little.

        gamma is the smoothing amount, and it must be greater than 0.
        A small gamma, such as 0.1, stays close to ordinary DTW.
        A large gamma, such as 10, blends the paths more.

        Window is the Sakoe-Chiba band, measured in observations, same as core.py.
        It is a time limit, not a geographic limit.

        Example:
            A = [(40.0, -74.0), (41.0, -73.0)]
            B = [(40.2, -74.1), (41.1, -73.2)]
            soft = SoftDTW(A, B, W=1, gamma=1.0)
            distance, matrix = soft.soft_dynamic_time_warping()

        Important: the number is not zero when the two series are identical,
        unless gamma is extremely small. The soft minimum sits a little below
        the hard minimum, so the score can be slightly negative.
        Use soft_dtw_divergence() if you want identical series to score 0.
        """
        if gamma <= 0:
            raise ValueError("gamma must be greater than 0")
        self.individual_path: list[tuple[float, float]] = A  # rows
        self.template_path: list[tuple[float, float]] = B  # columns
        self.ROWS = len(self.individual_path)
        self.COLS = len(self.template_path)
        self.window: int = W
        self.gamma: float = gamma

    def soft_dynamic_time_warping(self) -> tuple[float, list]:
        """
        Returns (soft distance, cost matrix).

        The matrix looks like this:

            B0 B1 B2
         A0 [] [] []
         A1 [] [] []
         A2 [] [] []

        Ordinary DTW fills a cell as:

            local haversine + min(up, left, diagonal)

        Soft-DTW fills a cell as:

            local haversine + softmin(up, left, diagonal)

        softmin(a, b, c) = -gamma * log(exp(-a/gamma) + exp(-b/gamma) + exp(-c/gamma))

        When gamma gets very small, softmin becomes ordinary min, so this
        becomes ordinary DTW. Cells outside the Sakoe-Chiba band stay at
        infinity and are ignored by the soft minimum.

        There is no single backtrack path. Soft-DTW mixes every allowed path.
        The hard path still lives in core.py.

        Example:
            A = [(0.0, 0.0), (1.0, 0.0)]
            B = [(0.0, 0.0), (1.0, 0.0)]
            soft = SoftDTW(A, B, W=1, gamma=1.0)
            distance, matrix = soft.soft_dynamic_time_warping()
        """
        self.dp = []
        for r in range(self.ROWS):
            row = []
            for c in range(self.COLS):
                row.append(float("inf"))
            self.dp.append(row)

        self.dp[0][0] = self._get_haversine_km(
            self.individual_path[0], self.template_path[0]
        )

        # First row. The only legal step is left, so there is nothing to blend.
        first_individual_path_point = self.individual_path[0]
        for c in range(1, self.COLS):
            if not self._in_band(0, c):
                continue
            self.dp[0][c] = self._get_haversine_km(
                first_individual_path_point, self.template_path[c]
            ) + self.dp[0][c - 1]

        # First column. The only legal step is up, so there is nothing to blend.
        first_template_path_point = self.template_path[0]
        for r in range(1, self.ROWS):
            if not self._in_band(r, 0):
                continue
            self.dp[r][0] = self._get_haversine_km(
                self.individual_path[r], first_template_path_point
            ) + self.dp[r - 1][0]

        for r in range(1, self.ROWS):
            for c in range(1, self.COLS):
                if not self._in_band(r, c):
                    continue
                self.dp[r][c] = self._get_haversine_km(
                    self.individual_path[r],
                    self.template_path[c],
                ) + self._get_soft_cost(r, c)

        return (self.dp[self.ROWS - 1][self.COLS - 1], self.dp)

    def soft_dtw_divergence(self) -> float:
        """
        A corrected Soft-DTW score that is 0 when the two series are identical.

        Plain Soft-DTW can be slightly negative on a perfect match, because
        softmin is a little smaller than min. The usual fix (Cuturi and Blondel)
        is:

            soft(A, B) - 0.5 * soft(A, A) - 0.5 * soft(B, B)

        Example:
            A = [(40.0, -74.0), (41.0, -73.0)]
            B = [(40.0, -74.0), (41.0, -73.0)]
            soft = SoftDTW(A, B, W=1, gamma=1.0)
            soft.soft_dtw_divergence()  # 0.0
        """
        distance_ab, _ = self.soft_dynamic_time_warping()

        same_a = SoftDTW(
            self.individual_path,
            self.individual_path,
            self.window,
            self.gamma,
        )
        distance_aa, _ = same_a.soft_dynamic_time_warping()

        same_b = SoftDTW(
            self.template_path,
            self.template_path,
            self.window,
            self.gamma,
        )
        distance_bb, _ = same_b.soft_dynamic_time_warping()

        return distance_ab - (0.5 * distance_aa) - (0.5 * distance_bb)

    def _get_soft_cost(self, r: int, c: int) -> float:
        """
        Soft minimum of the cell above, the cell to the left, and the diagonal.
        Infinity means "this cell was outside the band", so it is left out.
        """
        return self._softmin(
            self.dp[r - 1][c],
            self.dp[r][c - 1],
            self.dp[r - 1][c - 1],
        )

    def _softmin(self, a: float, b: float, c: float) -> float:
        """
        softmin(a, b, c) = -gamma * log(exp(-a/gamma) + exp(-b/gamma) + exp(-c/gamma))

        The code below is the same formula, shifted by the smallest value so
        that exp() does not overflow.

        If every input is infinity, the result is infinity.
        """
        values = []
        if a != float("inf"):
            values.append(a)
        if b != float("inf"):
            values.append(b)
        if c != float("inf"):
            values.append(c)
        if len(values) == 0:
            return float("inf")

        smallest = values[0]
        for value in values:
            if value < smallest:
                smallest = value

        total = 0.0
        for value in values:
            total = total + math.exp(-(value - smallest) / self.gamma)
        return smallest - (self.gamma * math.log(total))

    def _in_band(self, r: int, c: int) -> bool:
        """
        True when column c is within `window` observations of the diagonal
        for row r. Same rule as core.py.
        """
        expected_c = r * (self.COLS / self.ROWS)
        return abs(c - expected_c) <= self.window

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