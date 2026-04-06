import os
from dotenv import load_dotenv
from config.paths import ENV_FILE
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session


load_dotenv(dotenv_path=ENV_FILE, override=True) #override ensures that any existing environment variables 
                                                 # are overwritten by those in the .env file


class Database:
    _engine = None
    _session = None

    _user = os.getenv("DB_USER")
    _password = os.getenv("DB_PASSWORD")
    _db_name = os.getenv("DB_NAME")
    _db_host = os.getenv("DB_HOST")

    _db_url = f"postgresql+psycopg://{_user}:{_password}@{_db_host}:5432/{_db_name}"

    @classmethod
    def _init_engine(cls):
        if cls._engine is None:
            cls._engine = create_engine(
                cls._db_url,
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