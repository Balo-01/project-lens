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
	"""Citeste o variabila obligatorie din environment.

	Ce elimina:
	- apelurile repetitive os.getenv("...") raspandite in module diferite
	- validarile duplicate pentru chei obligatorii precum OPENAI_API_KEY sau DB_HOST
	- erorile tarzii aparute in runtime cand o valoare lipseste dar este folosita mult mai jos
	"""
	value = os.getenv(name)
	if value is None or not value.strip():
		raise SettingsError(f"Missing required environment variable: {name}")
	return value.strip()


def _get_optional_env(name: str, default: str | None = None) -> str | None:
	"""Citeste o variabila optionala si o normalizeaza.

	Ce elimina:
	- logica repetata de tipul if os.getenv(...) else default in mai multe fisiere
	- verificari manuale pentru stringuri goale sau spatii
	- diferente de comportament intre module care trateaza altfel valorile optionale
	"""
	value = os.getenv(name)
	if value is None:
		return default
	value = value.strip()
	return value or default


def _get_csv_env(name: str) -> tuple[str, ...]:
	"""Citeste o variabila CSV si o transforma intr-un tuple curat.

	Ce elimina:
	- parsarea manuala a listelor separate prin virgula, cum este AGENT_EMAILS
	- cod duplicat cu split(",") si strip() in helper-ele de business
	- riscul de a pastra elemente goale sau spatii invalide in configuratie
	"""
	value = _get_optional_env(name, "")
	if not value:
		return ()
	return tuple(item.strip() for item in value.split(",") if item.strip())


def build_settings() -> AppSettings:
	"""Construieste obiectul AppSettings din environment.

	Ce elimina:
	- accesul direct la environment din modulele aplicatiei
	- raspandirea configuratiei in locuri multiple fara o structura comuna
	- dependentele ascunse, pentru ca de aici incolo componentele pot primi un obiect clar de configurare

	Important:
	- os.getenv() este folosit intentionat doar aici.
	- valorile obligatorii sunt validate imediat.
	- valorile optionale sunt normalizate intr-o forma consistenta.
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
	"""Incarca .env o singura data, apoi construieste si memoreaza configuratia.

	Ce elimina:
	- apelurile multiple load_dotenv() din diverse module
	- side effects la import time, cand configuratia era citita automat doar pentru ca un fisier era importat
	- reconstructia repetata a aceleiasi configuratii in timpul executiei

	Aceasta ar trebui sa fie singura functie publica folosita de entrypoint-uri,
	precum app.py sau scripturile standalone.
	"""

	load_dotenv(override=True)
	return build_settings()
