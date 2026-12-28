
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.core.config import settings


# ==========================================
# SQLALCHEMY DATABASE ENGINE
# ==========================================

engine = create_engine(
    settings.database_url,

    pool_pre_ping=True,
    pool_recycle=1800,

    pool_size=5,
    max_overflow=10,
    pool_timeout=30,

    echo=False,

    connect_args={
        "connect_timeout": 10
    }
)


# ==========================================
# DATABASE SESSION FACTORY
# ==========================================

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False
)


# ==========================================
# BASE MODEL
# ==========================================

class Base(DeclarativeBase):
    pass


# ==========================================
# DATABASE SESSION DEPENDENCY
# ==========================================

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()
