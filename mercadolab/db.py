import os
import psycopg
from psycopg.rows import dict_row
from flask import g


def get_db():
    if "db" not in g:
        g.db = psycopg.connect(
            host=os.environ.get("PGHOST", "127.0.0.1"),
            port=int(os.environ.get("PGPORT", "5432")),
            user=os.environ.get("PGUSER", "mercadolab"),
            password=os.environ.get("PGPASSWORD", ""),
            dbname=os.environ.get("PGDATABASE", "mercadolab"),
            row_factory=dict_row,
            autocommit=False,
            connect_timeout=5,
        )
    return g.db


def query(sql, args=(), one=False):
    with get_db().cursor() as cursor:
        cursor.execute(sql, args)
        return cursor.fetchone() if one else cursor.fetchall()


def execute(sql, args=()):
    """Return affected rows, not a generated id. Never auto-commit."""
    with get_db().cursor() as cursor:
        cursor.execute(sql, args)
        return cursor.rowcount


def insert(sql, args=()):
    """SQL must explicitly contain RETURNING id. Never auto-commit."""
    with get_db().cursor() as cursor:
        cursor.execute(sql, args)
        return cursor.fetchone()["id"]


def close_db(error=None):
    connection = g.pop("db", None)
    if connection:
        connection.close()
