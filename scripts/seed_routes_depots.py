import csv

import psycopg2
from psycopg2.extras import execute_values

from app.core.config import settings
from app.modules.panel.depot_users import create_missing_depot_users


def seed():
    """Load depots and routes from the data/CSVs and create a panel login for each depot."""
    conn = psycopg2.connect(settings.sync_database_url.replace("+psycopg2", ""))
    conn.autocommit = False

    try:
        with conn.cursor() as cur:
            # --- 1. Depots first: routes point to them (parent before child) ---
            with open("data/unique_depots.csv", newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                depots = [(r["depot_code"], r["depot_name"], True) for r in reader]
                

            execute_values(
                cur,
                "INSERT INTO rdl_depot_list (depot_code, depot_name, active) VALUES %s "
                "ON CONFLICT (depot_code) DO NOTHING",
                depots,
            )
            print(f"Depot: {len(depots)} rows processed")

            # --- 2. Then routes (child: depot_code is a foreign key) ---
            # rdl_route_list needs depot_code, but unique_routes.csv has no depot,
            # so build a route -> depot map from the full route-wise depot CSV
            route_depot = {}
            with open("data/rdl_route_wise_depot.csv", newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    route_depot[r["route_code"]] = r["depot_code"]

            with open("data/unique_routes.csv", newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                routes = []
                for r in reader:
                    code = r["route_code"]
                    routes.append((code, r["route_name"], route_depot.get(code), True))

            execute_values(
                cur,
                "INSERT INTO rdl_route_list (route_code, route_name, depot_code, active) VALUES %s "
                "ON CONFLICT (route_code) DO NOTHING",
                routes,
            )
            print(f"Route: {len(routes)} rows processed")
            
            # --- 3. A panel login for every depot, in the same transaction as the depots ---
            created = create_missing_depot_users(cur, settings.DEPOT_INITIAL_PASSWORD)
            print(f"Depot users: {created} created")

        conn.commit()
        print("Seed complete!")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    seed()