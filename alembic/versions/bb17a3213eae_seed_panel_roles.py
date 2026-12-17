"""seed panel roles

Revision ID: bb17a3213eae
Revises: 55417cb5b113
Create Date: 2026-12-17 10:05:39.378843

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bb17a3213eae'
down_revision: Union[str, Sequence[str], None] = '55417cb5b113'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Frozen copy of just the columns this migration writes. Never import models in a migration
role_table = sa.table(
    "rdl_role",
    sa.column("role_code", sa.String),
    sa.column("role_name", sa.String),
    sa.column("all_depot_access", sa.Boolean),
    sa.column("is_system", sa.Boolean),
)

# (code, name, all_depot_access, is_system)
ROLES = [
    ("system-admin", "System Admin", True, True),
    ("super-admin", "Super Admin", True, False),
    ("admin", "Admin", True, False),
]

def upgrade() -> None:
    op.bulk_insert(
        role_table,
        [
            {"role_code": code, "role_name": name, "all_depot_access": all_depots, "is_system": system}
            for code, name, all_depots, system in ROLES
        ],
    )


def downgrade() -> None:
    # Delete only the rows this migration added, not roles added later by hand
    codes = [code for code, *_ in ROLES]
    op.execute(role_table.delete().where(role_table.c.role_code.in_(codes)))
