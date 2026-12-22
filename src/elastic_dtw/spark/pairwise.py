# pairwise spark file.
# Many lat-lon paths. Spark does the pairing. The DTW itself is still core.py.
import elastic_dtw.core as core
import elastic_dtw.soft as soft
import elastic_dtw.barycenter as barycenter


def score_against_template(
    df,
    path_column: str,
    template: list[tuple[float, float]],
    window: int,
    distance: str = "dtw",
    gamma: float = 1.0,
):
    """
    Score every path in one DataFrame against one template path.

    df is a Spark DataFrame. path_column holds a lat-lon path:
    array<struct<lat: double, lon: double>>.
    template is one Python list of (lat, lon) points. It is broadcast, so
    each machine receives it once.
    window is the Sakoe-Chiba band, passed through to DTW.
    distance is "dtw", "soft", or "soft_divergence".
    gamma is used only for the two soft choices.

    Returns a new DataFrame with every original column plus distance_km.
    Soft-DTW can be slightly negative. That is expected.

    This does not split one grid across machines. Each row is one whole DTW.
    The number of output rows is the number of input rows.

    Example:
        template = [(40.0, -74.0), (41.0, -73.0)]
        scored = score_against_template(tracks, "path", template, window=30)
    """
    _check_distance(distance)
    template_path = _to_path(template)
    if path_column not in df.columns:
        raise ValueError("path column was not found: " + path_column)
    if "distance_km" in df.columns:
        raise ValueError("distance_km column already exists")

    spark_types = _pyspark_types()
    handle = df.sparkSession.sparkContext.broadcast(template_path)
    schema = _add_distance_column(df.schema, spark_types)

    def batches(iterator):
        shared_template = handle.value
        for batch in iterator:
            out = batch.copy()
            distances = []
            values = out[path_column].tolist()
            for value in values:
                path = _to_path(value)
                distances.append(
                    _pair_distance(path, shared_template, window, distance, gamma)
                )
            out["distance_km"] = distances
            yield out

    return df.mapInPandas(batches, schema=schema)


def score_pairs(
    left,
    right,
    left_path_column: str,
    right_path_column: str,
    window: int,
    distance: str = "dtw",
    gamma: float = 1.0,
):
    """
    Score every path on the left against every path on the right.

    Spark builds the pairs with a cross join, then each pair is one DTW.
    The number of output rows is the number of left rows times the number of
    right rows. A cloud cluster is billed for that work. Do not use this for
    two large tables unless that product is the job you mean to pay for.

    Columns are prefixed with left_ and right_ so the two sides cannot clash.
    distance_km is added on the end.
    distance is "dtw", "soft", or "soft_divergence".

    A pair of a path with itself is included when the same path is on both
    sides. This function does not remove those rows.

    Example:
        pairs = score_pairs(animals, template_table, "path", "path", window=30)
    """
    _check_distance(distance)
    if left_path_column not in left.columns:
        raise ValueError("left path column was not found: " + left_path_column)
    if right_path_column not in right.columns:
        raise ValueError("right path column was not found: " + right_path_column)

    spark_types = _pyspark_types()
    left_side = _prefix_columns(left, "left_")
    right_side = _prefix_columns(right, "right_")
    paired = left_side.crossJoin(right_side)
    left_column = "left_" + left_path_column
    right_column = "right_" + right_path_column
    schema = _add_distance_column(paired.schema, spark_types)

    def batches(iterator):
        for batch in iterator:
            out = batch.copy()
            distances = []
            left_values = out[left_column].tolist()
            right_values = out[right_column].tolist()
            index = 0
            while index < len(left_values):
                left_path = _to_path(left_values[index])
                right_path = _to_path(right_values[index])
                distances.append(
                    _pair_distance(left_path, right_path, window, distance, gamma)
                )
                index = index + 1
            out["distance_km"] = distances
            yield out

    return paired.mapInPandas(batches, schema=schema)


def barycenter_by_group(
    df,
    group_column: str,
    path_column: str,
    window: int,
    max_iter: int = 10,
):
    """
    One DBA average for each group.

    df is a Spark DataFrame of lat-lon paths. Rows that share group_column
    are one set of tracks, for example one animal or one route.
    Spark calls Barycenter on each group. The result has one row per group:

        group_column, n_paths, barycenter

    barycenter is array<struct<lat: double, lon: double>>.
    Its length is the median length of that group, same as Barycenter.
    window and max_iter are passed through.

    Example:
        averages = barycenter_by_group(tracks, "animal_id", "path", window=30)
    """
    if group_column not in df.columns:
        raise ValueError("group column was not found: " + group_column)
    if path_column not in df.columns:
        raise ValueError("path column was not found: " + path_column)
    if max_iter < 1:
        raise ValueError("max_iter must be at least 1")

    spark_types = _pyspark_types()
    group_field = _field(df.schema, group_column)
    schema = _barycenter_schema(group_field, spark_types)

    def average_group(batch):
        import pandas

        series = []
        values = batch[path_column].tolist()
        for value in values:
            series.append(_to_path(value))
        average = barycenter.Barycenter(series, window, max_iter).compute()
        out = pandas.DataFrame()
        out[group_column] = [batch[group_column].iloc[0]]
        out["n_paths"] = [len(series)]
        out["barycenter"] = [_from_path(average)]
        return out

    return df.groupBy(group_column).applyInPandas(average_group, schema=schema)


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


def _from_path(path: list[tuple[float, float]]) -> list[dict]:
    """
    Turn a list of (lat, lon) into Spark struct rows.
    """
    rows = []
    for lat, lon in path:
        rows.append({"lat": float(lat), "lon": float(lon)})
    return rows


def _check_distance(distance: str) -> None:
    if distance != "dtw" and distance != "soft" and distance != "soft_divergence":
        raise ValueError("distance must be dtw, soft, or soft_divergence")


def _prefix_columns(df, prefix: str):
    renamed = df
    for column in df.columns:
        renamed = renamed.withColumnRenamed(column, prefix + column)
    return renamed


def _field(schema, name: str):
    for field in schema.fields:
        if field.name == name:
            return field
    raise ValueError("column was not found: " + name)


def _add_distance_column(schema, spark_types):
    fields = []
    for field in schema.fields:
        fields.append(field)
    fields.append(spark_types.StructField("distance_km", spark_types.DoubleType(), True))
    return spark_types.StructType(fields)


def _barycenter_schema(group_field, spark_types):
    point = spark_types.StructType(
        [
            spark_types.StructField("lat", spark_types.DoubleType(), False),
            spark_types.StructField("lon", spark_types.DoubleType(), False),
        ]
    )
    return spark_types.StructType(
        [
            group_field,
            spark_types.StructField("n_paths", spark_types.IntegerType(), False),
            spark_types.StructField("barycenter", spark_types.ArrayType(point), False),
        ]
    )


def _pyspark_types():
    """
    Import PySpark only when a function is called.
    Importing elastic_dtw does not require Spark to be installed.
    """
    try:
        from pyspark.sql import types as spark_types
    except ImportError:
        raise ImportError(
            "PySpark is not installed. Install it before calling the spark package."
        )
    return spark_types