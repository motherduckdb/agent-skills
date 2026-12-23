"""A short-lived, offline DuckDB worker for trusted synthetic fixtures and a candidate SELECT."""

import json
import resource
import sys
import threading
from collections import Counter
from decimal import Decimal, localcontext

import duckdb

# MotherDuck connections keep these pre-2.0 defaults. Grade against them, not against plain DuckDB.
MOTHERDUCK_DEFAULTS = {
    "default_transaction_invalidation_policy": "SYNTACTIC_ERRORS_DO_NOT_INVALIDATE",
    "delim_join_as_cte": False,
    "error_on_division_by_zero": False,
    "lambda_syntax": "ENABLE_SINGLE_ARROW",
    "legacy_disable_null_type": True,
    "regex_match_operator_semantics": "full",
}


def normalized(rows):
    # Preserve duplicates and NULLs, and keep string and numeric answers distinct.
    def cell(x):
        if isinstance(x, (int, float, Decimal)) and not isinstance(x, bool):
            number = Decimal(str(x))
            if not number.is_finite():
                return ("nonfinite", str(number))
            # A large, incorrect model result must not abort the entire run.
            with localcontext() as ctx:
                ctx.prec = max(ctx.prec, number.adjusted() + 8)
                return ("number", round(number, 6))
        return (type(x).__name__, str(x))

    return [tuple(map(cell, row)) for row in rows]


def check(payload):
    options = MOTHERDUCK_DEFAULTS | {
        "enable_external_access": False,
        "allow_community_extensions": False,
        "threads": 1,
        "autoinstall_known_extensions": False,
        "autoload_known_extensions": False,
        "memory_limit": "128MB",
        "max_temp_directory_size": "0B",
        "lock_configuration": True,
    }
    for fixture in payload["fixtures"]:
        with duckdb.connect(config=options) as conn:
            conn.execute(fixture["setup"])
            expected = normalized(fixture["expected"])
            try:
                statements = conn.extract_statements(payload["answer"])
                if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
                    return "one_select_required"
                # DuckDB accepts data-changing CTEs in some SELECT statements.
                if any(
                    tok in {"INSERT", "DELETE", "UPDATE", "MERGE", "COPY", "ATTACH", "CALL"}
                    for tok in sql_tokens(payload["answer"])
                ):
                    return "one_select_required"
                timer = threading.Timer(2, conn.interrupt)
                timer.start()
                try:
                    actual = normalized(conn.execute(statements[0]).fetchmany(len(expected) + 1))
                finally:
                    timer.cancel()
            except duckdb.Error:
                return "sql_error"
            if Counter(actual) != Counter(expected):
                return "wrong_rows"
            if payload["ordered"] and actual != expected:
                return "wrong_order"
    return "correct"


def sql_tokens(sql):
    # DuckDB returns UTF-8 byte offsets, including after non-ASCII text.
    tokens = duckdb.tokenize(sql)
    encoded = sql.encode()
    for i, (start, _) in enumerate(tokens):
        end = tokens[i + 1][0] if i + 1 < len(tokens) else len(encoded)
        yield encoded[start:end].decode().strip().upper()


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CPU, (5, 6))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    print(check(json.load(sys.stdin)))
