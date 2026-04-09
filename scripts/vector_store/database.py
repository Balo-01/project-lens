import os
from dotenv import load_dotenv
from config.paths import ENV_FILE
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session


load_dotenv(dotenv_path=ENV_FILE)


class Database:
    _engine = None
    _session = None

    @classmethod
    def _build_db_url(cls):
        user = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")
        db_name = os.getenv("DB_NAME")
        db_host = os.getenv("DB_HOST")

        return f"postgresql+psycopg://{user}:{password}@{db_host}:5432/{db_name}"

    @classmethod
    def _init_engine(cls) -> None:
        if cls._engine is None:
            cls._engine = create_engine(
                cls._build_db_url(),
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10,
                future=True
            )
            cls._session = sessionmaker(bind=cls._engine, autoflush=False, autocommit=False)

    @classmethod
    def get_session(cls) -> Session:
        if cls._engine is None:
            cls._init_engine()
        return cls._session()
