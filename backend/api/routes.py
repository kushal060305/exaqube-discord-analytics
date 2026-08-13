import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from backend.agent.orchestrator import Agent
from backend.api.schemas import ChatRequest, PinRequest, QueryRequest, ReorderRequest
from backend.core.config import settings
from backend.db.database import get_session, readonly_engine
from backend.db.models import Artifact, PinnedChart
from backend.services.query_executor import execute_safe_query
from backend.services.sql_safety import SQLValidationError

router = APIRouter(); agent = Agent()

@router.get("/health")
async def health() -> dict[str, str]:
    try:
        async with readonly_engine.connect() as connection: await connection.execute(text("SELECT 1"))
    except Exception as exc: raise HTTPException(503, detail="Database unavailable") from exc
    return {"status": "ready", "database": "reachable"}

@router.get("/plugins")
async def plugins() -> list[dict]: return agent.registry.definitions()

@router.post("/query")
async def query(body: QueryRequest) -> dict:
    try: sql, rows = await execute_safe_query(body.sql)
    except SQLValidationError as exc: raise HTTPException(400, detail={"code": exc.code, "message": exc.message}) from exc
    return {"sql": sql, "rows": rows, "row_count": len(rows)}

@router.post("/chat")
async def chat(body: ChatRequest) -> dict:
    events = [event async for event in agent.run(body.message)]
    return events[-1] if events else {"event": "error", "message": "No response"}

@router.post("/chat/stream")
async def chat_stream(body: ChatRequest, request: Request) -> StreamingResponse:
    async def events():
        async for event in agent.run(body.message):
            if await request.is_disconnected(): return
            yield f"event: {event['event']}\ndata: {json.dumps(event, default=str)}\n\n"
    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@router.get("/artifacts/{artifact_id}")
async def download_artifact(artifact_id: UUID, session: AsyncSession = Depends(get_session)) -> FileResponse:
    artifact = await session.get(Artifact, artifact_id)
    if not artifact or artifact.expires_at < datetime.now(UTC): raise HTTPException(404, detail="Artifact not found")
    path = settings.artifact_dir / artifact.storage_key
    if not path.is_file(): raise HTTPException(404, detail="Artifact file unavailable")
    return FileResponse(path, media_type=artifact.mime_type, filename=artifact.filename)

@router.get("/dashboard")
async def dashboard(session: AsyncSession = Depends(get_session)) -> list[dict]:
    charts = (await session.scalars(select(PinnedChart).order_by(PinnedChart.position))).all()
    return [{"id": str(c.id), "title": c.title, "sql": c.sql, "chart_spec": c.chart_spec, "position": c.position} for c in charts]

@router.post("/dashboard", status_code=201)
async def pin_chart(body: PinRequest, session: AsyncSession = Depends(get_session)) -> dict:
    chart = PinnedChart(title=body.title, sql=body.sql, chart_spec=body.chart_spec, position=body.position); session.add(chart); await session.commit(); await session.refresh(chart)
    return {"id": str(chart.id)}

@router.delete("/dashboard/{chart_id}", status_code=204)
async def unpin_chart(chart_id: UUID, session: AsyncSession = Depends(get_session)) -> None:
    chart = await session.get(PinnedChart, chart_id)
    if not chart: raise HTTPException(404, detail="Pinned chart not found")
    await session.delete(chart); await session.commit()

@router.put("/dashboard/order", status_code=204)
async def reorder(body: ReorderRequest, session: AsyncSession = Depends(get_session)) -> None:
    charts = {c.id: c for c in (await session.scalars(select(PinnedChart).where(PinnedChart.id.in_(body.ids)))).all()}
    if len(charts) != len(body.ids): raise HTTPException(400, detail="One or more chart IDs are invalid")
    for position, chart_id in enumerate(body.ids): charts[chart_id].position = position
    await session.commit()
