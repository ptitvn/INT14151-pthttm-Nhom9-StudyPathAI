"""v2.1: question status/version, quiz answer snapshot, support_plans, simulation_scenarios

Revision ID: a91c3e2b7f10
Revises: d22c80fceace
Create Date: 2026-12-21 21:50:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "a91c3e2b7f10"
down_revision: Union[str, None] = "d22c80fceace"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "questions",
        sa.Column("status", sa.String(length=20), nullable=False, server_default="PUBLISHED"),
    )
    op.add_column(
        "questions",
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_questions_status", "questions", ["status"])

    op.add_column(
        "quiz_answers",
        sa.Column("question_snapshot", sa.JSON(), nullable=False, server_default="{}"),
    )

    op.create_table(
        "support_plans",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("advisor_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("goal", sa.Text(), nullable=False, server_default=""),
        sa.Column("action_steps", sa.Text(), nullable=False, server_default=""),
        sa.Column("priority", sa.String(length=20), nullable=False, server_default="HIGH"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="PENDING"),
        sa.Column("baseline_risk", sa.Float(), nullable=True),
        sa.Column("current_risk", sa.Float(), nullable=True),
        sa.Column("next_review_date", sa.Date(), nullable=True),
        sa.Column("outcome_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('PENDING','IN_PROGRESS','MONITORING','COMPLETED','CANCELLED')",
            name="ck_support_plan_status",
        ),
        sa.ForeignKeyConstraint(["advisor_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_support_plans_advisor_id", "support_plans", ["advisor_id"])
    op.create_index("ix_support_plans_student_id", "support_plans", ["student_id"])
    op.create_index("ix_support_plans_status", "support_plans", ["status"])

    op.create_table(
        "simulation_scenarios",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("subject_name", sa.String(length=180), nullable=False, server_default=""),
        sa.Column("baseline_input", sa.JSON(), nullable=False),
        sa.Column("simulated_input", sa.JSON(), nullable=False),
        sa.Column("baseline_risk", sa.Float(), nullable=False),
        sa.Column("simulated_risk", sa.Float(), nullable=False),
        sa.Column("model_version", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_simulation_scenarios_user_id", "simulation_scenarios", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_simulation_scenarios_user_id", table_name="simulation_scenarios")
    op.drop_table("simulation_scenarios")
    op.drop_index("ix_support_plans_status", table_name="support_plans")
    op.drop_index("ix_support_plans_student_id", table_name="support_plans")
    op.drop_index("ix_support_plans_advisor_id", table_name="support_plans")
    op.drop_table("support_plans")
    op.drop_column("quiz_answers", "question_snapshot")
    op.drop_index("ix_questions_status", table_name="questions")
    op.drop_column("questions", "version")
    op.drop_column("questions", "status")
