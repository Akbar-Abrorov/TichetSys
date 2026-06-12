from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    travelpayouts_token: str = ""
    duffel_api_key: str = ""
    rapidapi_key: str = ""

    class Config:
        env_file = ".env"


settings = Settings()
