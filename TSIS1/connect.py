import psycopg2
from config import load_config


def connect():
    """Establish and return a database connection."""
    try:
        config = load_config()
        conn = psycopg2.connect(**config)
        return conn
    except Exception as error:
        print("Could not connect to PostgreSQL database:", error)
        return None


get_connection = connect


if __name__ == "__main__":
    conn = connect()
    if conn:
        print("Successfully connected to the PostgreSQL database.")
        conn.close()
