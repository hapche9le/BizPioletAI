
from contextlib import contextmanager
from pathlib import Path
import sqlite3


PROJECT_FOLDER = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_FOLDER / "bizpilot.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


@contextmanager
def get_connection():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def migrate_user_table(connection):
    """
    Update older user tables to match the current application.
    Existing account information is preserved.
    """

    columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(users)"
        ).fetchall()
    }

    # Support older databases using the column name.
    if "name" in columns and "full_name" not in columns:

        connection.execute(
            "ALTER TABLE users RENAME COLUMN name TO full_name"
        )

        columns.remove("name")
        columns.add("full_name")

    # Add updated_at if it does not exist.
    if "updated_at" not in columns:

        connection.execute(
            """
            ALTER TABLE users
            ADD COLUMN updated_at TEXT
            """
        )

        connection.execute(
            """
            UPDATE users
            SET updated_at = CURRENT_TIMESTAMP
            WHERE updated_at IS NULL
            """
        )

    # Read the existing users table definition.
    table_info = connection.execute(
        """
        SELECT sql
        FROM sqlite_master
        WHERE type = 'table'
        AND name = 'users'
        """
    ).fetchone()

    if not table_info:
        return

    old_definition = table_info["sql"] or ""

    # Rebuild only if the existing CHECK constraint does not allow
    # the employee role.
    if "'employee'" not in old_definition:

        connection.execute(
            """
            CREATE TABLE users_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK (role IN ('admin', 'manager', 'employee')),
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Copy existing accounts.
        # Old "user" roles become "employee".
        connection.execute(
            """
            INSERT INTO users_new (
                id,
                full_name,
                email,
                password_hash,
                password_salt,
                role,
                is_active,
                created_at,
                updated_at
            )
            SELECT
                id,
                full_name,
                email,
                password_hash,
                password_salt,
                CASE
                    WHEN role = 'user' THEN 'employee'
                    ELSE role
                END,
                is_active,
                created_at,
                updated_at
            FROM users
            """
        )

        # Replace the old table.
        connection.execute("DROP TABLE users")

        connection.execute(
            "ALTER TABLE users_new RENAME TO users"
        )

    # Recreate indexes.
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_users_email
        ON users(email)
        """
    )

    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_users_role
        ON users(role)
        """
    )


def migrate_invoice_table(connection):

    columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(invoices)"
        ).fetchall()
    }

    if "supplier_invoice_number" not in columns:

        connection.execute(
            """
            ALTER TABLE invoices
            ADD COLUMN supplier_invoice_number TEXT
            """
        )


def migrate_notification_table(connection):

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS low_stock_alerts (
            product_id INTEGER PRIMARY KEY,
            last_alerted_at TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id)
                REFERENCES products(id)
                ON DELETE CASCADE
        )
        """
    )


def initialize_database():

    PROJECT_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    schema = SCHEMA_PATH.read_text(
        encoding="utf-8"
    )

    with get_connection() as connection:

        connection.executescript(schema)

        migrate_user_table(connection)
        migrate_invoice_table(connection)
        migrate_notification_table(connection)
