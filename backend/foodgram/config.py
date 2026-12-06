from dotenv import load_dotenv
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings

load_dotenv()


class AppConfig(BaseSettings):
    SECRET_KEY: SecretStr = Field(description="Ключ Django для защиты данных")
    DEBUG: bool = Field(description="Режим отладки Django")
    ALLOWED_HOSTS: str = Field(description="Список разрешённых хостов")

    DB_NAME: str = Field(description="Название базы данных")
    DB_USER: str = Field(description="Имя пользователя для подключения")
    DB_PASSWORD: SecretStr = Field(description="Пароль пользователя")
    DB_HOST: str
    DB_PORT: int

    ADMIN_EMAIL: str = Field(description="Электронная почта администратора")
    ADMIN_USERNAME: str = Field(description="Имя пользователя администратора")
    ADMIN_PASSWORD: SecretStr = Field(description="Пароль администратора")
    ADMIN_FIRST_NAME: str = Field(description="Имя администратора")
    ADMIN_LAST_NAME: str = Field(description="Фамилия администратора")


config = AppConfig()
