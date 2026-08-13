# ADR 002: AST SQL validation plus DB role
sqlglot parses queries before execution, while a Postgres read-only role provides defence in depth. This is chosen over prompting/string filtering because syntax tricks bypass text checks. We accept dialect/parser maintenance and still cap rows and execution time.
