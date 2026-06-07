# Database connection utilities for the chatbot

"""Simple SQLite helper used by the DB check endpoint.

The database file defaults to ``chatbot.db`` in the project root, but can be
overridden with the ``DB_PATH`` environment variable (read via ``Settings``).
"""

import os
import sqlite3
from ..config.settings import Settings

# Resolve the database file location. ``BASE_DIR`` is the repo root.
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_DB = os.path.join(BASE_DIR, "chatbot.db")
DB_PATH = os.getenv("DB_PATH", DEFAULT_DB)

def get_connection():
    """Return a new SQLite connection.

    The caller is responsible for closing the connection.
    """
    return sqlite3.connect(DB_PATH)
