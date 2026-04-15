from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from config.settings import DatabaseSettings

class Database:
    _engine = None
    _session = None
    _settings: DatabaseSettings | None = None

    @classmethod
    def configure(cls, settings: DatabaseSettings) -> None:
        cls._settings = settings
        cls._engine = None
        cls._session = None

    @classmethod
    def _init_engine(cls) -> None:
        if cls._settings is None:
            raise RuntimeError("Database settings must be configured before use")

        if cls._engine is None:
            cls._engine = create_engine(
                cls._settings.url,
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
