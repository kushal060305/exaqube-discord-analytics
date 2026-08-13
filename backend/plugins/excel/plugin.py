from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4
from pydantic import BaseModel, Field
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sqlalchemy.ext.asyncio import AsyncSession
from backend.core.config import settings
from backend.db.models import Artifact
from backend.db.database import SessionLocal
from backend.plugins.base import Plugin, PluginContext, PluginResult


class ExcelInput(BaseModel):
    result_sets: list[dict] = Field(max_length=10)
    filename: str = Field(default="analytics.xlsx", pattern=r"^[A-Za-z0-9_. -]+\.xlsx$")


class ExcelPlugin(Plugin):
    name = "excel"
    description = "Create a formatted real XLSX workbook from up to ten structured result sets."
    input_model = ExcelInput
    accepts_prior = {"result_sets": "$result"}

    async def execute(self, context: PluginContext, arguments: ExcelInput):
        total = sum(len(item.get("rows", [])) for item in arguments.result_sets)
        if total > settings.max_excel_rows:
            yield {"result": PluginResult(ok=False, error={"code": "EXPORT_TOO_LARGE", "message": f"Workbook exceeds {settings.max_excel_rows} row limit"})}
            return
        yield {"event": "tool_progress", "message": "Generating Excel workbook"}
        import asyncio
        def write() -> tuple[str, int]:
            settings.artifact_dir.mkdir(parents=True, exist_ok=True)
            key = f"{uuid4()}.xlsx"; path = settings.artifact_dir / key
            workbook = Workbook(); workbook.remove(workbook.active)
            for index, result in enumerate(arguments.result_sets, 1):
                sheet = workbook.create_sheet(f"Results {index}")
                rows = result.get("rows", []); cols = result.get("columns") or (list(rows[0]) if rows else [])
                sheet.append(cols)
                for cell in sheet[1]: cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor="1F4E78")
                for row in rows: sheet.append([row.get(col) for col in cols])
                for col in sheet.columns: sheet.column_dimensions[col[0].column_letter].width = min(max(len(str(c.value or "")) for c in col) + 2, 40)
                sheet.freeze_panes = "A2"
            workbook.save(path); return key, path.stat().st_size
        key, size = await asyncio.to_thread(write)
        async with SessionLocal() as session:
            artifact = Artifact(filename=arguments.filename, mime_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", storage_key=key, size_bytes=size, expires_at=datetime.now(UTC) + timedelta(hours=settings.artifact_retention_hours))
            session.add(artifact); await session.commit(); await session.refresh(artifact)
        yield {"result": PluginResult(ok=True, data={"kind": "artifact", "artifact_id": str(artifact.id), "filename": artifact.filename, "mime_type": artifact.mime_type})}


PLUGIN = ExcelPlugin
