"""Metadata-only local history storage; uploaded image bytes are never persisted."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


@contextmanager
def _connect(db_path: Path):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path, timeout=5)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize(db_path: Path) -> None:
    with _connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS detection_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                model_mode TEXT NOT NULL,
                result_status TEXT NOT NULL,
                label TEXT,
                confidence REAL,
                probability_ai REAL,
                probability_real REAL,
                model_name TEXT NOT NULL,
                model_version TEXT,
                inference_ms REAL
            )
            """
        )


def _safe_file_name(value: str | None) -> str:
    name = (value or "").replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(char for char in name if char.isprintable()).strip()
    return (name[:255] or "upload")


def add(db_path: Path, file_name: str | None, result: dict) -> dict:
    model_info = result.get("model_info") or {}
    created_at = datetime.now(timezone.utc).isoformat()
    values = (
        _safe_file_name(file_name),
        created_at,
        result["model_mode"],
        result["analysis_status"],
        result.get("label"),
        result.get("confidence"),
        result.get("probability_ai"),
        result.get("probability_real"),
        result["model_name"],
        model_info.get("version"),
        result.get("inference_ms"),
    )
    with _connect(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO detection_history (
                file_name, created_at, model_mode, result_status, label, confidence,
                probability_ai, probability_real, model_name, model_version, inference_ms
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            values,
        )
        row = connection.execute(
            "SELECT * FROM detection_history WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return dict(row)


def list_all(db_path: Path, limit: int | None = None, offset: int = 0, search: str | None = None,
             label: str | None = None) -> list[dict]:
    clauses, values = [], []
    if search:
        escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        clauses.append("file_name LIKE ? ESCAPE '\\'")
        values.append(f"%{escaped}%")
    if label:
        if label == "inconclusive":
            clauses.append("(label = ? OR result_status != 'completed')")
        else:
            clauses.append("label = ?")
        values.append(label)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    pagination = ""
    if limit is not None:
        pagination = " LIMIT ? OFFSET ?"
        values.extend((limit, offset))
    with _connect(db_path) as connection:
        rows = connection.execute(
            f"SELECT * FROM detection_history{where} ORDER BY id DESC{pagination}", values
        ).fetchall()
    return [dict(row) for row in rows]


def count(db_path: Path, search: str | None = None, label: str | None = None) -> int:
    clauses, values = [], []
    if search:
        escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        clauses.append("file_name LIKE ? ESCAPE '\\'")
        values.append(f"%{escaped}%")
    if label:
        if label == "inconclusive":
            clauses.append("(label = ? OR result_status != 'completed')")
        else:
            clauses.append("label = ?")
        values.append(label)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    with _connect(db_path) as connection:
        return int(connection.execute(f"SELECT COUNT(*) FROM detection_history{where}", values).fetchone()[0])


def get(db_path: Path, record_id: int) -> dict | None:
    with _connect(db_path) as connection:
        row = connection.execute("SELECT * FROM detection_history WHERE id = ?", (record_id,)).fetchone()
    return dict(row) if row else None


def statistics(db_path: Path) -> dict:
    with _connect(db_path) as connection:
        row = connection.execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN label = 'real' THEN 1 ELSE 0 END) AS real_count,
                   SUM(CASE WHEN label = 'ai_generated' THEN 1 ELSE 0 END) AS ai_generated_count,
                   SUM(CASE WHEN result_status != 'completed' THEN 1 ELSE 0 END) AS no_verdict_count
            FROM detection_history
            """
        ).fetchone()
    return {key: int(row[key] or 0) for key in row.keys()}


def delete(db_path: Path, record_id: int) -> bool:
    with _connect(db_path) as connection:
        cursor = connection.execute(
            "DELETE FROM detection_history WHERE id = ?", (record_id,)
        )
    return cursor.rowcount > 0


def clear(db_path: Path) -> int:
    with _connect(db_path) as connection:
        cursor = connection.execute("DELETE FROM detection_history")
    return cursor.rowcount
