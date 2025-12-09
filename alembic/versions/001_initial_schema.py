"""Initial schema

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Sessions table
    op.create_table(
        'sessions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('status', sa.String(20), default='active'),
        sa.Column('original_content', sa.Text, nullable=True),
        sa.Column('content_type', sa.String(20), default='notes'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Agent jobs table
    op.create_table(
        'agent_jobs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('session_id', sa.String(36), sa.ForeignKey('sessions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('agent_type', sa.String(30), nullable=False),
        sa.Column('status', sa.String(20), default='pending'),
        sa.Column('input_draft_id', sa.String(36), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('retry_count', sa.Integer, default=0),
    )
    op.create_index('ix_agent_jobs_session_id', 'agent_jobs', ['session_id'])
    op.create_index('ix_agent_jobs_status', 'agent_jobs', ['status'])

    # Drafts table
    op.create_table(
        'drafts',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('session_id', sa.String(36), sa.ForeignKey('sessions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version', sa.Integer, default=1),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('is_current', sa.Boolean, default=True),
        sa.Column('source_type', sa.String(20), default='user'),
        sa.Column('source_job_id', sa.String(36), sa.ForeignKey('agent_jobs.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_drafts_session_id', 'drafts', ['session_id'])
    op.create_index('ix_drafts_is_current', 'drafts', ['is_current'])

    # Add foreign key for agent_jobs.input_draft_id after drafts table exists
    op.create_foreign_key(
        'fk_agent_jobs_input_draft',
        'agent_jobs',
        'drafts',
        ['input_draft_id'],
        ['id'],
        ondelete='SET NULL'
    )

    # Agent outputs table
    op.create_table(
        'agent_outputs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('job_id', sa.String(36), sa.ForeignKey('agent_jobs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('output_type', sa.String(30), nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('metadata_json', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_agent_outputs_job_id', 'agent_outputs', ['job_id'])


def downgrade() -> None:
    op.drop_table('agent_outputs')
    op.drop_constraint('fk_agent_jobs_input_draft', 'agent_jobs', type_='foreignkey')
    op.drop_table('drafts')
    op.drop_table('agent_jobs')
    op.drop_table('sessions')
