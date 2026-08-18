"""Tests for export service (CSV/JSON conversion)."""

import json
from datetime import datetime
from decimal import Decimal

import pytest

from app.models.schemas import QueryColumn, QueryResult
from app.services.export_service import (
    UTF8_BOM,
    result_to_csv,
    result_to_json,
    serialize_value,
)


def _make_result() -> QueryResult:
    """Build a sample QueryResult with tricky values."""
    return QueryResult(
        columns=[
            QueryColumn(name="id", data_type="integer"),
            QueryColumn(name="name", data_type="text"),
            QueryColumn(name="price", data_type="numeric"),
            QueryColumn(name="created_at", data_type="timestamp"),
            QueryColumn(name="note", data_type="text"),
        ],
        rows=[
            {
                "id": 1,
                "name": 'Widget "Pro", large',
                "price": Decimal("19.99"),
                "created_at": datetime(2026, 8, 18, 9, 0, 0),
                "note": None,
            },
            {
                "id": 2,
                "name": "中文测试",
                "price": Decimal("0.5"),
                "created_at": datetime(2026, 8, 18, 9, 5, 0),
                "note": "line1\nline2",
            },
        ],
        rowCount=2,
        executionTimeMs=12,
        sql="SELECT * FROM t",
    )


class TestSerializeValue:
    def test_none(self):
        assert serialize_value(None) is None

    def test_datetime(self):
        assert serialize_value(datetime(2026, 1, 1)) == "2026-01-01T00:00:00"

    def test_decimal(self):
        assert serialize_value(Decimal("3.14")) == 3.14

    def test_passthrough(self):
        assert serialize_value(42) == 42
        assert serialize_value("abc") == "abc"
        assert serialize_value(True) is True


class TestResultToCsv:
    def test_has_bom_and_header(self):
        csv_text = result_to_csv(_make_result())
        assert csv_text.startswith(UTF8_BOM)
        lines = csv_text[len(UTF8_BOM):].split("\r\n")
        assert lines[0] == "id,name,price,created_at,note"

    def test_quotes_escaped_and_multiline(self):
        csv_text = result_to_csv(_make_result())
        assert '"Widget ""Pro"", large"' in csv_text

    def test_null_is_empty(self):
        csv_text = result_to_csv(_make_result())
        lines = csv_text[len(UTF8_BOM):].split("\r\n")
        # Row 1 ends with empty note field
        assert lines[1].endswith(",")

    def test_custom_delimiter(self):
        csv_text = result_to_csv(_make_result(), delimiter=";")
        assert csv_text[len(UTF8_BOM):].split("\r\n")[0] == "id;name;price;created_at;note"

    def test_no_header(self):
        csv_text = result_to_csv(_make_result(), include_header=False)
        lines = csv_text[len(UTF8_BOM):].split("\r\n")
        assert lines[0].startswith("1,")


class TestResultToJson:
    def test_valid_json_with_metadata(self):
        json_text = result_to_json(_make_result(), sql="SELECT * FROM t")
        data = json.loads(json_text)
        assert data["rowCount"] == 2
        assert data["sql"] == "SELECT * FROM t"
        assert data["columns"][0] == {"name": "id", "dataType": "integer"}
        assert "exportedAt" in data
        assert len(data["rows"]) == 2

    def test_values_serialized(self):
        data = json.loads(result_to_json(_make_result()))
        assert data["rows"][0]["price"] == 19.99
        assert data["rows"][0]["created_at"] == "2026-08-18T09:00:00"
        assert data["rows"][0]["note"] is None
        assert data["rows"][1]["name"] == "中文测试"

    def test_empty_result(self):
        empty = QueryResult(
            columns=[QueryColumn(name="id", data_type="integer")],
            rows=[],
            rowCount=0,
            executionTimeMs=1,
            sql="SELECT 1 WHERE FALSE",
        )
        data = json.loads(result_to_json(empty))
        assert data["rows"] == []
        assert data["rowCount"] == 0