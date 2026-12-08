from sqlalchemy import URL, MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import Settings


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={"pk": "pk_%(table_name)s"})


def database_engine(settings: Settings):
    return create_engine(
        URL.create(
            "postgresql+psycopg",
            username=settings.postgres_user,
            password=settings.postgres_password.get_secret_value(),
            host="db",
            database=settings.postgres_db,
        ),
        connect_args={"connect_timeout": 2, "options": "-c timezone=UTC"},
        pool_pre_ping=True,
    )

