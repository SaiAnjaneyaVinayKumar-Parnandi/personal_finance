"""
Personal Finance Management System (PFMS)
PostgreSQL database setup (script 1 of 2)

Purpose:
    Creates the PFMS roles and the two databases (dev and test).
    All names come from .env, so nothing is hardcoded here.

WARNING:
    If any of these roles or databases already exist, this script DROPS
    them and creates fresh ones, so all data in them is permanently
    deleted. Before dropping anything, it lists what exists and asks you
    to type the dev database name (DB_NAME) to confirm.

Steps:
    1. Load and check the settings in .env.
    2. Connect to PostgreSQL as the superuser (DB_ADMIN_NAME).
    3. If anything already exists, list it and ask for confirmation.
    4. Drop the databases (DB_NAME, DB_TEST_NAME), then the roles.
    5. Create the roles PFMS_ADMIN_NAME (owner, used by Alembic) and
       DB_USER (used by the API).
    6. Create the databases DB_NAME and DB_TEST_NAME, owned by
       PFMS_ADMIN_NAME.

Not included:
    The schema (DB_SCHEMA) and the permissions are created by script 2.

Security:
    Credentials are read from .env and are never hardcoded or printed.
"""

# read settings from environment variables (loaded from .env)
import os

# sys.exit() to stop the script with a clear error message
import sys

# PostgreSQL driver: connect and run statements
import psycopg

# load the values in .env into the environment
from dotenv import load_dotenv

# build SQL safely with quoted names (sql.Identifier)
from psycopg import sql

# Settings the script cannot run without. They are checked before connecting,
# so a missing one stops the script with a clear message.
REQUIRED_ENV_VARS = (
    "DB_HOST",
    "DB_PORT",
    "DB_ADMIN_DATABASE",
    "DB_ADMIN_NAME",
    "DB_ADMIN_PASSWORD",
    "DB_NAME",
    "DB_SCHEMA",
    "DB_TEST_NAME",
    "PFMS_ADMIN_NAME",
    "PFMS_ADMIN_PASSWORD",
    "DB_USER",
    "DB_PASSWORD",
)

# Names that become PostgreSQL identifiers, which are limited to 63 bytes.
IDENTIFIER_VARS = (
    "DB_NAME",
    "DB_TEST_NAME",
    "DB_SCHEMA",
    "PFMS_ADMIN_NAME",
    "DB_USER",
)


def validate_environment():
    """Check the settings in .env and return the PostgreSQL port as an integer."""
    # Report every missing or blank setting at once, naming it but never its value.
    missing_vars = [
        name for name in REQUIRED_ENV_VARS if not os.getenv(name, "").strip()
    ]
    if missing_vars:
        raise ValueError(
            "Missing or empty environment variables: " + ", ".join(missing_vars)
        )

    # .env values are always text, so the port must be converted and range-checked.
    try:
        port = int(os.environ["DB_PORT"])
    except ValueError:
        raise ValueError("DB_PORT must be a whole number.") from None
    if not 1 <= port <= 65535:
        raise ValueError("DB_PORT must be between 1 and 65535.")

    # Databases share one namespace, and the test database must never be the real one.
    databases = [
        os.environ["DB_NAME"],
        os.environ["DB_TEST_NAME"],
        os.environ["DB_ADMIN_DATABASE"],
    ]
    if len(set(databases)) != len(databases):
        raise ValueError(
            "DB_NAME, DB_TEST_NAME and DB_ADMIN_DATABASE must all be different."
        )

    # Roles share one namespace, so the three role names must be different.
    roles = [
        os.environ["DB_ADMIN_NAME"],
        os.environ["PFMS_ADMIN_NAME"],
        os.environ["DB_USER"],
    ]
    if len(set(roles)) != len(roles):
        raise ValueError(
            "DB_ADMIN_NAME, PFMS_ADMIN_NAME and DB_USER must all be different."
        )

    # The application schema must not be the shared public schema.
    if os.environ["DB_SCHEMA"].strip().lower() == "public":
        raise ValueError("DB_SCHEMA must not be 'public'.")

    # PostgreSQL silently truncates names longer than 63 bytes.
    for name in IDENTIFIER_VARS:
        if len(os.environ[name].encode("utf-8")) > 63:
            raise ValueError(f"{name} exceeds PostgreSQL's 63-byte identifier limit.")

    return port


def connect_to_postgres_as_superuser(connection_params):
    """Open a PostgreSQL connection in autocommit mode and return it.

    The caller is responsible for closing the connection.
    """
    # Log in as the PostgreSQL superuser, needed to create roles and databases.
    conn = psycopg.connect(**connection_params)

    # CREATE DATABASE fails inside a transaction, so commit each statement at once.
    conn.autocommit = True
    return conn


def find_existing(conn, database_names, role_names):
    """Return a list of (kind, name) for every target database and role that exists."""
    existing = []
    with conn.cursor() as cur:
        for name in database_names:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,))
            if cur.fetchone():
                existing.append(("database", name))
        for name in role_names:
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (name,))
            if cur.fetchone():
                existing.append(("role", name))
    return existing


def confirm_drop(existing, confirm_name):
    """List what will be deleted and return True only if the user types the name."""
    print("The following already exist and will be PERMANENTLY DELETED:")
    for kind, name in existing:
        print(f"  {kind}: {name}")
    answer = input(f"Type '{confirm_name}' to continue, anything else to cancel: ")
    return answer.strip() == confirm_name


def drop_databases(conn, database_names):
    """Drop each database if it exists, disconnecting anyone using it."""
    with conn.cursor() as cur:
        for name in database_names:
            cur.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(
                    sql.Identifier(name)
                )
            )
            print(f"Database '{name}' dropped (if it existed).")


def drop_roles(conn, role_names):
    """Drop each role if it exists. Databases must be dropped first."""
    with conn.cursor() as cur:
        for name in role_names:
            cur.execute(sql.SQL("DROP ROLE IF EXISTS {}").format(sql.Identifier(name)))
            print(f"Role '{name}' dropped (if it existed).")


def create_roles(conn, roles):
    """Create each (name, password) role with login only and no special rights."""
    with conn.cursor() as cur:
        for name, password in roles:
            # psycopg quotes the password safely as a literal (sql.Literal);
            # CREATE ROLE does not accept server-side parameters such as %s.
            cur.execute(
                sql.SQL(
                    "CREATE ROLE {} WITH LOGIN PASSWORD {} "
                    "NOSUPERUSER NOCREATEDB NOCREATEROLE"
                ).format(sql.Identifier(name), sql.Literal(password)),
            )
            print(f"Role '{name}' created.")


def create_databases(conn, database_names, owner):
    """Create each database, owned by the given role."""
    with conn.cursor() as cur:
        for name in database_names:
            cur.execute(
                sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(name), sql.Identifier(owner)
                )
            )
            print(f"Database '{name}' created, owned by '{owner}'.")


def main():
    """Run the setup: check settings, confirm, drop, then create."""
    load_dotenv()
    try:
        port = validate_environment()
    except ValueError as error:
        sys.exit(f"Configuration error: {error}")

    connection_params = {
        "host": os.environ["DB_HOST"],
        "port": port,
        "dbname": os.environ["DB_ADMIN_DATABASE"],
        "user": os.environ["DB_ADMIN_NAME"],
        "password": os.environ["DB_ADMIN_PASSWORD"],
        "connect_timeout": 10,
        "application_name": "PFMS_Database_Setup",
    }

    db_name = os.environ["DB_NAME"]
    database_names = [db_name, os.environ["DB_TEST_NAME"]]
    owner_name = os.environ["PFMS_ADMIN_NAME"]
    roles = [
        (owner_name, os.environ["PFMS_ADMIN_PASSWORD"]),
        (os.environ["DB_USER"], os.environ["DB_PASSWORD"]),
    ]
    role_names = [name for name, _ in roles]

    try:
        conn = connect_to_postgres_as_superuser(connection_params)
    except psycopg.OperationalError as error:
        sys.exit(f"Could not connect to PostgreSQL: {error}")

    try:
        existing = find_existing(conn, database_names, role_names)
        if existing and not confirm_drop(existing, db_name):
            print("Cancelled. Nothing was changed.")
            return
        drop_databases(conn, database_names)
        drop_roles(conn, role_names)
        create_roles(conn, roles)
        create_databases(conn, database_names, owner_name)
        print("Setup complete.")
    except psycopg.Error as error:
        sys.exit(f"Database error: {error}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
