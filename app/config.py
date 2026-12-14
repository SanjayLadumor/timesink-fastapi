# from pydantic_settings import BaseSettings, SettingsConfigDict
# from pydantic import SecretStr

# class Settings(BaseSettings):
#     model_config = SettingsConfigDict(
#         env_file=".env",
#         env_file_encoding="utf-8"
#     )
#     database_hostname: str
#     database_port: int
#     database_password: SecretStr
#     database_name: str
#     database_username: str
#     secret_key: SecretStr
#     algorithm: str = "HS256"
#     access_token_expire_minutes: int = 30

# settings = Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    database_url: SecretStr | None = None
    database_hostname: str | None = None
    database_port: int | None = None
    database_password: SecretStr | None = None
    database_name: str | None = None
    database_username: str | None = None
    secret_key: SecretStr
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

settings = Settings()