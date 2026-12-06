import os
from threading import Lock
from time import monotonic, sleep
from pathlib import Path

import certifi
import mysql.connector
from mysql.connector import Error
from mysql.connector.errors import PoolError
from mysql.connector.pooling import MySQLConnectionPool
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "fraudshield_db"),
    "charset": "utf8mb4",
    "connection_timeout": int(os.getenv("DB_CONNECTION_TIMEOUT", "10"))
}


# Optional TLS configuration for remote MySQL.
ssl_ca = os.getenv("DB_SSL_CA", "").strip()

if ssl_ca:
    DB_CONFIG["ssl_ca"] = ssl_ca
elif os.getenv("DB_SSL_VERIFY_CERT", "false").lower() == "true":
    DB_CONFIG["ssl_ca"] = certifi.where()


DB_CONFIG["ssl_verify_cert"] = (
    os.getenv("DB_SSL_VERIFY_CERT", "false").lower() == "true"
)

DB_CONFIG["ssl_verify_identity"] = (
    os.getenv("DB_SSL_VERIFY_IDENTITY", "false").lower() == "true"
)


_connection_pool = None
_pool_lock = Lock()


def get_db_connection():
    global _connection_pool

    try:
        if _connection_pool is None:
            with _pool_lock:
                if _connection_pool is None:
                    _connection_pool = MySQLConnectionPool(
                        pool_name="fraudshield_pool",
                        pool_size=3,
                        pool_reset_session=True,
                        **DB_CONFIG
                    )

        deadline = monotonic() + 5.0

        while True:
            try:
                return _connection_pool.get_connection()

            except PoolError:
                remaining = deadline - monotonic()

                if remaining <= 0:
                    raise

                sleep(min(0.05, remaining))

    except Error as error:
        raise RuntimeError(
            f"MySQL connection failed: {error}"
        ) from error


def test_database_connection():

    connection = None
    cursor = None

    try:

        print("Connecting to FraudShield database...\n")

        connection = get_db_connection()

        cursor = connection.cursor()

        cursor.execute("SELECT DATABASE()")
        database_name = cursor.fetchone()[0]

        cursor.execute("SELECT VERSION()")
        database_version = cursor.fetchone()[0]

        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()

        print(f"Database: {database_name}")
        print(f"MySQL Version: {database_version}")
        print(f"Host: {DB_CONFIG['host']}")
        print(f"Port: {DB_CONFIG['port']}")
        print(f"Existing Tables: {len(tables)}")

        print(
            "\nFraudShield AI connected to MySQL successfully!"
        )

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


if __name__ == "__main__":
    test_database_connection()
    