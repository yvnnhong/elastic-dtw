# spark udf file.
# One pair of lat-lon paths in, one distance out.
import elastic_dtw.core as core
import elastic_dtw.soft as soft


def latlon_distance_udf(window: int, distance: str = "dtw", gamma: float = 1.0):
    """
    Build a pandas UDF for two path columns on the same row.

    The UDF takes two columns and returns one double column.
    Each value is a lat-lon path: array<struct<lat: double, lon: double>>.
    window is the Sakoe-Chiba band.
    distance is "dtw", "soft", or "soft_divergence".
    gamma is used only for the two soft choices.

    Spark sends a batch of rows to Python. This is not a row-at-a-time UDF.
    It still does not split one DTW grid across machines.

    Example:
        from pyspark.sql.functions import col

        score = latlon_distance_udf(window=30)
        out = df.withColumn("distance_km", score(col("path_a"), col("path_b")))
    """
    _check_distance(distance)
    pandas_udf, pandas = _pandas_udf()

    @pandas_udf("double")
    def score(left: pandas.Series, right: pandas.Series) -> pandas.Series:
        distances = []
        index = 0
        left_values = left.tolist()
        right_values = right.tolist()
        while index < len(left_values):
            left_path = _to_path(left_values[index])
            right_path = _to_path(right_values[index])
            distances.append(
                _pair_distance(left_path, right_path, window, distance, gamma)
            )
            index = index + 1
        return pandas.Series(distances)

    return score


def _pair_distance(
    left_path: list[tuple[float, float]],
    right_path: list[tuple[float, float]],
    window: int,
    distance: str,
    gamma: float,
) -> float:
    """
    One lat-lon distance. dtw, soft, or soft_divergence.
    """
    if distance == "dtw":
        result, _ = core.DTW(left_path, right_path, window).dynamic_time_warping()
        return float(result)
    if distance == "soft":
        result, _ = soft.SoftDTW(
            left_path, right_path, window, gamma
        ).soft_dynamic_time_warping()
        return float(result)
    result = soft.SoftDTW(
        left_path, right_path, window, gamma
    ).soft_dtw_divergence()
    return float(result)


def _to_path(value) -> list[tuple[float, float]]:
    """
    Turn a Spark path into a list of (lat, lon).
    Accepts (lat, lon) tuples, dicts, or objects with lat and lon fields.
    """
    if value is None:
        raise ValueError("path is null")
    path = []
    for point in value:
        if point is None:
            raise ValueError("path contains a null point")
        if isinstance(point, dict):
            lat = point["lat"]
            lon = point["lon"]
        elif hasattr(point, "lat") and hasattr(point, "lon"):
            lat = point.lat
            lon = point.lon
        else:
            lat = point[0]
            lon = point[1]
        path.append((float(lat), float(lon)))
    if len(path) == 0:
        raise ValueError("path must contain at least one point")
    return path


def _check_distance(distance: str) -> None:
    if distance != "dtw" and distance != "soft" and distance != "soft_divergence":
        raise ValueError("distance must be dtw, soft, or soft_divergence")


def _pandas_udf():
    """
    Import PySpark only when the UDF is built.
    """
    try:
        import pandas
        from pyspark.sql.functions import pandas_udf
    except ImportError:
        raise ImportError(
            "PySpark and pandas are not installed. Install them before building a UDF."
        )
    return pandas_udf, pandas