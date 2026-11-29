"""
database.py — Tiny helper for talking to MySQL.

Usage pattern (in later stages):

    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        product = cursor.fetchone()
    finally:
        close_db_connection(conn)

Always pass values as the second argument to execute() (parameterized SQL).
Never build SQL by joining strings — that opens the door to SQL injection.
"""

import mysql.connector

from .config import Config


def get_db_connection():
    """Open and return a brand-new connection to the MySQL database."""
    return mysql.connector.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
    )


def close_db_connection(conn):
    """Close the connection safely — does nothing if it is missing or already closed."""
    if conn is not None and conn.is_connected():
        conn.close()


# ---------- Read-only shortcuts used by every module ----------

def fetch_all(sql, params=()):
    """Run a SELECT and return all rows as a list of dicts."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        close_db_connection(conn)


def fetch_one(sql, params=()):
    """Run a SELECT and return the first row as a dict (or None)."""
    rows = fetch_all(sql, params)
    return rows[0] if rows else None
