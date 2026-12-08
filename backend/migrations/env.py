from alembic import context

from app.config import get_settings
from app.database.session import database_engine
from app.models.owner import metadata

engine = database_engine(get_settings())

if context.is_offline_mode():
    context.configure(
        dialect_name="postgresql", target_metadata=metadata, literal_binds=True
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=metadata)
        with context.begin_transaction():
            connection.exec_driver_sql("SELECT pg_advisory_xact_lock(1095521349)")
            context.run_migrations()
    engine.dispose()

