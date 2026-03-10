import os
import secrets

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", secrets.token_hex(32))
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRY_HOURS = 24
    DATABASE_URL = os.environ.get("DATABASE_URL", "restaurant.db")
    DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
    ITEMS_PER_PAGE = 10

config = Config()
