"""
SQL safety validator for the public SQL Query Explorer.
Enforces read-only SELECT/WITH/EXPLAIN queries and blocks DDL/DML/admin statements.
"""
import re

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|COPY|EXECUTE|CALL|DO|VACUUM|ANALYZE|LOCK|SET\s+ROLE|RESET\s+ROLE)\b",
    re.IGNORECASE,
)


def validate_readonly_sql(sql: str, max_rows: int = 500) -> tuple[bool, str, str]:
    """
    Validate that a user-submitted SQL query is strictly read-only.
    Returns (is_valid, sanitized_sql_or_empty, error_message).
    """
    if not sql or not sql.strip():
        return False, "", "Query cannot be empty."

    cleaned = sql.strip().rstrip(";").strip()

    # Block multiple statements separated by semicolons (outside quotes)
    # Simple conservative check: reject semicolons inside cleaned body
    if ";" in cleaned:
        return False, "", "Multiple SQL statements are not allowed in SQL Explorer."

    # Strip SQL comments before keyword inspection
    no_comments = re.sub(r"--[^\n]*", " ", cleaned)
    no_comments = re.sub(r"/\*.*?\*/", " ", no_comments, flags=re.DOTALL).strip()

    if not re.match(r"^(SELECT|WITH|EXPLAIN)\b", no_comments, re.IGNORECASE):
        return False, "", "Only SELECT, WITH (CTE), or EXPLAIN queries are permitted."

    match = FORBIDDEN_KEYWORDS.search(no_comments)
    if match:
        return False, "", f"Forbidden SQL keyword detected: {match.group(1).upper()}"

    # Enforce row limit if not EXPLAIN and no LIMIT present
    if not re.match(r"^EXPLAIN\b", no_comments, re.IGNORECASE):
        if not re.search(r"\bLIMIT\s+\d+\b", no_comments, re.IGNORECASE):
            cleaned = f"SELECT * FROM ({cleaned}) AS _limited_subq LIMIT {max_rows}"

    return True, cleaned, ""
