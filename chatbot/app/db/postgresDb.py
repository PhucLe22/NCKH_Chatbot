import os
import psycopg2
from ..config.settings import Settings

def get_pg_connection():
    """Return a new PostgreSQL connection to the main system DB."""
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL not set in environment")
    
    # Remove query parameters like ?schema=public if they cause issues with psycopg2
    cleaned_url = db_url.split('?')[0]
    return psycopg2.connect(cleaned_url)
