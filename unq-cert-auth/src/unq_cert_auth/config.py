from pydantic import Field
from pydantic_settings import BaseSettings


class AuthSettings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8010

    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_db: str = ""
    mysql_user: str = ""
    mysql_password: str = ""

    auth_secret: str = Field(default="change-me-in-production")

    model_config = {"env_prefix": "UNQ_MICROSITE_AUTH_", "env_file": ".env", "env_file_encoding": "utf-8"}
