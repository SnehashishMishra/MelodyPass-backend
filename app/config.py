import os
from dotenv import load_dotenv

load_dotenv()

class Config:

    SECRET_KEY = os.environ.get("SECRET_KEY")

    MONGO_URI = os.environ.get("MONGO_URI")

    DB_NAME = os.environ.get("DB_NAME")

    FRONTEND_URL = os.environ.get("FRONTEND_URL")

