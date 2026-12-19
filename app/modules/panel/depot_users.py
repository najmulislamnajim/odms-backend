"""Auto-create a panel login for every depot. Username = depot_code."""
from psycopg2.extras import execute_values

from app.core.security import hash_password 

def create_missing_depot_users(cur, initial_password:str) -> int:
    """Create a panel user, depot link and credential for each active depot that has none.
    
    Safe to run many times: depots that already have a user are skipped.
    Takes a cursor and never commits, so the caller owns the transaction.
    Returns how many users were created.
    """
    #Find the role by its flag, not its name (admins may rename it)
    cur.execute("SELECT role_code FROM rdl_role WHERE is_depot AND active")
    row = cur.fetchone()
    if row is None:
        raise RuntimeError("No active depot role is found. Run `alembic upgrade head` first.")
    role_code = row[0]
    
    # Only depots that don't have a user yet
    cur.execute(
        """
        SELECT d.depot_code, d.depot_name, d.mobile_no, d.email
        FROM rdl_depot_list d
        WHERE d.active
          AND NOT EXISTS (SELECT 1 FROM rdl_panel_user u WHERE u.username = d.depot_code)
        """
    )
    depots = cur.fetchall()
    if not depots:
        return 0 
    
    # created_by stays NULL: the system made these, not a person 
    created = execute_values(
        cur,
        "INSERT INTO rdl_panel_user (username, name, mobile_no, email, role_code) VALUES %s "
        "ON CONFLICT (username) DO NOTHING RETURNING id, username",
        [(code, name, mobile, email, role_code) for code, name, mobile, email in depots],
        fetch=True,
    )
    if not created:
        return 0 
    
    # username == depot_code, so (id, username) is exactly (user_id, depot_code)
    execute_values(
        cur,
        "INSERT INTO rdl_panel_user_depot (user_id, depot_code) VALUES %s",
        created,
    )
    # Hash once per user: each hash gets its own random salt
    execute_values(
        cur,
        "INSERT INTO rdl_panel_credential (user_id, password_hash, must_reset) VALUES %s",
        [(user_id, hash_password(initial_password), True) for user_id, _ in created],
    )
    return len(created)