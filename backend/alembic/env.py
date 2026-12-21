from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool, text

# Builds the connection address from separate parts, so special characters
# in the password are handled safely.
from sqlalchemy.engine import URL

# Settings, so the connection details are read from .env and never typed in by hand.
from app.core.config import get_settings

# Parent class of every table; it puts the table in the application schema.
from app.database.base import Base

# Every model must be imported here, so autogenerate can see its table.
from app.models.account.account import Account  # noqa: F401
from app.models.budget.budget import Budget  # noqa: F401
from app.models.category.category import Category  # noqa: F401
from app.models.insurance.insurance import Insurance # noqa: F401
from app.models.merchant.merchant import Merchant  # noqa: F401
from app.models.payment_mode.payment_mode import PaymentMode  # noqa: F401
from app.models.sub_category.sub_category import SubCategory  # noqa: F401

# Get the settings once, so the connection details come from .env.
SETTINGS = get_settings()

# Alembic connects as the owner role, because only the owner can create tables.
CONN_URL = URL.create(
    drivername="postgresql+psycopg",
    username=SETTINGS.pfms_admin_name,
    password=SETTINGS.pfms_admin_password.get_secret_value(),
    host=SETTINGS.db_host,
    port=SETTINGS.db_port,
    database=SETTINGS.db_name,
)

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Give Alembic the owner's address. The password stays in .env, not in alembic.ini;
# % is doubled because ConfigParser treats a single % as a variable.
config.set_main_option(
    "sqlalchemy.url", CONN_URL.render_as_string(hide_password=False).replace("%", "%%")
)

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def include_name(name, type_, parent_names) -> bool:
    """Tell autogenerate which database objects to compare with the models.

    Only the application schema (DB_SCHEMA) is compared, and Alembic's own
    alembic_version table is skipped, so autogenerate does not suggest
    dropping or changing objects that are not part of the models.
    """
    if type_ == "schema":
        return name == SETTINGS.db_schema

    if type_ == "table":
        return name != "alembic_version"

    return True


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
        include_name=include_name,
        version_table_schema=SETTINGS.db_schema,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        # pf_admin's search_path starts with the finance schema, which makes
        # finance the default schema. Alembic then reports finance tables with
        # no schema name, include_name skips them, and autogenerate thinks the
        # tables are missing. Make public the default for this connection only,
        # so finance is reported by name and matches the models.
        connection.execute(text("SET search_path TO public"))
        connection.commit()
        connection.dialect.default_schema_name = "public"
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_schemas=True,
            include_name=include_name,
            version_table_schema=SETTINGS.db_schema,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
