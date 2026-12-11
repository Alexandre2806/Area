"""encrypt third-party tokens

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-12 10:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

from app.db.encryption import TokenDecryptionError, decrypt, encrypt

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

subscriptions = sa.table(
    "subscriptions",
    sa.column("id", sa.Integer),
    sa.column("access_token", sa.Text),
    sa.column("refresh_token", sa.Text),
)


def upgrade() -> None:
    connection = op.get_bind()
    for row in connection.execute(sa.select(subscriptions)).all():
        refresh_token = None
        if row.refresh_token is not None:
            refresh_token = encrypt(row.refresh_token)
        connection.execute(
            subscriptions.update()
            .where(subscriptions.c.id == row.id)
            .values(access_token=encrypt(row.access_token), refresh_token=refresh_token)
        )


def readable_or_none(token: str) -> str | None:
    try:
        return decrypt(token)
    except TokenDecryptionError:
        return None


def downgrade() -> None:
    connection = op.get_bind()
    for row in connection.execute(sa.select(subscriptions)).all():
        access_token = readable_or_none(row.access_token)
        refresh_token = None
        if row.refresh_token is not None:
            refresh_token = readable_or_none(row.refresh_token)
        if access_token is None or (row.refresh_token is not None and refresh_token is None):
            connection.execute(subscriptions.delete().where(subscriptions.c.id == row.id))
        else:
            connection.execute(
                subscriptions.update()
                .where(subscriptions.c.id == row.id)
                .values(access_token=access_token, refresh_token=refresh_token)
            )
