"""Create the first system admin. Run once per environment, after `alembic upgrade head`.
    uv run python -m scripts.create_system_admin <username> "<full name>"
"""
import argparse, getpass, psycopg2
from app.core.config import settings 
from app.core.security import hash_password 

MIN_PASSWORD_LENGTH = 8

def ask_password() -> str:
    """Read the password without echoing it, so it never lands in shell history or logs."""
    while True:
        password = getpass.getpass("Password: ")
        if len(password) < MIN_PASSWORD_LENGTH:
            print(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
            continue 
        if password != getpass.getpass("Confirm Password: "):
            print("Password do not match.")
            continue
        return password
    
def create_system_admin(username: str, name: str, password: str) -> None:
    conn = psycopg2.connect(settings.sync_database_url.replace("+psycopg2", ""))
    try:
        # One transaction: a user without a credential must never be left behind
        with conn, conn.cursor() as cur:
            # Find the role by its flag, not its name 
            cur.execute("SELECT role_code FROM rdl_role WHERE is_system AND active LIMIT 1")
            row = cur.fetchone()
            if row is None:
                raise SystemExit("No system role found. Run `alembic upgrade head` first.")
            role_code = row[0]
            
            cur.execute("SELECT 1 FROM rdl_panel_user WHERE username = %s", (username,))
            if cur.fetchone():
                raise SystemExit(f"User '{username}' already exists. Nothing changed.")
            
            cur.execute(
                "INSERT INTO rdl_panel_user (username, name, role_code) "
                "VALUES (%s, %s, %s) RETURNING id",
                (username, name, role_code),
            )
            user_id = cur.fetchone()[0]
            
            # They chose this password themselves, so no forced reset on first login
            cur.execute(
                "INSERT INTO rdl_panel_credential (user_id, password_hash, must_reset) "
                "VALUES (%s, %s, false)",
                (user_id, hash_password(password)),
            )
        print(f"System admin '{username}' created.")
    finally:
        conn.close()
        
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create the first system admin.")
    parser.add_argument("username")
    parser.add_argument("name")
    args = parser.parse_args()
    create_system_admin(args.username, args.name, ask_password())