"""DuckDB utilities for autonomous QBR agent system.

Opt-in helper module. Agents may use these or write their own Python.
"""

from pathlib import Path
from typing import Optional

import duckdb
import pandas as pd


def connect_db(path: str | Path, *, read_only: bool = True) -> duckdb.DuckDBPyConnection:
    """Open a connection to the DuckDB file.
    
    Args:
        path: Path to .duckdb file
        read_only: If True, opens in read-only mode (default)
        
    Returns:
        DuckDB connection object
    """
    return duckdb.connect(str(path), read_only=read_only)


def execute_sql(conn: duckdb.DuckDBPyConnection, sql: str) -> pd.DataFrame:
    """Execute SQL and return results as DataFrame.
    
    Args:
        conn: Active DuckDB connection
        sql: SQL query string
        
    Returns:
        Query results as pandas DataFrame
        
    Example:
        >>> conn = connect_db('cache/data.duckdb')
        >>> df = execute_sql(conn, "SELECT * FROM bookings LIMIT 10")
        >>> print(len(df))
        10
    """
    return conn.execute(sql).df()


def execute_query_simple(
    sql: str, 
    db_path: str | Path, 
    *, 
    read_only: bool = True
) -> pd.DataFrame:
    """Execute SQL with automatic connection management.
    
    Opens connection, runs query, closes connection.
    
    Args:
        sql: SQL query string
        db_path: Path to .duckdb file
        read_only: If True, opens in read-only mode (default)
        
    Returns:
        Query results as pandas DataFrame
    """
    conn = connect_db(db_path, read_only=read_only)
    try:
        return execute_sql(conn, sql)
    finally:
        conn.close()


def get_row_count(conn: duckdb.DuckDBPyConnection, table_name: str) -> int:
    """Get total row count for a table.
    
    Args:
        conn: Active DuckDB connection
        table_name: Name of table to count
        
    Returns:
        Number of rows in table
    """
    # Safely quote table name to prevent SQL injection
    quoted_table = f'"{table_name.replace('"', '""')}"'
    result = conn.execute(f"SELECT COUNT(*) FROM {quoted_table}").fetchone()
    return int(result[0]) if result and result[0] is not None else 0
