import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from ai_interview_platform.domain.enums import UserRole
from ai_interview_platform.infrastructure.config.logger import setup_logger
from ai_interview_platform.infrastructure.config.settings import Settings, get_settings
from ai_interview_platform.infrastructure.database.models import Base, JobModel, UserModel
from ai_interview_platform.infrastructure.database.session import (
    create_engine,
    create_session_factory,
)
from ai_interview_platform.infrastructure.security.auth import hash_password
from ai_interview_platform.infrastructure.storage.factory import create_object_storage
from ai_interview_platform.presentation.api.auth import router as auth_router
from ai_interview_platform.presentation.api.candidates import router as candidates_router
from ai_interview_platform.presentation.api.evaluations import router as evaluations_router
from ai_interview_platform.presentation.api.health import router as health_router
from ai_interview_platform.presentation.api.jobs import router as jobs_router
from ai_interview_platform.presentation.api.sessions import router as sessions_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings: Settings = app.state.settings
    engine: AsyncEngine = create_engine(settings)
    db_dialect = "unknown"

    # Test primary database connectivity (PostgreSQL or configured DB)
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            db_dialect = engine.dialect.name
            print(f"[Database] Connected to {db_dialect} successfully.")

        # Create all tables in case they don't exist yet (safe: won't drop existing)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            if conn.dialect.name == "sqlite":
                res = await conn.execute(text("PRAGMA table_info(jobs)"))
                cols = [r[1] for r in res.fetchall()]
                if "num_questions" not in cols:
                    await conn.execute(text("ALTER TABLE jobs ADD COLUMN num_questions INTEGER NOT NULL DEFAULT 10"))
                    print("[Database] Auto-migrated SQLite schema: Added missing 'num_questions' column to 'jobs'.")
            print("[Database] Schema verified / tables created.")

    except Exception as err:
        print(f"[Database Warning] Primary DB connection failed: {err}")
        print("[Database Notice] Falling back to SQLite local database for dev session...")

        sqlite_url = "sqlite+aiosqlite:///ai_interview_dev.db"
        engine = create_async_engine(
            sqlite_url,
            connect_args={"check_same_thread": False},
        )
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            res = await conn.execute(text("PRAGMA table_info(jobs)"))
            cols = [r[1] for r in res.fetchall()]
            if "num_questions" not in cols:
                await conn.execute(text("ALTER TABLE jobs ADD COLUMN num_questions INTEGER NOT NULL DEFAULT 10"))
                print("[Database] Auto-migrated SQLite schema: Added missing 'num_questions' column to 'jobs'.")
        db_dialect = "sqlite"
        print("[Database] SQLite fallback ready. Tables created.")

    session_factory: async_sessionmaker[AsyncSession] = create_session_factory(engine)
    object_storage = create_object_storage(settings)

    app.state.engine = engine
    app.state.db_dialect = db_dialect
    app.state.session_factory = session_factory
    app.state.object_storage = object_storage

    # Seed default recruiter account and demo job if not already present
    async with session_factory() as db_session:
        res = await db_session.execute(
            select(UserModel).where(UserModel.email == "recruiter@platform.com")
        )
        if res.scalar_one_or_none() is None:
            db_session.add(
                UserModel(
                    email="recruiter@platform.com",
                    hashed_password=hash_password("password123"),
                    name="Lead Recruiter",
                    role=UserRole.RECRUITER,
                )
            )
            print("[Database] Seeded default recruiter account.")

        job_res = await db_session.execute(select(JobModel))
        if not job_res.scalars().all():
            db_session.add(
                JobModel(
                    id=uuid.UUID("11111111-1111-4111-8111-111111111111"),
                    title="Senior Full-Stack Engineer",
                    description=(
                        "Architect async Python FastAPI backend services and spatial Next.js "
                        "interfaces. Candidate should possess strong skills in Python, FastAPI, "
                        "React, TypeScript, SQL, and Docker."
                    ),
                    match_threshold=65,
                )
            )
            print("[Database] Seeded demo job posting.")

        await db_session.commit()

    yield

    await engine.dispose()
    print("[Database] Engine disposed cleanly.")


from ai_interview_platform.presentation.api.mock_interviews import router as mock_interviews_router


def create_app(settings: Settings | None = None) -> FastAPI:
    setup_logger()
    app_settings = settings or get_settings()

    app = FastAPI(
        title=app_settings.app_name,
        debug=app_settings.debug,
        lifespan=lifespan,
    )
    app.state.settings = app_settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.get("/")
    async def root() -> dict[str, str]:
        return {"message": app_settings.app_name, "status": "running"}

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon():
        from fastapi.responses import Response
        return Response(status_code=204)

    app.include_router(health_router, prefix=app_settings.api_prefix, tags=["health"])
    app.include_router(auth_router, prefix=app_settings.api_prefix)
    app.include_router(jobs_router, prefix=app_settings.api_prefix)
    app.include_router(candidates_router, prefix=app_settings.api_prefix)
    app.include_router(sessions_router, prefix=app_settings.api_prefix)
    app.include_router(evaluations_router, prefix=app_settings.api_prefix)
    app.include_router(mock_interviews_router, prefix=app_settings.api_prefix)

    # Local Filesystem Storage Static Route
    storage_dir = Path("storage")
    storage_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/storage", StaticFiles(directory="storage"), name="storage")

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        if app_settings.debug:
            return JSONResponse(
                status_code=500,
                content={"detail": str(exc), "path": str(request.url.path)},
            )
        return JSONResponse(status_code=500, content={"detail": "Internal server error."})

    return app


app = create_app()
