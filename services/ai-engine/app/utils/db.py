"""Shared PostgreSQL connection helpers for AI engine services."""

from __future__ import annotations

import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import psycopg2


def _normalise_database_url(database_url: str) -> str:
    url = database_url.strip()
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    if url.startswith("jdbc:postgresql://"):
        return "postgresql://" + url[len("jdbc:postgresql://") :]
    return url


def _default_sslmode(database_url: str) -> str | None:
    return os.getenv("POSTGRES_SSLMODE", "").strip() or os.getenv("DB_SSLMODE", "").strip() or None


def _with_sslmode(database_url: str, sslmode: str | None) -> str:
    if not sslmode:
        return database_url
    split = urlsplit(database_url)
    query_pairs = dict(parse_qsl(split.query, keep_blank_values=True))
    query_pairs.setdefault("sslmode", sslmode)
    return urlunsplit((split.scheme, split.netloc, split.path, urlencode(query_pairs), split.fragment))


def get_db_conn(default_host: str = "db"):
    """Return psycopg2 connection, using DATABASE_URL/DB_URL first."""
    timeout = int(os.getenv("POSTGRES_CONNECT_TIMEOUT", "10"))
    database_url = os.getenv("DATABASE_URL", "").strip() or os.getenv("DB_URL", "").strip()
    if database_url:
        parsed_url = _normalise_database_url(database_url)
        sslmode = _default_sslmode(parsed_url)
        final_url = _with_sslmode(parsed_url, sslmode)
        return psycopg2.connect(final_url, connect_timeout=timeout)

    connect_kwargs: dict = {
        "host": os.getenv("POSTGRES_HOST", default_host),
        "port": int(os.getenv("POSTGRES_PORT", "5432")),
        "dbname": os.getenv("POSTGRES_DB", "healthcoach"),
        "user": os.getenv("POSTGRES_USER", "healthcoach"),
        "password": os.getenv("POSTGRES_PASSWORD", ""),
        "connect_timeout": timeout,
    }

    sslmode = _default_sslmode(connect_kwargs["host"])
    if sslmode:
        connect_kwargs["sslmode"] = sslmode

    sslrootcert = os.getenv("POSTGRES_SSLROOTCERT", "").strip()
    if sslrootcert:
        connect_kwargs["sslrootcert"] = sslrootcert

    return psycopg2.connect(**connect_kwargs)
