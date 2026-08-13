from uuid import uuid4
from sqlalchemy import text
from backend.db.database import ReadOnlySession, SessionLocal
from backend.db.models import PinnedChart
from backend.services.query_executor import execute_safe_query


async def test_readonly_database_executes_aggregate_against_postgres() -> None:
    sql, rows = await execute_safe_query("SELECT count(*) AS messages FROM messages")
    assert "LIMIT" in sql
    assert rows == [{"messages": 2}]


async def test_readonly_role_cannot_insert_at_database_level() -> None:
    async with ReadOnlySession() as session:
        result = await session.execute(text("SELECT has_table_privilege(current_user, 'servers', 'INSERT') AS can_insert"))
        assert result.scalar_one() is False


async def test_dashboard_record_persists_in_postgres() -> None:
    identifier = uuid4()
    async with SessionLocal() as session:
        chart = PinnedChart(id=identifier, title="integration", sql="SELECT 1", chart_spec={"type": "bar"}, position=999)
        session.add(chart); await session.commit()
    async with SessionLocal() as session:
        stored = await session.get(PinnedChart, identifier)
        assert stored is not None and stored.sql == "SELECT 1"
        await session.delete(stored); await session.commit()
