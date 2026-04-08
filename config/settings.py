from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv


class SettingsError(ValueError):
	"""Raised when the environment configuration is invalid."""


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
	"""Read a required environment variable.

	This avoids:
	- repetitive os.getenv("...") calls spread across multiple modules
	- duplicated validation for required keys such as OPENAI_API_KEY or DB_HOST
	- late runtime failures when a missing value is only used much later
	"""
	value = os.getenv(name)
	if value is None or not value.strip():
		raise SettingsError(f"Missing required environment variable: {name}")
	return value.strip()


def _get_optional_env(name: str, default: str | None = None) -> str | None:
	"""Read and normalize an optional environment variable.

	This avoids:
	- repeated if os.getenv(...) else default logic across multiple files
	- manual checks for empty or whitespace-only strings
	- inconsistent handling of optional values between modules
	"""
	value = os.getenv(name)
	if value is None:
		return default
	value = value.strip()
	return value or default


def _get_csv_env(name: str) -> tuple[str, ...]:
	"""Read a CSV environment variable and return a normalized tuple.

	This avoids:
	- manual parsing of comma-separated lists such as AGENT_EMAILS
	- duplicated split(",") and strip() logic in business helpers
	- keeping empty items or invalid whitespace entries in configuration
	"""
	value = _get_optional_env(name, "")
	if not value:
		return ()
	return tuple(item.strip() for item in value.split(",") if item.strip())


def build_settings() -> AppSettings:
	"""Build the AppSettings object from environment variables.

	This avoids:
	- direct environment access from application modules
	- scattered configuration logic without a shared structure
	- hidden dependencies, because components can now receive a clear settings object

	Important:
	- os.getenv() is intentionally used only here.
	- required values are validated immediately.
	- optional values are normalized into a consistent form.
	"""

	return AppSettings(
		openai=OpenAISettings(
			api_key=_get_required_env("OPENAI_API_KEY"),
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
	"""Load .env once, then build and cache the application settings.

	This avoids:
	- multiple load_dotenv() calls across different modules
	- import-time side effects where configuration is loaded just because a file is imported
	- rebuilding the same settings object repeatedly during execution

	This should be the only public function used by entrypoints,
	such as app.py or standalone scripts.
	"""

	load_dotenv(override=True)
	return build_settings()
