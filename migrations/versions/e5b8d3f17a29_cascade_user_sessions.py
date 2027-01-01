"""delete sessions together with their user

Revision ID: e5b8d3f17a29
Revises: c7a1e4b92063
Create Date: 2026-12-31 12:00:00

"""

from typing import Sequence, Union

from alembic import op

revision: str = "e5b8d3f17a29"
down_revision: Union[str, Sequence[str], None] = "c7a1e4b92063"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

FOREIGN_KEY = "refresh_token_user_email_fkey"


def _replace_foreign_key(ondelete: str | None) -> None:
    op.drop_constraint(FOREIGN_KEY, "refresh_token", type_="foreignkey")
    op.create_foreign_key(
        FOREIGN_KEY,
        "refresh_token",
        "users",
        ["user_email"],
        ["email"],
        ondelete=ondelete,
    )


def upgrade() -> None:
    _replace_foreign_key("CASCADE")
    op.create_index(
        op.f("ix_refresh_token_user_email"),
        "refresh_token",
        ["user_email"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_refresh_token_user_email"), table_name="refresh_token")
    _replace_foreign_key(None)
