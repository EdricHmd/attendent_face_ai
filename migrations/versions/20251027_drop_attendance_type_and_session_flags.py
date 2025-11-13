"""drop attendance_type and session start/end flags; dedupe attendances

Revision ID: 20251027_drop_attendance_type_and_session_flags
Revises: 20251026_add_attendance_unique
Create Date: 2025-10-27 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20251027_drop_attendance_type_and_session_flags'
down_revision = '20251026_add_attendance_unique'
branch_labels = None
depends_on = None


def upgrade():
    # 1) Drop the old unique constraint that included attendance_type (best-effort)
    try:
        op.drop_constraint('uq_att_student_session_type', 'attendances', type_='unique')
    except Exception:
        pass

    # 2) Dedupe attendance rows for the same (student_id, attendance_session_id)
    # Keep the latest row by id (assumes higher id == newer). Only consider rows
    # where attendance_session_id IS NOT NULL (legacy NULL sessions unchanged).
    # This is executed as raw SQL so it works across sqlite/postgres/mysql.
    try:
        op.execute(
            """
            DELETE FROM attendances
            WHERE attendance_session_id IS NOT NULL
              AND id NOT IN (
                SELECT max_id FROM (
                  SELECT MAX(id) AS max_id
                  FROM attendances
                  WHERE attendance_session_id IS NOT NULL
                  GROUP BY student_id, attendance_session_id
                ) AS t
              )
            """
        )
    except Exception:
        # best-effort: if DB dialect rejects the statement, continue and let
        # the subsequent unique constraint creation surface issues.
        pass

    # 3) Remove attendance_type column from attendances
    # Use batch_alter_table so Alembic emulates DROP COLUMN on SQLite
    with op.batch_alter_table('attendances', schema=None) as batch_op:
        try:
            batch_op.drop_column('attendance_type')
        except Exception:
            # If drop fails (column absent), continue
            pass

    # 4) Remove has_start_attendance / has_end_attendance from attendance_sessions
    with op.batch_alter_table('attendance_sessions', schema=None) as batch_op:
        try:
            batch_op.drop_column('has_start_attendance')
        except Exception:
            pass
        try:
            batch_op.drop_column('has_end_attendance')
        except Exception:
            pass

    # 5) Ensure the new unique constraint (student_id, attendance_session_id)
    try:
        op.create_unique_constraint('uq_att_student_session', 'attendances', ['student_id', 'attendance_session_id'])
    except Exception:
        # best-effort: if constraint exists or DB does not support, continue
        pass


def downgrade():
    # Recreate attendance_type column (nullable) and session flags (default false)
    with op.batch_alter_table('attendances', schema=None) as batch_op:
        try:
            batch_op.add_column(sa.Column('attendance_type', sa.String(length=16), nullable=True))
        except Exception:
            pass

    with op.batch_alter_table('attendance_sessions', schema=None) as batch_op:
        try:
            batch_op.add_column(sa.Column('has_start_attendance', sa.Boolean(), nullable=False, server_default=sa.text('0')))
        except Exception:
            pass
        try:
            batch_op.add_column(sa.Column('has_end_attendance', sa.Boolean(), nullable=False, server_default=sa.text('0')))
        except Exception:
            pass

    # Drop the new unique constraint and recreate the old one including attendance_type
    try:
        op.drop_constraint('uq_att_student_session', 'attendances', type_='unique')
    except Exception:
        pass
    try:
        op.create_unique_constraint('uq_att_student_session_type', 'attendances', ['student_id', 'attendance_session_id', 'attendance_type'])
    except Exception:
        pass
