from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv


class SettingsError(ValueError):
	"""Raised when the environment configuration is invalid."""


def _normalize_openai_api_key(value: str) -> str:
	"""Normalize API key by removing accidental whitespace/newlines from copy/paste."""
	return "".join(value.split())


@dataclass(frozen=True)
class OpenAISettings:
	api_key: str


@dataclass(frozen=True)
class DatabaseSettings:
	user: str
	password: str
	name: str
	host: str
	port: int = 5432

	@property
	def url(self) -> str:
		return (
			f"postgresql+psycopg://{self.user}:{self.password}"
			f"@{self.host}:{self.port}/{self.name}"
		)


@dataclass(frozen=True)
class EmailSettings:
	user: str | None
	password: str | None
	agent_emails: tuple[str, ...]

	@property
	def enabled(self) -> bool:
		return bool(self.user and self.password and self.agent_emails)


@dataclass(frozen=True)
class AppSettings:
	openai: OpenAISettings
	database: DatabaseSettings
	email: EmailSettings


def _get_required_env(name: str) -> str:
	"""Return a required environment variable with surrounding whitespace removed."""
	value = os.getenv(name)
	if value is None or not value.strip():
		raise SettingsError(f"Missing required environment variable: {name}")
	return value.strip()


def _get_optional_env(name: str, default: str | None = None) -> str | None:
	"""Return an optional environment variable, or the default when empty."""
	value = os.getenv(name)
	if value is None:
		return default
	value = value.strip()
	return value or default


def _get_csv_env(name: str) -> tuple[str, ...]:
	"""Parse a comma-separated environment variable into a tuple of values."""
	value = _get_optional_env(name, "")
	if not value:
		return ()
	return tuple(item.strip() for item in value.split(",") if item.strip())


def build_settings() -> AppSettings:
	"""Build validated application settings from environment variables."""
	api_key = _normalize_openai_api_key(_get_required_env("OPENAI_API_KEY"))
	if not api_key:
		raise SettingsError("Missing required environment variable: OPENAI_API_KEY")

	return AppSettings(
		openai=OpenAISettings(
			api_key=api_key,
		),
		database=DatabaseSettings(
			user=_get_required_env("DB_USER"),
			password=_get_required_env("DB_PASSWORD"),
			name=_get_required_env("DB_NAME"),
			host=_get_required_env("DB_HOST"),
			port=int(_get_optional_env("DB_PORT", "5432") or "5432"),
		),
		email=EmailSettings(
			user=_get_optional_env("EMAIL_USER"),
			password=_get_optional_env("EMAIL_PASS"),
			agent_emails=_get_csv_env("AGENT_EMAILS"),
		),
	)


@lru_cache(maxsize=1)
def load_settings() -> AppSettings:
	"""Load .env, then build and cache the application settings."""

	load_dotenv(override=True)
	settings = build_settings()

	# Keep process env normalized for libraries that read OPENAI_API_KEY directly.
	os.environ["OPENAI_API_KEY"] = settings.openai.api_key
	return settings
