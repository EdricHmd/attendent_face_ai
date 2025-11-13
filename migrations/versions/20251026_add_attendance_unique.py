"""add unique constraint for (student_id, attendance_session_id, attendance_type)

Revision ID: 20251026_add_attendance_unique
Revises: 20251018_modify_attendance_sessions_add_flags
Create Date: 2025-10-26 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251026_add_attendance_unique'
down_revision = '20251018_modify_attendance_sessions_add_flags'
branch_labels = None
depends_on = None


def upgrade():
    # create unique constraint to avoid duplicate attendance rows per session/type
    try:
        op.create_unique_constraint('uq_att_student_session_type', 'attendances', ['student_id', 'attendance_session_id', 'attendance_type'])
    except Exception:
        # best-effort: if constraint exists or DB does not support it, continue
        pass


def downgrade():
    try:
        op.drop_constraint('uq_att_student_session_type', 'attendances', type_='unique')
    except Exception:
        pass
