"""add number_of_sessions to courses

Revision ID: 20251113_add_course_number_of_sessions
Revises: 20251027_drop_attendance_type_and_session_flags
Create Date: 2025-11-13 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251113_add_course_number_of_sessions'
down_revision = '20251027_drop_attendance_type_and_session_flags'
branch_labels = None
depends_on = None


def upgrade():
    # Add column with server_default to backfill existing rows with 6
    try:
        op.add_column('courses', sa.Column('number_of_sessions', sa.Integer(), nullable=False, server_default=sa.text('6')))
    except Exception:
        # best-effort: if column exists or DB rejects, continue
        pass

    # remove server_default for cleanliness (best-effort)
    try:
        with op.batch_alter_table('courses', schema=None) as batch_op:
            batch_op.alter_column('number_of_sessions', server_default=None)
    except Exception:
        pass


def downgrade():
    try:
        with op.batch_alter_table('courses', schema=None) as batch_op:
            batch_op.drop_column('number_of_sessions')
    except Exception:
        pass
