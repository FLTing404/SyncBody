"""
数据库连接管理
"""
import sqlite3
from pathlib import Path
from contextlib import contextmanager
from typing import Optional
from app.core.config import settings


def get_db_path() -> str:
    """确保 SQLite 数据目录存在并返回数据库路径"""
    Path(settings.SQLITE_PATH).parent.mkdir(parents=True, exist_ok=True)
    return settings.SQLITE_PATH


@contextmanager
def get_sqlite():
    """SQLite 上下文管理器"""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def fetch_all(query: str, params: tuple = ()) -> list[dict]:
    """执行查询并返回所有行"""
    with get_sqlite() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def fetch_one(query: str, params: tuple = ()) -> Optional[dict]:
    """执行查询并返回第一行"""
    with get_sqlite() as conn:
        row = conn.execute(query, params).fetchone()
        return dict(row) if row else None


def execute(query: str, params: tuple = ()) -> int:
    """执行写入操作，返回影响行数"""
    with get_sqlite() as conn:
        cursor = conn.execute(query, params)
        return cursor.rowcount
