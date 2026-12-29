from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    echo=False,
    connect_args=settings.connect_args,
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# TiDB relies on the application account's SELECT-only grants.
ANALYTICS_BEGIN_SQL = (
    "START TRANSACTION" if settings.DB_TARGET == "tidb"
    else "START TRANSACTION READ ONLY"
)
