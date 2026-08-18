"""Data export API endpoints (CSV / JSON file download)."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlmodel import Session, select

from app.database import get_session
from app.models.database import DatabaseConnection
from app.models.schemas import ExportInput
from app.services.export_service import execute_and_export
from app.services.sql_validator import SqlValidationError

router = APIRouter(prefix="/api/v1/dbs", tags=["exports"])

MEDIA_TYPES = {
    "csv": "text/csv; charset=utf-8",
    "json": "application/json; charset=utf-8",
}


@router.post("/{name}/export")
async def export_query_result(
    name: str,
    input_data: ExportInput,
    session: Session = Depends(get_session),
) -> Response:
    """
    Execute a SQL query and download the result as a CSV or JSON file.

    Args:
        name: Database connection name
        input_data: Export input with SQL and format (csv/json)
        session: Database session

    Returns:
        File download response with appropriate Content-Type and
        Content-Disposition headers
    """
    # Get connection
    statement = select(DatabaseConnection).where(DatabaseConnection.name == name)
    connection = session.exec(statement).first()

    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Database connection '{name}' not found",
        )

    # Execute query and build export content
    try:
        filename, content = await execute_and_export(
            session,
            name,
            connection.db_type,
            connection.url,
            input_data.sql,
            input_data.format,
        )
    except SqlValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Export failed: {str(e)}",
        )

    media_type = MEDIA_TYPES[input_data.format]

    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(content.encode("utf-8"))),
        },
    )