"""One-time PostgreSQL database initialisation script."""
import asyncio
import sys
import uuid

sys.path.insert(0, "src")

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine

from ai_interview_platform.domain.enums import UserRole
from ai_interview_platform.infrastructure.database.models import Base
from ai_interview_platform.infrastructure.database.session import create_session_factory
from ai_interview_platform.infrastructure.database.models import JobModel, UserModel
from ai_interview_platform.infrastructure.security.auth import hash_password

DB_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_interview_db"


async def main() -> None:
    engine = create_async_engine(DB_URL, echo=False)

    # Create all tables (safe — won't drop existing)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[DB] All tables created / verified.")

    # Seed default data
    session_factory = create_session_factory(engine)

    async with session_factory() as session:
        # Recruiter user
        res = await session.execute(
            select(UserModel).where(UserModel.email == "recruiter@platform.com")
        )
        if res.scalar_one_or_none() is None:
            session.add(UserModel(
                email="recruiter@platform.com",
                hashed_password=hash_password("password123"),
                name="Lead Recruiter",
                role=UserRole.RECRUITER,
            ))
            print("[DB] Seeded recruiter user: recruiter@platform.com / password123")
        else:
            print("[DB] Recruiter user already exists — skipped.")

        # Demo job
        job_res = await session.execute(select(JobModel))
        if not job_res.scalars().all():
            session.add(JobModel(
                id=uuid.UUID("11111111-1111-4111-8111-111111111111"),
                title="Senior Full-Stack Engineer",
                description=(
                    "Architect async Python FastAPI backend services and spatial Next.js "
                    "interfaces. Candidate should possess strong skills in Python, FastAPI, "
                    "React, TypeScript, SQL, and Docker."
                ),
                match_threshold=65,
            ))
            print("[DB] Seeded demo job: Senior Full-Stack Engineer")
        else:
            print("[DB] Demo job already exists — skipped.")

        await session.commit()

    # List all tables
    async with engine.connect() as conn:
        result = await conn.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
        )
        tables = [r[0] for r in result.fetchall()]
        print(f"[DB] Tables in ai_interview_db: {tables}")

    await engine.dispose()
    print("\n[DB] PostgreSQL database is fully ready!")


if __name__ == "__main__":
    asyncio.run(main())
