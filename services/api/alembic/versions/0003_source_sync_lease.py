"""source sync lease: at most one running sync per source

Phase 1 review (2026-12-18): concurrent syncs of the same source (scheduler + manual) must be
serialised. A partial unique index on source_sync_logs(source_id) WHERE status = 'running' makes
the 'running' sync log an atomic per-source lease. Abandoned leases are closed by the application
(SYNC_LEASE_TIMEOUT_SECONDS). Existing duplicate 'running' rows, if any, are closed first.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-18 18:50:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Keep only the newest 'running' log per source; older ones can only be abandoned runs.
    op.execute(
        """
        UPDATE moi.source_sync_logs AS l
           SET status = 'failed',
               error_code = 'stale_sync_lease',
               error_message = 'Closed by migration 0003: superseded running sync',
               completed_at = now()
         WHERE l.status = 'running'
           AND EXISTS (
               SELECT 1 FROM moi.source_sync_logs AS n
                WHERE n.source_id = l.source_id AND n.status = 'running'
                  AND (n.started_at, n.id) > (l.started_at, l.id)
           )
        """
    )
    op.create_index(
        "uq_source_sync_logs_one_running",
        "source_sync_logs",
        ["source_id"],
        unique=True,
        schema="moi",
        postgresql_where=sa.text("status = 'running'"),
    )


def downgrade() -> None:
    op.drop_index("uq_source_sync_logs_one_running", table_name="source_sync_logs", schema="moi")
