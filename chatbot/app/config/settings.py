import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
load_dotenv(os.path.join(BASE_DIR, ".env"))

class Settings:
    DEBUG: bool = os.getenv("DEBUG", "false").lower() in {"1", "true", "yes"}
