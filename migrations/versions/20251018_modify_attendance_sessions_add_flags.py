"""modify attendance_sessions: add flags and drop unique constraint

Revision ID: 20251018_modify_attendance_sessions_add_flags
Revises: 20251018_add_attendance_sessions
Create Date: 2025-10-18 00:10:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251018_modify_attendance_sessions_add_flags'
down_revision = '20251018_add_attendance_sessions'
branch_labels = None
depends_on = None


def upgrade():
    # add boolean flags for start/end attendance
    op.add_column('attendance_sessions', sa.Column('has_start_attendance', sa.Boolean(), nullable=False, server_default=sa.text('0')))
    op.add_column('attendance_sessions', sa.Column('has_end_attendance', sa.Boolean(), nullable=False, server_default=sa.text('0')))

    # drop unique constraint if exists
    try:
        op.drop_constraint('uq_session_per_class_per_day_bucket', 'attendance_sessions', type_='unique')
    except Exception:
        # best-effort: constraint might not exist
        pass


def downgrade():
    # re-create unique constraint (best-effort)
    try:
        op.create_unique_constraint('uq_session_per_class_per_day_bucket', 'attendance_sessions', ['class_section_id', 'session_date', 'time_bucket'])
    except Exception:
        pass
    op.drop_column('attendance_sessions', 'has_end_attendance')
    op.drop_column('attendance_sessions', 'has_start_attendance')
