from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

import duckdb
from openpyxl import load_workbook


@dataclass(frozen=True)
class CacheBuildResult:
    source_file: Path
    sheet_name: str
    db_path: Path
    row_count: int
    column_count: int
    built_at: str
    views_path: Path


def stream_sheet_to_csv(source_file: Path, sheet_name: str, csv_path: Path) -> tuple[int, int]:
    wb = load_workbook(source_file, read_only=True, data_only=True)
    ws = wb[sheet_name]
    rows = ws.iter_rows(values_only=True)
    headers = next(rows)

    row_count = 0
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)
            row_count += 1

    return row_count, len(headers)


def build_cache(source_file: Path, sheet_name: str, db_path: Path, force: bool) -> CacheBuildResult:
    if db_path.exists():
        if not force:
            raise FileExistsError(f"Cache already exists: {db_path}")
        db_path.unlink()

    db_path.parent.mkdir(parents=True, exist_ok=True)
    built_at = datetime.now(UTC).isoformat()
    views_path = Path(__file__).with_name("sql") / "bookings_views.sql"

    with NamedTemporaryFile(prefix="bookings_cache_", suffix=".csv", delete=False) as tmp:
        csv_path = Path(tmp.name)

    try:
        row_count, column_count = stream_sheet_to_csv(source_file, sheet_name, csv_path)

        conn = duckdb.connect(str(db_path))
        try:
            conn.execute(
                """
                create table bookings as
                select *
                from read_csv_auto(?, header=true, sample_size=-1)
                """,
                [str(csv_path)],
            )
            conn.execute(
                """
                create table cache_metadata (
                    source_file varchar,
                    sheet_name varchar,
                    built_at_utc varchar,
                    row_count bigint,
                    column_count bigint
                )
                """
            )
            conn.execute(
                """
                insert into cache_metadata values (?, ?, ?, ?, ?)
                """,
                [str(source_file), sheet_name, built_at, row_count, column_count],
            )
            conn.execute(views_path.read_text(encoding="utf-8"))
        finally:
            conn.close()
    finally:
        csv_path.unlink(missing_ok=True)

    return CacheBuildResult(
        source_file=source_file,
        sheet_name=sheet_name,
        db_path=db_path,
        row_count=row_count,
        column_count=column_count,
        built_at=built_at,
        views_path=views_path,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a local DuckDB cache from the bookings workbook.")
    parser.add_argument(
        "--source-file",
        default="data/intersight_bookings_2026-04-24.xlsx",
        help="Path to the source workbook.",
    )
    parser.add_argument(
        "--sheet-name",
        default="Bookings",
        help="Worksheet name to cache.",
    )
    parser.add_argument(
        "--db-path",
        default="cache/intersight_bookings_2026-04-24.duckdb",
        help="Target DuckDB database path.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite the existing cache if present.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = build_cache(
        source_file=Path(args.source_file),
        sheet_name=args.sheet_name,
        db_path=Path(args.db_path),
        force=args.force,
    )
    print(f"source_file={result.source_file}")
    print(f"sheet_name={result.sheet_name}")
    print(f"db_path={result.db_path}")
    print(f"row_count={result.row_count}")
    print(f"column_count={result.column_count}")
    print(f"built_at_utc={result.built_at}")
    print(f"views_sql={result.views_path}")


if __name__ == "__main__":
    main()
