import asyncio
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import pool, create_engine as sync_create_engine
from sqlalchemy.engine import Connection

# Ensure src is on the path so models can be imported
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ai_interview_platform.infrastructure.config.settings import get_settings
from ai_interview_platform.infrastructure.database import models  # noqa: F401 – registers all models
from ai_interview_platform.infrastructure.database.session import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Build the sync URL from settings (strip async driver prefix)
settings = get_settings()
db_url = settings.database_url

sync_url = (
    db_url
    .replace("postgresql+asyncpg://", "postgresql+psycopg2://")
    .replace("sqlite+aiosqlite://", "sqlite://")
)

config.set_main_option("sqlalchemy.url", sync_url)


def run_migrations_offline() -> None:
    """Generate a SQL migration script without connecting to DB."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Connect synchronously and run migrations."""
    url = config.get_main_option("sqlalchemy.url")
    connectable = sync_create_engine(url, poolclass=pool.NullPool)

    with connectable.connect() as connection:
        do_run_migrations(connection)

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
