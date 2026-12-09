"""
Personal Finance Management System (PFMS)
PostgreSQL schema setup (script 2 of 2)

Purpose:
    Creates the application schema (DB_SCHEMA) in the dev and test
    databases and gives the API role (DB_USER) access to it. Run it after
    setup_database.py has created the roles and databases. All names come
    from .env, so nothing is hardcoded here.

Safe to re-run:
    It only creates what is missing and never drops anything, so running
    it again changes nothing that is already in place.

Steps (repeated for DB_NAME and DB_TEST_NAME):
    1. Load and check the settings in .env.
    2. Connect to the database as the owner role (PFMS_ADMIN_NAME).
    3. Create the schema, owned by the owner role, if it does not exist.
    4. Let the API role use the schema.
    5. Set default privileges, so every table and sequence the owner role
       creates later can be read, inserted into and updated by the API
       role automatically.
    6. Make the schema the default search path for the database.
    7. Report what was done.

Project rule:
    No PFMS table allows rows to be deleted or truncated. The API role is
    therefore never given DELETE or TRUNCATE; master rows are deactivated
    instead.

Not included:
    Tables, constraints, relationships and delete-blocking triggers are
    created later by Alembic migrations.

Security:
    Credentials are read from .env and are never hardcoded or printed.
"""

# read settings from environment variables (loaded from .env)
import os

# sys.exit() to stop the script with a clear error message
import sys

# PostgreSQL driver: connect, run statements, commit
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
    "DB_NAME",
    "DB_TEST_NAME",
    "DB_SCHEMA",
    "PFMS_ADMIN_NAME",
    "PFMS_ADMIN_PASSWORD",
    "DB_USER",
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

    # The test database must never be the real one.
    if os.environ["DB_NAME"] == os.environ["DB_TEST_NAME"]:
        raise ValueError("DB_NAME and DB_TEST_NAME must be different.")

    # The owner role and the application role must be different.
    if os.environ["PFMS_ADMIN_NAME"] == os.environ["DB_USER"]:
        raise ValueError("PFMS_ADMIN_NAME and DB_USER must be different.")

    # The application schema must not be the shared public schema.
    if os.environ["DB_SCHEMA"].strip().lower() == "public":
        raise ValueError("DB_SCHEMA must not be 'public'.")

    # PostgreSQL silently truncates names longer than 63 bytes.
    for name in IDENTIFIER_VARS:
        if len(os.environ[name].encode("utf-8")) > 63:
            raise ValueError(f"{name} exceeds PostgreSQL's 63-byte identifier limit.")

    return port


def connect_as_owner(connection_params, database_name):
    """Connect to the given database as the owner role and return the connection.

    The caller is responsible for closing the connection.
    """
    return psycopg.connect(dbname=database_name, **connection_params)


def setup_schema(conn, database_name, schema, owner, app_user):
    """Create the schema in the connected database and set up access to it.

    All changes are committed together, or none of them are.
    """
    with conn.cursor() as cur:
        # Create the schema, owned by the role that will create the tables.
        cur.execute(
            sql.SQL("CREATE SCHEMA IF NOT EXISTS {} AUTHORIZATION {}").format(
                sql.Identifier(schema), sql.Identifier(owner)
            )
        )

        # The application role may look inside the schema, but not create in it.
        cur.execute(
            sql.SQL("GRANT USAGE ON SCHEMA {} TO {}").format(
                sql.Identifier(schema), sql.Identifier(app_user)
            )
        )

        # Tables the owner creates later (through Alembic) can be read, inserted
        # into and updated by the application role without further grants.
        # DELETE is never granted: no PFMS table allows rows to be deleted.
        cur.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA {} "
                "GRANT SELECT, INSERT, UPDATE ON TABLES TO {}"
            ).format(
                sql.Identifier(owner),
                sql.Identifier(schema),
                sql.Identifier(app_user),
            )
        )

        # The same for the sequences behind auto-numbered ID columns.
        cur.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA {} "
                "GRANT USAGE, SELECT ON SEQUENCES TO {}"
            ).format(
                sql.Identifier(owner),
                sql.Identifier(schema),
                sql.Identifier(app_user),
            )
        )

        # New connections look in the application schema first, so plain table
        # names work.
        cur.execute(
            sql.SQL("ALTER DATABASE {} SET search_path TO {}, public").format(
                sql.Identifier(database_name), sql.Identifier(schema)
            )
        )

    conn.commit()
    print(f"Database '{database_name}': schema '{schema}' is ready.")


def main():
    """Run the setup for the real database and the test database."""
    load_dotenv()
    try:
        port = validate_environment()
    except ValueError as error:
        sys.exit(f"Configuration error: {error}")

    # Log in as the owner role, not the superuser, so it owns what it creates.
    connection_params = {
        "host": os.environ["DB_HOST"],
        "port": port,
        "user": os.environ["PFMS_ADMIN_NAME"],
        "password": os.environ["PFMS_ADMIN_PASSWORD"],
        "connect_timeout": 10,
        "application_name": "PFMS_Schema_Setup",
    }

    schema = os.environ["DB_SCHEMA"]
    owner = os.environ["PFMS_ADMIN_NAME"]
    app_user = os.environ["DB_USER"]
    database_names = [os.environ["DB_NAME"], os.environ["DB_TEST_NAME"]]

    for database_name in database_names:
        try:
            conn = connect_as_owner(connection_params, database_name)
        except psycopg.OperationalError as error:
            sys.exit(f"Could not connect to '{database_name}': {error}")

        try:
            setup_schema(conn, database_name, schema, owner, app_user)
        except psycopg.Error as error:
            sys.exit(f"Database error in '{database_name}': {error}")
        finally:
            conn.close()

    print("Schema setup complete.")


if __name__ == "__main__":
    main()
