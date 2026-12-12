"""M4 artifact registry tables

Revision ID: b7c1d2e4f5a6
Revises: 3904cd785287
Create Date: 2026-12-12 07:30:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7c1d2e4f5a6"
down_revision: str | None = "3904cd785287"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "calibration_sets",
        sa.Column("id", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("method", sa.String(length=240), nullable=False),
        sa.Column("seed", sa.Integer(), nullable=False),
        sa.Column("image_count", sa.Integer(), nullable=False),
        sa.Column("defect_boxes", sa.Integer(), nullable=False),
        sa.Column("images_with_defects", sa.Integer(), nullable=False),
        sa.Column("layout", sa.String(length=20), nullable=False),
        sa.Column("tensor_shape", sa.JSON(), nullable=False),
        sa.Column("tensor_dtype", sa.String(length=40), nullable=False),
        sa.Column("selection_sha256", sa.String(length=64), nullable=True),
        sa.Column("tensor_sha256", sa.String(length=64), nullable=True),
        sa.Column("manifest_path", sa.Text(), nullable=False),
        sa.Column("manifest_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("calibration_sets", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_calibration_sets_name"), ["name"], unique=True
        )

    op.create_table(
        "quantization_runs",
        sa.Column("id", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("precision", sa.String(length=40), nullable=False),
        sa.Column("calibration_set", sa.String(length=120), nullable=True),
        sa.Column("method", sa.String(length=80), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("provenance", sa.String(length=40), nullable=False),
        sa.Column("target", sa.String(length=160), nullable=False),
        sa.Column("config_path", sa.Text(), nullable=False),
        sa.Column("config_sha256", sa.String(length=64), nullable=True),
        sa.Column("config_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("quantization_runs", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_quantization_runs_name"), ["name"], unique=True
        )

    op.create_table(
        "compilation_runs",
        sa.Column("id", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("config_path", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("provenance", sa.String(length=40), nullable=False),
        sa.Column("target", sa.String(length=160), nullable=False),
        sa.Column("mpk_path", sa.Text(), nullable=True),
        sa.Column("mpk_sha256", sa.String(length=64), nullable=True),
        sa.Column("command", sa.Text(), nullable=True),
        sa.Column("log_path", sa.Text(), nullable=True),
        sa.Column("request_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("compilation_runs", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_compilation_runs_name"), ["name"], unique=True
        )


def downgrade() -> None:
    with op.batch_alter_table("compilation_runs", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_compilation_runs_name"))
    op.drop_table("compilation_runs")

    with op.batch_alter_table("quantization_runs", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_quantization_runs_name"))
    op.drop_table("quantization_runs")

    with op.batch_alter_table("calibration_sets", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_calibration_sets_name"))
    op.drop_table("calibration_sets")
