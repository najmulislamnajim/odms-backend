"""Panel permission and depot rules, tested on plain objects (no database)."""
from types import SimpleNamespace

from app.modules.panel.access import DepotScope, get_permissions, has_permission
from app.modules.panel.permissions import Permission


def _user(is_system=False, all_depot_access=False, permissions=()):
    """A stand-in for RdlPanelUser with only the fields the rules read."""
    role = SimpleNamespace(
        is_system=is_system,
        all_depot_access=all_depot_access,
        permissions=[SimpleNamespace(permission_code=code) for code in permissions],
    )
    return SimpleNamespace(id=1, role=role)


def test_system_role_has_every_permission():
    assert get_permissions(_user(is_system=True)) == {p.value for p in Permission}


def test_role_gets_only_granted_permissions():
    depot_user = _user(permissions=["delivery.view", "day_close.submit"])
    assert has_permission(depot_user, Permission.DAY_CLOSE_SUBMIT)
    assert not has_permission(depot_user, Permission.DA_MANAGE)


def test_depot_scope_limits_to_assigned_depots():
    scope = DepotScope(all_depots=False, depot_codes=frozenset({"RD05"}))
    assert scope.allows("RD05")
    assert not scope.allows("RD06")


def test_all_depot_scope_allows_any_depot():
    assert DepotScope(all_depots=True, depot_codes=frozenset()).allows("RD99")