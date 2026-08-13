"""Idempotently download and normalize the public Kaggle Discord dataset."""
import asyncio
import csv
import os
from datetime import UTC, datetime
from pathlib import Path
from sqlalchemy.dialects.postgresql import insert
from backend.db.database import SessionLocal
from backend.db.models import Channel, Member, Message, Server

DATASET = "samyakrajbayar/synthetic-discord-analytics-dataset"

def locate_csv() -> Path:
    supplied = os.getenv("DATASET_PATH")
    if supplied: return Path(supplied)
    import kagglehub
    root = Path(kagglehub.dataset_download(DATASET))
    return next(root.rglob("*.csv"))

def field(row: dict, *names: str, default: str = "unknown") -> str:
    normalized = {str(k).lower().replace(" ", "_"): str(v or "") for k, v in row.items()}
    return next((normalized[name] for name in names if normalized.get(name)), default)

async def main() -> None:
    csv_path = locate_csv()
    async with SessionLocal() as session:
        with csv_path.open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                server_id = field(row, "server_id", "guild_id"); channel_id = field(row, "channel_id"); member_id = field(row, "member_id", "user_id", "author_id")
                source_id = field(row, "message_id", "id", default=f"{channel_id}:{member_id}:{field(row, 'timestamp', 'created_at')}")
                timestamp = field(row, "timestamp", "created_at", "date")
                try: created_at = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(UTC)
                except ValueError: continue
                await session.execute(insert(Server).values(id=server_id, name=field(row, "server_name", "guild_name")).on_conflict_do_nothing())
                await session.execute(insert(Channel).values(id=channel_id, server_id=server_id, name=field(row, "channel_name")).on_conflict_do_nothing())
                await session.execute(insert(Member).values(id=member_id, server_id=server_id, username=field(row, "username", "author_name", "user_name")).on_conflict_do_nothing())
                await session.execute(insert(Message).values(source_id=source_id, server_id=server_id, channel_id=channel_id, member_id=member_id, content=field(row, "content", "message", default=""), created_at=created_at).on_conflict_do_nothing(index_elements=["source_id"]))
        await session.commit()

if __name__ == "__main__": asyncio.run(main())
