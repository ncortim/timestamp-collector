import os
import sqlite3
from datetime import datetime, timezone
from dotenv import load_dotenv


def job() -> None:

    # Load environment variables from .env file
    load_dotenv()

    # Read database path/name from .env
    DB_NAME = os.getenv("DB_NAME")
    DB_PATH = os.getenv("DB_PATH")

    if not DB_NAME:
        raise ValueError("DB_NAME is not set in the .env file")
    if not DB_PATH:
        raise ValueError("DATABASE_PATH is not set in the .env file")

    # Connect to the SQLite database
    conn = sqlite3.connect(os.path.join(DB_PATH, DB_NAME))
    cursor = conn.cursor()

    # Create the table if it doesn't already exist
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS timestamps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL
    )
    """)

    # Get the current server date/time in UTC
    current_timestamp = datetime.now(timezone.utc).isoformat()

    # Insert the timestamp into the table
    cursor.execute(
        """
    INSERT INTO timestamps (timestamp)
    VALUES (?)
    """,
        (current_timestamp,),
    )

    # Commit changes and close connection
    conn.commit()
    conn.close()

    print(f"Inserted timestamp: {current_timestamp}")


if __name__ == "__main__":
    job()
