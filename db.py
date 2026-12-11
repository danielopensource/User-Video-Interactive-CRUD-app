from contextlib import contextmanager
import os
import sqlite3
import pymysql

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLITE_DB_PATH = os.path.join(BASE_DIR, "kuairand.db")

COLUMNS = (
    "interaction_id",
    "user_id",
    "video_id",
    "play_time_ms",
    "is_click",
    "is_like",
)


def _mysql_config(overrides=None):
    """Build MySQL connection configuration from overrides, env vars, or Lab 9 defaults."""
    cfg = {
        "host": os.environ.get("MYSQL_HOST", "localhost"),
        "port": int(os.environ.get("MYSQL_PORT", 3306)),
        "user": os.environ.get("MYSQL_USER", "labuser"),
        "password": os.environ.get("MYSQL_PASSWORD", "labpass123"),
        "database": os.environ.get("MYSQL_DATABASE", "kuairand_db"),
        "connect_timeout": 5,
    }
    if overrides:
        for key, value in overrides.items():
            if value is not None:
                cfg[key] = int(value) if key == "port" else value
    return cfg


def get_connection(db_type, mysql_cfg=None):
    """Return a DB-API 2.0 connection for SQLite or MySQL."""
    if db_type == "SQLite":
        return sqlite3.connect(SQLITE_DB_PATH)
    if db_type == "MySQL":
        return pymysql.connect(**_mysql_config(mysql_cfg))
    raise ValueError(f"Unsupported database type: {db_type}")


def _placeholder(db_type):
    return "?" if db_type == "SQLite" else "%s"


@contextmanager
def db_cursor(db_type, mysql_cfg=None, write=False):
    """Manage connection, cursor, commit/rollback, and resource cleanup."""
    conn = get_connection(db_type, mysql_cfg)
    cursor = conn.cursor()
    try:
        yield cursor
        if write:
            conn.commit()
    except Exception:
        if write:
            conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def init_table(db_type, mysql_cfg=None):
    """Ensure the video_interactions table exists in the selected database."""
    if db_type == "SQLite":
        ddl = """
            CREATE TABLE IF NOT EXISTS video_interactions (
                interaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                video_id INTEGER NOT NULL,
                play_time_ms INTEGER NOT NULL,
                is_click INTEGER NOT NULL,
                is_like INTEGER NOT NULL
            )
        """
    elif db_type == "MySQL":
        ddl = """
            CREATE TABLE IF NOT EXISTS video_interactions (
                interaction_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                video_id INT NOT NULL,
                play_time_ms INT NOT NULL,
                is_click TINYINT NOT NULL,
                is_like TINYINT NOT NULL
            )
        """
    else:
        raise ValueError(f"Unsupported database type: {db_type}")

    with db_cursor(db_type, mysql_cfg, write=True) as cursor:
        cursor.execute(ddl)


def test_connection(db_type, mysql_cfg=None):
    """Verify database connectivity and ensure schema is initialized."""
    try:
        init_table(db_type, mysql_cfg)
        return True, "Connected"
    except Exception as exc:
        return False, str(exc)


def validate_interaction(user_id, video_id, play_time_ms, is_click, is_like):
    """Validate interaction fields before executing write queries."""
    if int(user_id) <= 0:
        raise ValueError("User ID must be a positive integer.")
    if int(video_id) <= 0:
        raise ValueError("Video ID must be a positive integer.")
    if int(play_time_ms) < 0:
        raise ValueError("Play Time (ms) cannot be negative.")
    if int(is_click) not in (0, 1):
        raise ValueError("Is Click must be 0 or 1.")
    if int(is_like) not in (0, 1):
        raise ValueError("Is Like must be 0 or 1.")


def insert_interaction(db_type, user_id, video_id, play_time_ms, is_click, is_like, mysql_cfg=None):
    """Insert a new video interaction record and return its generated ID."""
    validate_interaction(user_id, video_id, play_time_ms, is_click, is_like)
    p = _placeholder(db_type)
    query = f"""
        INSERT INTO video_interactions (user_id, video_id, play_time_ms, is_click, is_like)
        VALUES ({p}, {p}, {p}, {p}, {p})
    """
    params = (int(user_id), int(video_id), int(play_time_ms), int(is_click), int(is_like))
    with db_cursor(db_type, mysql_cfg, write=True) as cursor:
        cursor.execute(query, params)
        return cursor.lastrowid


def fetch_interactions(
    db_type,
    search_id=None,
    is_click=None,
    is_like=None,
    mysql_cfg=None,
):
    """Retrieve interaction records matching optional search and filter criteria."""
    p = _placeholder(db_type)
    conditions = []
    params = []

    if search_id is not None:
        conditions.append(f"(interaction_id = {p} OR user_id = {p} OR video_id = {p})")
        params.extend([int(search_id), int(search_id), int(search_id)])
    if is_click is not None:
        conditions.append(f"is_click = {p}")
        params.append(int(is_click))
    if is_like is not None:
        conditions.append(f"is_like = {p}")
        params.append(int(is_like))

    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    query = f"SELECT {', '.join(COLUMNS)} FROM video_interactions{where_clause} ORDER BY interaction_id"

    with db_cursor(db_type, mysql_cfg) as cursor:
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
    return [dict(zip(COLUMNS, row)) for row in rows]


def get_interaction_by_id(db_type, interaction_id, mysql_cfg=None):
    """Fetch a single interaction record by its primary key."""
    p = _placeholder(db_type)
    query = f"SELECT {', '.join(COLUMNS)} FROM video_interactions WHERE interaction_id = {p}"
    with db_cursor(db_type, mysql_cfg) as cursor:
        cursor.execute(query, (int(interaction_id),))
        row = cursor.fetchone()
    return dict(zip(COLUMNS, row)) if row else None


def list_interaction_ids(db_type, mysql_cfg=None):
    """Return all interaction IDs ordered ascending."""
    query = "SELECT interaction_id FROM video_interactions ORDER BY interaction_id"
    with db_cursor(db_type, mysql_cfg) as cursor:
        cursor.execute(query)
        return [row[0] for row in cursor.fetchall()]


def update_interaction(
    db_type,
    interaction_id,
    user_id,
    video_id,
    play_time_ms,
    is_click,
    is_like,
    mysql_cfg=None,
):
    """Update an existing interaction record by ID. Returns True if a row was updated."""
    validate_interaction(user_id, video_id, play_time_ms, is_click, is_like)
    p = _placeholder(db_type)
    query = f"""
        UPDATE video_interactions
        SET user_id = {p}, video_id = {p}, play_time_ms = {p}, is_click = {p}, is_like = {p}
        WHERE interaction_id = {p}
    """
    params = (
        int(user_id),
        int(video_id),
        int(play_time_ms),
        int(is_click),
        int(is_like),
        int(interaction_id),
    )
    with db_cursor(db_type, mysql_cfg, write=True) as cursor:
        cursor.execute(query, params)
        return cursor.rowcount > 0


def delete_interaction(db_type, interaction_id, mysql_cfg=None):
    """Delete an interaction record by ID. Returns True if a row was deleted."""
    p = _placeholder(db_type)
    query = f"DELETE FROM video_interactions WHERE interaction_id = {p}"
    with db_cursor(db_type, mysql_cfg, write=True) as cursor:
        cursor.execute(query, (int(interaction_id),))
        return cursor.rowcount > 0
