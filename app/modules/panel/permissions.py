from enum import StrEnum


class Permission(StrEnum):
    """Actions a panel role can be allowed to do.

    The code is the source of truth: an endpoint checks one of these. Which role
    has which permission is data in rdl_role_permission, set from the panel.
    Add a member here when a new panel feature needs its own permission.
    """

    ROLES_MANAGE = "roles.manage"              # create roles, tick their permissions
    PANEL_USERS_MANAGE = "panel_users.manage"  # create panel users, assign depots
    DA_MANAGE = "da.manage"                    # edit DAs, lock/unlock, reset password
    DEPOT_MANAGE = "depot.manage"              # edit depot info
    DELIVERY_VIEW = "delivery.view"            # delivery and collection reports
    DAY_CLOSE_SUBMIT = "day_close.submit"      # depot end-of-day close
    NOTICE_MANAGE = "notice.manage"
    EMAIL_MANAGE = "email.manage"
    SYNC_RUN = "sync.run"                      # trigger SAP sync, see sync failures