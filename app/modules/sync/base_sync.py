import psycopg2
from psycopg2.extras import execute_values

from app.core.config import settings
from app.modules.sync.sap_connection import get_sap_connection


def _execute_sap_query(query: str, column_map: dict, params: tuple = ()):
    """Run a query on SAP and yield each row with our column names.

    column_map renames SAP columns to ours, e.g. {"MATNR": "material_id"}.
    The connection is opened and closed here, so callers never manage it.
    Rows are yielded one at a time, so a large table is never held in memory.
    """
    with get_sap_connection() as conn:
        cursor = conn.cursor(as_dict=True)
        cursor.execute(query, params)
        for row in cursor:
            yield {column_map[k]: v for k, v in row.items()}


def fetch_from_sap(sap_table: str, column_map: dict, where_clause: str = "", params: tuple = ()):
    """Yield every row of a SAP table, renamed with column_map."""
    sap_columns = ", ".join(column_map.keys())
    query = f"SELECT {sap_columns} FROM {sap_table} {where_clause}"
    yield from _execute_sap_query(query, column_map, params)


def unique_fetch_from_sap(sap_table: str, column_map: dict, where_clause: str = "", params: tuple = ()):
    """Yield DISTINCT rows of a SAP table, renamed with column_map.

    Use it when SAP repeats one entity, e.g. a customer once per sales org.
    DISTINCT over the mapped columns collapses those copies into one row.
    """
    sap_columns = ", ".join(column_map.keys())
    query = f"SELECT DISTINCT {sap_columns} FROM {sap_table} {where_clause}"
    yield from _execute_sap_query(query, column_map, params)


def bulk_upsert(
    target_table: str,
    target_columns: list[str],
    conflict_columns: list[str],
    rows,
    transform=None,
    batch_size: int = 5000,
) -> int:
    """Insert rows into our Postgres table in batches, skipping keys that exist.

    ON CONFLICT DO NOTHING keeps the row already there, so re-running a sync
    is safe. transform, if given, cleans each row before it is inserted.
    Returns the number of rows sent, not the number actually inserted.
    """
    pg_conn = psycopg2.connect(settings.sync_database_url.replace("+psycopg2", ""))
    pg_conn.autocommit = False
    total = 0

    cols = ", ".join(target_columns)
    conflict = ", ".join(conflict_columns)
    sql = (
        f"INSERT INTO {target_table} ({cols}) VALUES %s "
        f"ON CONFLICT ({conflict}) DO NOTHING"
    )

    try:
        with pg_conn.cursor() as cur:
            batch = []
            for row in rows:
                if transform:
                    row = transform(row)
                batch.append(tuple(row.get(c) for c in target_columns))
                if len(batch) >= batch_size:
                    execute_values(cur, sql, batch)
                    total += len(batch)
                    batch = []
            if batch:
                execute_values(cur, sql, batch)
                total += len(batch)
        pg_conn.commit()
    except Exception:
        pg_conn.rollback()
        raise
    finally:
        pg_conn.close()

    return total