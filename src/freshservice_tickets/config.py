"""Settings, read from environment variables or a .env file."""
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    domain: str
    api_key: str = field(repr=False)
    email_domain: str


def load_settings(env_file=".env"):
    load_dotenv(env_file)
    names = ["FRESHSERVICE_DOMAIN", "FRESHSERVICE_API_KEY", "REQUESTER_EMAIL_DOMAIN"]
    missing = [name for name in names if not os.getenv(name)]
    if missing:
        raise ConfigError(f"Missing settings: {', '.join(missing)}. Add them to {env_file}.")
    return Settings(*(os.environ[name] for name in names))
