from __future__ import annotations
from typing import Any
from sqlalchemy import text
from backend.core.config import settings
from backend.db.database import ReadOnlySession
from backend.services.sql_safety import validate_read_query


async def execute_safe_query(sql: str) -> tuple[str, list[dict[str, Any]]]:
    safe_sql = validate_read_query(sql, settings.max_query_rows)
    async with ReadOnlySession() as session:
        await session.execute(text(f"SET LOCAL statement_timeout = '{settings.query_timeout_ms}ms'"))
        result = await session.execute(text(safe_sql))
        rows = [dict(row) for row in result.mappings().fetchmany(settings.max_query_rows)]
    return safe_sql, rows
