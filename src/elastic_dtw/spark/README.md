# Spark

This package runs the same lat-lon DTW on many paths at once. It does not contain a second DTW. `udfs.py` and `pairwise.py` call `DTW`, `SoftDTW`, and `Barycenter`.

Every path is still a list of `(lat, lon)` points. In a Spark table that column is `array<struct<lat: double, lon: double>>`. This package cannot score a generic series.

## When you need it

You need Spark when the work is many separate comparisons, not when one comparison is long.

One DTW builds one grid. Two tracks of 1,000 points are about 1,000 by 1,000 cells, one million cells. A laptop does that. Spark does not split that grid. A track of a million points against another track of a million points is one trillion cells on one machine. This package will not finish that job.

Spark helps when there are many tracks:

- 1,000 tracks against 1 template, each track 1,000 points, is 1,000 separate grids. That is about a billion cells. A laptop can grind through it. A few extra cores help.
- 10,000 tracks against 1 template, same length, is about 10 billion cells. This is where several machines start to earn their keep.
- Every track against every other track grows much faster. 10,000 tracks is about 50 million pairs. At 1,000 by 1,000 cells each, that is tens of trillions of cells. That is a cluster job.
- One barycenter per group, with thousands of groups, is the same idea. Each group is its own small average.

A million GPS points is not automatically a Spark job. A million points inside one track is a bad fit. A million points spread across thousands of tracks, each compared with a template or averaged inside its group, is a good fit.

Spark also takes time to start. A cluster often spends a minute or more waking up before the first cell is filled. For a handful of tracks, plain Python is faster and cheaper.

## What you pay

Running Spark on your own computer costs nothing beyond that computer.

Anything cloud hosted is billed to you or to your company. This library does not pay it and does not include a cloud account. Databricks, Amazon EMR, Google Dataproc, Azure HDInsight, Glue, and Synapse all charge for the time the machines exist.

On a typical hosted cluster there are two bills:

- The platform fee. On Databricks this is DBUs, billed per second while the cluster is up.
- The cloud fee. Virtual machines, disks, object storage, and network egress are billed by AWS, Azure, or Google. On classic Databricks compute those machines are not included in the DBU price.

An idle cluster still costs money. The meter runs when the machines are up, even if no DTW is running. Shut the cluster down when the job is done. Stopped clusters can still be charged for their disks.

Serverless products fold the machines into the platform rate. They still bill for the time the job runs. Read the price page of the product you use before you launch a cluster. Prices change, and this file does not quote a rate.

## The files

`__init__.py` exports the public functions. It does not start a `SparkSession`. You create the session yourself, so you control the cluster and the bill.

`udfs.py` is one pair in, one number out. A row holds two paths and the window. The function calls `DTW` or `SoftDTW` and returns the distance. These are pandas UDFs. Spark sends a batch of rows to Python through Arrow, instead of one row at a time. A plain row UDF is the slow path, and Spark has no built-in that can replace this DTW. PySpark is imported only inside this package, so `import elastic_dtw` still works on a machine where Spark is not installed.

`pairwise.py` is many paths. Spark does the pairing. Do not build the full cross product inside one Python function.

- Many tracks against one template: broadcast the template, then score each track with the UDF. The template is copied once per machine, not once per row.
- Many tracks against many tracks: let Spark join the two tables, then score each pair with the UDF.
- One average per group: `groupBy` plus `applyInPandas`. Each group arrives as a small table. That function calls `Barycenter`.

## What this package will not do

- It will not split one DTW grid across machines.
- It will not turn a short laptop job into a faster job.
- It will not accept anything except lat-lon paths.
- It will not hide the cloud bill.