from __future__ import annotations
from dataclasses import dataclass
import sqlglot
from sqlglot import exp


@dataclass(frozen=True)
class SQLValidationError(Exception):
    code: str
    message: str


def validate_read_query(sql: str, max_rows: int) -> str:
    try:
        statements = sqlglot.parse(sql, read="postgres")
    except sqlglot.errors.ParseError as exc:
        raise SQLValidationError("SQL_PARSE_ERROR", str(exc)) from exc
    if len(statements) != 1:
        raise SQLValidationError("MULTI_STATEMENT", "Exactly one SQL statement is permitted")
    statement = statements[0]
    # AST inspection rejects all commands except SELECT / WITH whose terminal expression is SELECT.
    terminal = statement.this if isinstance(statement, exp.With) else statement
    if not isinstance(terminal, (exp.Select, exp.Union, exp.Subquery)):
        raise SQLValidationError("NOT_READ_ONLY", "Only a read-only SELECT query is permitted")
    forbidden = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Alter, exp.Create, exp.TruncateTable, exp.Copy, exp.Transaction, exp.Command)
    if any(isinstance(node, forbidden) for node in statement.walk()):
        raise SQLValidationError("UNSAFE_SQL", "Query contains a prohibited SQL construct")
    if statement.find(exp.Into):
        raise SQLValidationError("UNSAFE_SQL", "SELECT INTO is not permitted")
    unsafe_function_names = {"PG_SLEEP", "DBLINK", "LO_IMPORT", "LO_EXPORT", "PG_READ_FILE"}
    if any(isinstance(node, exp.Anonymous) and node.name.upper() in unsafe_function_names for node in statement.walk()):
        raise SQLValidationError("UNSAFE_FUNCTION", "Query contains a prohibited function")
    limit = statement.args.get("limit")
    if limit is None:
        statement.set("limit", exp.Limit(expression=exp.Literal.number(max_rows)))
    return statement.sql(dialect="postgres")
