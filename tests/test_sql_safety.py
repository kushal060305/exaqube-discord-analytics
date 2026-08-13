import pytest
from backend.services.sql_safety import SQLValidationError, validate_read_query


def test_select_is_limited() -> None:
    assert "LIMIT 25" in validate_read_query("SELECT * FROM messages", 25)


@pytest.mark.parametrize("sql", [
    "SELECT count(*) AS total FROM messages",
    "SELECT channel_id, count(*) FROM messages GROUP BY channel_id ORDER BY count(*) DESC",
    "SELECT * FROM messages WHERE created_at >= TIMESTAMPTZ '2025-01-01T00:00:00Z' ORDER BY created_at LIMIT 3",
])
def test_common_analytics_selects_are_accepted(sql: str) -> None:
    assert validate_read_query(sql, 25).startswith("SELECT")


@pytest.mark.parametrize("sql", [
    "INSERT INTO messages (source_id) VALUES ('x')",
    "UPDATE messages SET content='x'",
    "DELETE FROM messages",
    "DROP TABLE messages",
    "SELECT 1; SELECT 2",
    "SELECT * INTO x FROM messages",
    "TRUNCATE TABLE messages",
    "COPY messages TO '/tmp/x'",
    "BEGIN",
    "SELECT pg_sleep(1)",
])
def test_non_read_sql_is_rejected(sql: str) -> None:
    with pytest.raises(SQLValidationError):
        validate_read_query(sql, 25)
