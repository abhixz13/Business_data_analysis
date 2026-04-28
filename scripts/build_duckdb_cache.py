#!/usr/bin/env python3
"""
Build DuckDB cache from Excel workbook.

Usage:
    python3 scripts/build_duckdb_cache.py data/intersight_bookings_YYYY-MM-DD.xlsx
"""

import sys
import duckdb
import pandas as pd
from pathlib import Path
from datetime import datetime

def build_cache(excel_path: str):
    """Read Excel file and create DuckDB cache."""
    
    excel_file = Path(excel_path)
    
    if not excel_file.exists():
        print(f"❌ Error: File not found: {excel_path}")
        sys.exit(1)
    
    print(f"Reading Excel file: {excel_file.name}")
    print(f"File size: {excel_file.stat().st_size / 1024 / 1024:.1f} MB")
    
    # Read Excel
    print("Loading data...")
    df = pd.read_excel(excel_path)
    
    print(f"✅ Loaded {len(df):,} rows, {len(df.columns)} columns")
    
    # Create DuckDB cache filename
    cache_dir = Path("cache")
    cache_dir.mkdir(exist_ok=True)
    
    # Extract date from filename or use current date
    date_str = excel_file.stem.split('_')[-1]  # Assumes filename ends with YYYY-MM-DD
    cache_file = cache_dir / f"{excel_file.stem}.duckdb"
    
    print(f"\nCreating DuckDB cache: {cache_file}")
    
    # Remove old cache if exists
    if cache_file.exists():
        cache_file.unlink()
        print(f"  Removed old cache")
    
    # Create new cache
    conn = duckdb.connect(str(cache_file))
    
    # Convert TIME columns to string to avoid casting issues
    print("  Converting incompatible column types...")
    for col in df.columns:
        if pd.api.types.is_timedelta64_dtype(df[col]) or str(df[col].dtype) == 'object':
            if df[col].notna().any():
                # Check if it's a time column
                sample = df[col].dropna().iloc[0] if len(df[col].dropna()) > 0 else None
                if sample is not None and hasattr(sample, 'hour'):
                    df[col] = df[col].astype(str)
                    print(f"    Converted {col} to string")
    
    # Create table from DataFrame
    conn.execute("CREATE TABLE bookings AS SELECT * FROM df")
    
    # Verify
    row_count = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
    print(f"✅ Created table 'bookings' with {row_count:,} rows")
    
    # Show sample data
    print("\nSample data (first 3 rows):")
    sample = conn.execute("SELECT * FROM bookings LIMIT 3").df()
    print(sample.to_string())
    
    # Show column info
    print(f"\nColumns ({len(df.columns)}):")
    for i, col in enumerate(df.columns[:10], 1):
        print(f"  {i}. {col}")
    if len(df.columns) > 10:
        print(f"  ... and {len(df.columns) - 10} more")
    
    conn.close()
    
    print(f"\n{'='*70}")
    print(f"✅ SUCCESS: DuckDB cache created")
    print(f"{'='*70}")
    print(f"Cache file: {cache_file}")
    print(f"Rows: {row_count:,}")
    print(f"\nNext steps:")
    print(f"1. Update knowledge file to reference this cache:")
    print(f"   .agents/datasets/{excel_file.stem}_knowledge.md")
    print(f"2. Test with a query:")
    print(f'   python3 scripts/qbr_runner.py "Show me bookings by geography for Q3 FY26"')
    print(f"{'='*70}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/build_duckdb_cache.py <excel_file>")
        print("Example: python3 scripts/build_duckdb_cache.py data/intersight_bookings_2026-04-27.xlsx")
        sys.exit(1)
    
    build_cache(sys.argv[1])
