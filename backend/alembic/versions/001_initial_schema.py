"""Initial database schema — works on PostgreSQL and SQLite.

Revision ID: 001_initial
Revises:
Create Date: 2026-07-27
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import text

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _is_postgresql() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def _uuid_col(name: str, **kwargs):
    """Return UUID column — native on PostgreSQL, CHAR(36) on SQLite."""
    if _is_postgresql():
        from sqlalchemy.dialects.postgresql import UUID as PG_UUID
        return sa.Column(name, PG_UUID(as_uuid=True), **kwargs)
    return sa.Column(name, sa.CHAR(36), **kwargs)


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"

    # ── Create ENUMs on PostgreSQL ───────────────────────────────────────────
    if is_pg:
        bind.execute(text(
            "DO $$ BEGIN "
            "CREATE TYPE user_role AS ENUM ('RECRUITER', 'CANDIDATE'); "
            "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
        ))
        bind.execute(text(
            "DO $$ BEGIN "
            "CREATE TYPE candidate_status AS ENUM "
            "('PENDING', 'REJECTED', 'PASSED', 'DISQUALIFIED', 'COMPLETED'); "
            "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
        ))
        bind.execute(text(
            "DO $$ BEGIN "
            "CREATE TYPE proctor_event_type AS ENUM ('TAB_SWITCH', 'FOCUS_LOST'); "
            "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
        ))

    user_role_col   = sa.Column("role",       sa.String(20), nullable=False, server_default="CANDIDATE")
    cand_status_col = sa.Column("status",     sa.String(20), nullable=False, server_default="PENDING")
    event_type_col  = sa.Column("event_type", sa.String(20), nullable=False)

    if is_pg:
        user_role_col   = sa.Column("role",       sa.Enum("RECRUITER", "CANDIDATE",         name="user_role",             create_type=False), nullable=False, server_default="CANDIDATE")
        cand_status_col = sa.Column("status",     sa.Enum("PENDING", "REJECTED", "PASSED", "DISQUALIFIED", "COMPLETED",  name="candidate_status",   create_type=False), nullable=False, server_default="PENDING")
        event_type_col  = sa.Column("event_type", sa.Enum("TAB_SWITCH", "FOCUS_LOST",        name="proctor_event_type",    create_type=False), nullable=False)

    # ── users ────────────────────────────────────────────────────────────────
    op.create_table(
        "users",
        _uuid_col("id", nullable=False),
        sa.Column("email",            sa.String(255), nullable=False),
        sa.Column("hashed_password",  sa.String(255), nullable=False),
        sa.Column("name",             sa.String(255), nullable=False),
        user_role_col,
        sa.Column("created_at",       sa.DateTime(),  nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"])

    # ── jobs ─────────────────────────────────────────────────────────────────
    op.create_table(
        "jobs",
        _uuid_col("id", nullable=False),
        sa.Column("title",            sa.String(500), nullable=False),
        sa.Column("description",      sa.Text(),      nullable=False),
        sa.Column("match_threshold",  sa.Integer(),   nullable=False, server_default="65"),
        sa.Column("created_at",       sa.DateTime(),  nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id"),
    )

    # ── candidates ───────────────────────────────────────────────────────────
    op.create_table(
        "candidates",
        _uuid_col("id", nullable=False),
        _uuid_col("job_id", nullable=False),
        sa.Column("name",             sa.String(255),  nullable=False),
        sa.Column("email",            sa.String(255),  nullable=False),
        sa.Column("resume_url",       sa.String(1024), nullable=True),
        cand_status_col,
        sa.Column("final_score",      sa.Float(),      nullable=True),
        sa.Column("media_url",        sa.String(1024), nullable=True),
        sa.Column("created_at",       sa.DateTime(),   nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    # ── questions ────────────────────────────────────────────────────────────
    op.create_table(
        "questions",
        _uuid_col("id", nullable=False),
        _uuid_col("job_id", nullable=False),
        _uuid_col("candidate_id", nullable=False),
        sa.Column("question_text",    sa.Text(),    nullable=False),
        sa.Column("order_index",      sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidates.id"]),
        sa.ForeignKeyConstraint(["job_id"],       ["jobs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    # ── responses ────────────────────────────────────────────────────────────
    op.create_table(
        "responses",
        _uuid_col("id", nullable=False),
        _uuid_col("question_id", nullable=False),
        _uuid_col("candidate_id", nullable=False),
        sa.Column("answer_text",      sa.Text(),    nullable=False),
        sa.Column("ai_score",         sa.Float(),   nullable=True),
        sa.Column("ai_feedback",      sa.Text(),    nullable=True),
        sa.Column("created_at",       sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidates.id"]),
        sa.ForeignKeyConstraint(["question_id"],  ["questions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("question_id"),
    )

    # ── proctoring_events ────────────────────────────────────────────────────
    op.create_table(
        "proctoring_events",
        _uuid_col("id", nullable=False),
        _uuid_col("candidate_id", nullable=False),
        event_type_col,
        sa.Column("timestamp",        sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidates.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("proctoring_events")
    op.drop_table("responses")
    op.drop_table("questions")
    op.drop_table("candidates")
    op.drop_table("jobs")
    op.drop_table("users")

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        bind.execute(text("DROP TYPE IF EXISTS proctor_event_type"))
        bind.execute(text("DROP TYPE IF EXISTS candidate_status"))
        bind.execute(text("DROP TYPE IF EXISTS user_role"))
