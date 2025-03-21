from pydantic_settings import BaseSettings

class DBSettings(BaseSettings):
    host: str
    port: int = 5432
    user: str
    password: str
    name: str  

    class Config:
        env_prefix = "DB_"
        env_file = ".env"
        env_file_encoding = "utf-8"

    def get_database_url(self):
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"