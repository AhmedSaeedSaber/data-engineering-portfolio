#!/usr/bin/env python3
"""Recompute payroll from timesheets and reconcile it against the register.

Runs unchanged on a laptop with local PySpark and on Databricks serverless. Pass
--delta to write the variance table as Delta, which is the part only Databricks can do.

    python jobs/reconcile.py --raw-dir data/raw --out-dir output
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from pyspark.sql import SparkSession, functions as F

GRADES = {"G1": 60.0, "G2": 75.0, "G3": 95.0, "G4": 120.0}
TRANSPORT_ALLOWANCE = 500.0
SOCIAL_INSURANCE_RATE = 0.11
TAX_RATE = 0.10
TAX_FREE_ALLOWANCE = 4000.0
TOLERANCE = 1.0

COMPONENTS = ("basic_pay", "overtime_pay", "night_pay", "allowances", "deductions")


def build_expected(staff, timesheets):
    """Recompute each payroll component from the timesheet and the grade rate."""
    rates = F.create_map(*[F.lit(x) for pair in GRADES.items() for x in pair])
    enriched = timesheets.join(staff, on="staff_id", how="inner").withColumn(
        "hourly_rate", rates[F.col("grade")]
    )
    return (
        enriched.select(
            "staff_id",
            "month",
            "department",
            "grade",
            F.round(F.col("regular_hours") * F.col("hourly_rate"), 2).alias("expected_basic_pay"),
            F.round(F.col("overtime_hours") * F.col("hourly_rate") * 1.5, 2).alias("expected_overtime_pay"),
            F.round(F.col("night_hours") * F.col("hourly_rate") * 0.25, 2).alias("expected_night_pay"),
            F.lit(TRANSPORT_ALLOWANCE).cast("double").alias("expected_allowances"),
        )
        .withColumn(
            "expected_deductions",
            F.round(
                F.col("expected_basic_pay") * SOCIAL_INSURANCE_RATE
                + F.greatest(
                    F.lit(0.0),
                    F.col("expected_basic_pay")
                    + F.col("expected_overtime_pay")
                    + F.col("expected_night_pay")
                    + F.col("expected_allowances")
                    - TAX_FREE_ALLOWANCE,
                )
                * TAX_RATE,
                2,
            ),
        )
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", default="data/raw")
    parser.add_argument("--out-dir", default="output")
    parser.add_argument("--delta", action="store_true", help="write the variance table as Delta")
    args = parser.parse_args()

    raw = Path(args.raw_dir)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    spark = (
        SparkSession.builder.appName("payroll-reconciliation")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.sql.session.timeZone", "Africa/Cairo")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    # Read everything as text and cast on purpose: inferSchema turns "2026-07" into a date,
    # which breaks the join and quietly changes what the report says.
    def read(name: str):
        return spark.read.option("header", True).option("inferSchema", False).csv(str(raw / name))

    staff = read("staff_register.csv.gz").withColumn(
        "monthly_basic_hours", F.col("monthly_basic_hours").cast("int")
    )
    timesheets = read("timesheets.csv.gz")
    for column in ("regular_hours", "overtime_hours", "night_hours", "leave_hours"):
        timesheets = timesheets.withColumn(column, F.col(column).cast("double"))
    register = read("payroll_register.csv.gz")
    for column in ("basic_pay", "overtime_pay", "night_pay", "allowances", "gross_pay", "deductions", "net_pay", "employer_cost"):
        register = register.withColumn(column, F.col(column).cast("double"))

    expected = build_expected(staff, timesheets)
    joined = register.join(expected, on=["staff_id", "month"], how="inner")

    variance = None
    for component in COMPONENTS:
        expected_col = f"expected_{component}"
        delta = F.round(F.col(component) - F.col(expected_col), 2)
        flagged = joined.where(F.abs(delta) > TOLERANCE).select(
            "staff_id",
            "month",
            "department",
            "grade",
            F.lit(component).alias("component"),
            F.col(component).alias("paid"),
            F.col(expected_col).alias("expected"),
            delta.alias("variance"),
        )
        variance = flagged if variance is None else variance.unionByName(flagged)

    variance = variance.cache()
    by_component = (
        variance.groupBy("component")
        .agg(
            F.count("*").alias("rows"),
            F.round(F.sum(F.abs("variance")), 2).alias("absolute_variance"),
            F.round(F.min("variance"), 2).alias("min_variance"),
            F.round(F.max("variance"), 2).alias("max_variance"),
        )
        .orderBy(F.desc("absolute_variance"))
    )
    by_department = (
        variance.groupBy("department")
        .agg(F.count("*").alias("rows"), F.round(F.sum(F.abs("variance")), 2).alias("absolute_variance"))
        .orderBy(F.desc("absolute_variance"))
    )
    totals = variance.agg(
        F.count("*").alias("variance_rows"),
        F.round(F.sum(F.abs("variance")), 2).alias("absolute_variance"),
        F.countDistinct("staff_id").alias("staff_affected"),
    ).first()

    print("reconciliation by component")
    by_component.show(truncate=False)
    print("by department")
    by_department.show(truncate=False)

    summary = {
        "variance_rows": totals["variance_rows"],
        "absolute_variance_egp": totals["absolute_variance"],
        "staff_affected": totals["staff_affected"],
        "payroll_rows_checked": joined.count(),
        "by_component": [row.asDict() for row in by_component.collect()],
        "by_department": [row.asDict() for row in by_department.collect()],
    }
    (out / "reconciliation_summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    if args.delta:
        from delta.tables import DeltaTable

        target = "payroll_variance"
        if spark.catalog.tableExists(target):
            (
                DeltaTable.forName(spark, target)
                .alias("target")
                .merge(
                    variance.alias("source"),
                    "target.staff_id = source.staff_id and target.month = source.month "
                    "and target.component = source.component",
                )
                .whenMatchedUpdateAll()
                .whenNotMatchedInsertAll()
                .execute()
            )
        else:
            variance.write.format("delta").mode("overwrite").saveAsTable(target)
        print(f"delta table written: {target}")

    variance.write.mode("overwrite").parquet(str(out / "variance"))
    variance.orderBy("staff_id", "month", "component").coalesce(1).write.mode("overwrite").option(
        "header", True
    ).csv(str(out / "variance_csv"))
    spark.stop()
    print(json.dumps(summary["by_component"][:3], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
