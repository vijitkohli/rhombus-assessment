"""Apply the regex replacement over a file using PySpark.

Reads the uploaded CSV/Excel into Spark, runs regexp_replace on the target
column(s), and writes the result as Parquet so the API can page through it.
"""

import os
import tempfile
import threading
import time

import pandas as pd

# pyspark is imported inside the functions instead of at the top. Importing it
# loads a lot of Spark JARs, and the Django web process imports this module
# just for ROW_ID_COL - it never runs Spark, only the Celery worker does.

JOB_GROUP = 'regex_replace'

# Extra column added when reading, used to keep the original row order when
# paging the result. It is not shown to the user.
ROW_ID_COL = '_row_id'


class ReplacementCancelled(Exception):
    """Raised when the job is cancelled while Spark is running."""


def get_spark(app_name='rhombus'):
    """Create a local Spark session that uses all cores."""
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder
        .master('local[*]')
        .appName(app_name)
        .config('spark.sql.execution.arrow.pyspark.enabled', 'true')
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel('ERROR')
    return spark


def to_csv_if_excel(path):
    """Excel files are converted to a temporary CSV so Spark only reads CSV."""
    if path.lower().endswith(('.xlsx', '.xls')):
        df = pd.read_excel(path)
        fd, csv_path = tempfile.mkstemp(suffix='.csv')
        os.close(fd)
        df.to_csv(csv_path, index=False)
        return csv_path, True
    return path, False


def apply_partition_guard(df, spark):
    """Repartition small files so they still run in parallel.

    Big files are already split into many partitions by Spark. Small files end
    up in one partition, so we split them to about 2x the number of cores.
    """
    target = spark.sparkContext.defaultParallelism * 2
    if df.rdd.getNumPartitions() < target:
        df = df.repartition(target)
    return df


def write_with_progress(spark, df, result_path, progress_cb, cancel_check):
    """Write the result while reporting progress and allowing cancellation.

    Spark only does the work when we call write(), so we run write() in a
    thread and watch how many tasks have finished to report real progress.
    """
    sc = spark.sparkContext
    sc.setJobGroup(JOB_GROUP, 'regex replacement', interruptOnCancel=True)

    error = {}

    def do_write():
        try:
            df.write.mode('overwrite').parquet(result_path)
        except Exception as exc:
            error['exc'] = exc

    worker = threading.Thread(target=do_write)
    worker.start()

    # Progress should only ever go up, so remember the highest value so far.
    last_pct = 10

    while worker.is_alive():
        if cancel_check and cancel_check():
            sc.cancelJobGroup(JOB_GROUP)
            worker.join()
            raise ReplacementCancelled

        total = done = 0
        for sid in sc.statusTracker().getActiveStageIds():
            info = sc.statusTracker().getStageInfo(sid)
            if info:
                total += info.numTasks
                done += info.numCompletedTasks
        if total:
            pct = 10 + int(80 * done / total)
            if pct > last_pct:
                last_pct = pct
                if progress_cb:
                    progress_cb(pct)
        time.sleep(0.5)

    worker.join()
    if 'exc' in error:
        # A cancelled Spark job also raises, so check for cancel first.
        if cancel_check and cancel_check():
            raise ReplacementCancelled
        raise error['exc']


def run_replacement(input_path, target_columns, pattern, replacement,
                    output_dir, progress_cb=None, cancel_check=None):
    """Run the replacement and return the result path and row count."""
    from pyspark.sql.functions import (
        col, monotonically_increasing_id, regexp_replace,
    )

    csv_path, is_temp = to_csv_if_excel(input_path)
    spark = get_spark()
    try:
        # Read everything as text - regexp_replace works on strings.
        df = spark.read.csv(csv_path, header=True, inferSchema=False)
        df = df.withColumn(ROW_ID_COL, monotonically_increasing_id())

        missing = [c for c in target_columns if c not in df.columns]
        if missing:
            raise ValueError(
                f'Target column(s) not in file: {missing}. '
                f'Available: {df.columns}'
            )

        df = apply_partition_guard(df, spark)
        if progress_cb:
            progress_cb(5)

        for c in target_columns:
            df = df.withColumn(c, regexp_replace(col(c), pattern, replacement))

        result_path = os.path.join(output_dir, 'result.parquet')
        write_with_progress(spark, df, result_path, progress_cb, cancel_check)

        row_count = spark.read.parquet(result_path).count()
        if progress_cb:
            progress_cb(100)
        return {'result_path': result_path, 'row_count': row_count}
    finally:
        spark.stop()
        if is_temp:
            os.remove(csv_path)
