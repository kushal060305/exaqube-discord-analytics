import asyncio
from sqlalchemy import text
from backend.db.database import engine
from backend.db.models import Base


async def main() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
        await connection.execute(text("GRANT SELECT ON ALL TABLES IN SCHEMA public TO analytics_reader"))


if __name__ == "__main__":
    asyncio.run(main())
