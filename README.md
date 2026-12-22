# elastic-dtw

This is a Dynamic Time Warping library, written specifically for comparing latitude-longitude paths.

Each path is a list of `(lat, lon)` points. Comparing two paths with ordinary DTW returns the accumulated Haversine distance in kilometers, the cost matrix, and the alignment path. `r * (len(template) / len(individual))` is the diagonal of the resulting matrix. `W` is how far a cell may sit from it in either direction.

Please note that `core.py`, `soft.py`, and `barycenter.py` only take lists of `(lat, lon)` as input, and only score them with the haversine. They do NOT take a generic 1-D series. The Spark package is only a way to run those same functions on many paths. It is not a second DTW.

```markdown
## Install

```bash
pip install elastic-dtw
```

The Spark functions need PySpark as well. Importing the rest of the package does not.

```bash
pip install elastic-dtw pyspark pandas
```

## Which one to use

Use ordinary DTW when you have two GPS tracks and you want one score plus the single best lineup. That is `core.py`. It picks the cheapest step at every cell and throws the other steps away. This is the one to start with.

Use Soft-DTW when you want every reasonable lineup to count a little, instead of only the cheapest one. That is `soft.py`. The cheap lineup still counts the most. Use it when you need a smooth score, for example as a loss in training. It does not return one path to draw. Two identical tracks can score a small negative number. Call `soft_dtw_divergence()` if you want a perfect match to score 0. A small `gamma`, such as 0.1, stays close to ordinary DTW. A large `gamma`, such as 10, blends the lineups more.

Use the barycenter when you already have several tracks of the same kind of trip and you want one track that shows the shared route. That is `barycenter.py`. A plain average (without using DTW) pairs point 1 with point 1. If one animal is a day late, that pairs the wrong places and smears the route. The barycenter lines the tracks up in time first, then averages the points that landed on each other. It starts from one real input path, the one whose length is the median. It does not average the lengths.

Use Spark only when you have many separate comparisons. It runs lots of whole DTWs at the same time. It does not make one DTW faster, and it does not cut one cost grid into pieces.

## Usage

```python
from elastic_dtw import DTW

individual = [(64.1, -21.9), (64.2, -21.5), (64.4, -21.0)]
template = [(64.0, -22.0), (64.2, -21.4), (64.5, -20.8)]

dtw = DTW(individual, template, W=2)
distance_km, matrix = dtw.dynamic_time_warping()
index_path = dtw.backtrack()
matched_points = dtw.convert_path_indices_to_original_coordinates()
```

`distance_km` is the score. `index_path` is pairs of indexes into the two paths. `matched_points` is those same pairs as coordinates.

```python
from elastic_dtw.soft import SoftDTW

soft = SoftDTW(individual, template, W=2, gamma=1.0)
distance, matrix = soft.soft_dynamic_time_warping()
corrected = soft.soft_dtw_divergence()
```

```python
from elastic_dtw.barycenter import Barycenter

average = Barycenter([individual, template], W=2, max_iter=10)
path = average.compute()
```

`path` is one list of `(lat, lon)` points.

## Spark

Read `src/elastic_dtw/spark/README.md` before you start a cluster.

Two tracks of 1,000 points are one grid of about a million cells. A laptop does that. One track of a million points against another track of a million points is one trillion cells, still on one machine. Spark will not finish that, because this package never splits a single grid.

Spark starts to help when the million points are spread across many tracks:

- 1,000 tracks against 1 template, each track 1,000 points, is 1,000 separate grids. A laptop can grind through it.
- 10,000 tracks against 1 template is about 10 billion cells. Several machines start to earn their keep.
- Every track against every other track grows much faster. 10,000 tracks is about 50 million pairs. That is a cluster job.
- One average path per animal, with thousands of animals, is the same idea. Each animal is its own small barycenter.

A cluster also takes time to wake up, often a minute or more, before the first cell is filled. For a handful of tracks, plain Python is faster.

Running Spark on your own computer costs nothing beyond that computer. Anything cloud hosted is billed to you or to your company. This library does not pay that bill and does not include a cloud account. Databricks, EMR, Dataproc, Glue, and the other hosted Spark products charge for the time the machines exist. On a typical hosted cluster there are two bills: the platform fee, and the cloud fee for the virtual machines, disks, storage, and network traffic. An idle cluster still costs money. Shut it down when the job is done.

Importing the Spark package does not start a session, and it does not need PySpark until you call a function. You create the session yourself, so you control the cluster and the bill.

```python
from elastic_dtw.spark import score_against_template, score_pairs, barycenter_by_group
from elastic_dtw.spark.udfs import latlon_distance_udf

template = [(64.0, -22.0), (64.2, -21.4), (64.5, -20.8)]

# Every track against one template. The template is sent once per machine.
scored = score_against_template(tracks, "path", template, window=30)

# Every track against every other track. Output rows = left count times right count.
pairs = score_pairs(tracks, tracks, "path", "path", window=30)

# One average path per animal.
averages = barycenter_by_group(tracks, "animal_id", "path", window=30)

# Two path columns already sitting on the same row.
score = latlon_distance_udf(window=30)
out = pairs.withColumn("distance_km", score(col("left_path"), col("right_path")))
```

`score_pairs` multiplies the two tables. On a cloud cluster you pay for that product. Do not call it unless that product is the job you mean to run.

## Testing

From the project root:

```bash
pip install -e .
python -m pytest tests/test_core.py tests/test_soft.py tests/test_barycenter.py
```

## Repository

```text
elastic-dtw/
├── README.md
├── pyproject.toml
├── docs/
│   └── how-dtw-works.md
│   └── how-soft-dtw-works.md
│   └── how-barycenter-works.md
├── src/elastic_dtw/
│   ├── __init__.py
│   ├── core.py
│   ├── soft.py
│   ├── barycenter.py
│   └── spark/
│       ├── __init__.py
│       ├── udfs.py
│       ├── pairwise.py
|       └── README.md # Explains when a user should use Spark. 
└── tests/   
        └── test_core.py
        └── test_soft.py
        └── test_barycenter.py
```

| Path | Role |
| --- | --- |
| `src/elastic_dtw/__init__.py` | Re-exports `DTW` for `from elastic_dtw import DTW`. |
| `src/elastic_dtw/core.py` | Compares two lat/lon paths and returns the distance, the matrix, and the one best path. |
| `src/elastic_dtw/soft.py` | Soft-DTW. A smooth score. No single path. |
| `src/elastic_dtw/barycenter.py` | One average path for several lat/lon tracks. |
| `src/elastic_dtw/spark/__init__.py` | Exports the Spark functions. Does not start a cluster. PySpark is imported only when a function is called. |
| `src/elastic_dtw/spark/udfs.py` | Pandas UDF. Two path columns on one row, one distance out. |
| `src/elastic_dtw/spark/pairwise.py` | Many tracks against one template, every track against every track, and one barycenter per group. |
| `src/elastic_dtw/spark/README.md` | When Spark helps, and what a hosted cluster costs. |
| `tests/test_core.py` | Checks a known pair of paths against a known distance and path. |
| `tests/test_soft.py` | Checks the soft minimum, the window, and the divergence. |
| `tests/test_barycenter.py` | Checks the average path, the median length, and the longitude wrap. |
| `docs/how-dtw-works.md` | Walkthrough of the cost matrix and the path. |
| `docs/how-soft-dtw-works.md` | Walkthrough of the soft minimum. |
| `docs/how-barycenter-works.md` | Walkthrough of align-then-average. |
| `pyproject.toml` | Package name, dependencies, and install settings. |

## Author

Yvonne Hong

## License

MIT