"""add attendance_sessions table and attendance columns

Revision ID: 20251018_add_attendance_sessions
Revises: 
Create Date: 2025-10-18 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision = '20251018_add_attendance_sessions'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # create attendance_sessions table
    op.create_table(
        'attendance_sessions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('class_section_id', sa.Integer(), nullable=False),
        sa.Column('session_number', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('session_date', sa.Date(), nullable=False),
        sa.Column('time_bucket', sa.String(length=16), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('ended_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['class_section_id'], ['class_sections.id'], ),
    )
    # create unique index for class/day/bucket
    op.create_unique_constraint('uq_session_per_class_per_day_bucket', 'attendance_sessions', ['class_section_id', 'session_date', 'time_bucket'])

    # add columns to attendances
    op.add_column('attendances', sa.Column('attendance_session_id', sa.Integer(), nullable=True))
    op.add_column('attendances', sa.Column('attendance_type', sa.String(length=16), nullable=True))
    op.create_foreign_key('fk_attendance_session', 'attendances', 'attendance_sessions', ['attendance_session_id'], ['id'])


def downgrade():
    op.drop_constraint('fk_attendance_session', 'attendances', type_='foreignkey')
    op.drop_column('attendances', 'attendance_type')
    op.drop_column('attendances', 'attendance_session_id')
    op.drop_constraint('uq_session_per_class_per_day_bucket', 'attendance_sessions', type_='unique')
    op.drop_table('attendance_sessions')
