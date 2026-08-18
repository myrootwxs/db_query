"""Data export service for converting query results to CSV/JSON formats."""

import csv
import io
import json
import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from sqlmodel import Session

from app.models.database import DatabaseType
from app.models.query import QuerySource
from app.models.schemas import QueryResult
from app.services.query_wrapper import execute_query_with_service

logger = logging.getLogger(__name__)

ExportFormat = Literal["csv", "json"]

# Maximum rows allowed for a single export
MAX_EXPORT_ROWS = 100_000

# Excel-friendly CSV BOM (UTF-8 with BOM so Excel opens Chinese characters correctly)
UTF8_BOM = "\ufeff"


def serialize_value(value: Any) -> Any:
    """Convert a single value to a JSON/CSV-safe primitive.

    Args:
        value: Raw value from the database driver

    Returns:
        A serializable primitive (str/int/float/bool/None)
    """
    if value is None:
        return None
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, (bytes, bytearray)):
        try:
            return bytes(value).decode("utf-8")
        except UnicodeDecodeError:
            return bytes(value).hex()
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return value


def _column_names(result: QueryResult) -> list[str]:
    """Extract ordered column names from a QueryResult."""
    return [col.name for col in result.columns]


def result_to_csv(
    result: QueryResult,
    delimiter: str = ",",
    include_header: bool = True,
) -> str:
    """Convert a QueryResult to CSV text.

    Args:
        result: Query result from adapter
        delimiter: Field delimiter (default comma)
        include_header: Whether to include the header row

    Returns:
        CSV content as a string (UTF-8 with BOM for Excel compatibility)
    """
    columns = _column_names(result)
    buffer = io.StringIO()
    writer = csv.writer(
        buffer,
        delimiter=delimiter,
        quoting=csv.QUOTE_MINIMAL,
        lineterminator="\r\n",
    )

    if include_header:
        writer.writerow(columns)

    for row in result.rows:
        writer.writerow([serialize_value(row.get(col)) for col in columns])

    return UTF8_BOM + buffer.getvalue()


def result_to_json(result: QueryResult, sql: str = "") -> str:
    """Convert a QueryResult to pretty-printed JSON text.

    The output contains metadata (columns, rowCount, sql) and the rows array,
    each row being an object keyed by column name.

    Args:
        result: Query result from adapter
        sql: Original SQL for provenance

    Returns:
        JSON content as a string
    """
    columns = [
        {"name": col.name, "dataType": col.data_type} for col in result.columns
    ]

    rows = [
        {col: serialize_value(row.get(col)) for col in _column_names(result)}
        for row in result.rows
    ]

    payload = {
        "columns": columns,
        "rowCount": result.row_count,
        "sql": sql,
        "exportedAt": datetime.now().isoformat(),
        "rows": rows,
    }

    return json.dumps(payload, ensure_ascii=False, indent=2, default=str)


async def execute_and_export(
    session: Session,
    database_name: str,
    db_type: DatabaseType,
    url: str,
    sql: str,
    export_format: ExportFormat,
) -> tuple[str, str]:
    """Execute a query and return (filename, content) in the requested format.

    Args:
        session: SQLite database session (for history persistence)
        database_name: Database connection name
        db_type: Database type
        url: Database connection URL
        sql: SQL SELECT query
        export_format: "csv" or "json"

    Returns:
        Tuple of (suggested_filename, file_content)

    Raises:
        ValueError: If export format is unsupported
        SqlValidationError: If SQL validation fails
        Exception: If query execution fails
    """
    if export_format not in ("csv", "json"):
        raise ValueError(f"Unsupported export format: {export_format}")

    # Execute query with an elevated limit for full-data export
    result = await execute_query_with_service(
        session,
        database_name,
        db_type,
        url,
        sql,
        QuerySource.MANUAL,
        limit=MAX_EXPORT_ROWS,
    )

    logger.info(
        f"Exporting {result.row_count} rows from '{database_name}' "
        f"as {export_format.upper()}"
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = database_name.replace(" ", "_")

    if export_format == "csv":
        filename = f"{safe_name}_{timestamp}.csv"
        content = result_to_csv(result)
    elif export_format == "json":
        filename = f"{safe_name}_{timestamp}.json"
        content = result_to_json(result, sql=sql)
    else:
        raise ValueError(f"Unsupported export format: {export_format}")

    return filename, content