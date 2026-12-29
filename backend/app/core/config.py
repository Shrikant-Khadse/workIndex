from pathlib import Path
from typing import Literal

import certifi
from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    APP_NAME: str = "WorkIndex"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DB_TARGET: Literal["local", "tidb"] = "local"
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_NAME: str = "fresherhire_db"
    DB_USER: str
    DB_PASSWORD: SecretStr

    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8", case_sensitive=True,
        extra="ignore", hide_input_in_errors=True,
    )

    @model_validator(mode="after")
    def validate_target(self):
        if not self.DB_PASSWORD.get_secret_value():
            raise ValueError("DB_PASSWORD is required")
        if self.DB_TARGET == "local":
            if self.DB_HOST.lower() not in {"localhost", "127.0.0.1", "::1"}:
                raise ValueError("Local mode supports loopback hosts only")
        else:
            if not self.DB_HOST.lower().endswith(".tidbcloud.com") or self.DB_PORT != 4000:
                raise ValueError("Use the public TiDB Cloud hostname and port 4000")
            if not self.DB_USER.endswith(".workindex_app"):
                raise ValueError("Use the prefixed workindex_app account")
        return self

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="mysql+pymysql", username=self.DB_USER,
            password=self.DB_PASSWORD.get_secret_value(), host=self.DB_HOST,
            port=self.DB_PORT, database=self.DB_NAME, query={"charset": "utf8mb4"},
        )

    @property
    def connect_args(self) -> dict:
        args = {"connect_timeout": 10}
        if self.DB_TARGET == "tidb":
            args.update(ssl_ca=certifi.where(), ssl_verify_cert=True,
                        ssl_verify_identity=True)
        return args


settings = Settings()
