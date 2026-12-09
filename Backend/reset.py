import shutil
from datetime import datetime
from pathlib import Path

from database.connection import DATABASE_PATH, get_connection
from Backend.auth import require_role


# Default application settings restored after a reset.
DEFAULT_SETTINGS = [
    ("business", "My Retail Store"),
    ("email", ""),
    ("phone", ""),
    ("threshold", "10"),
    ("currency", "TND"),
    ("notifications", "1")
]


# Reset all application data while preserving a database backup.
# Parameters: None.
# Returns: The path to the backup database.
def reset_application_data(authenticated_user_id):

    require_role(authenticated_user_id, "admin")

    database_path = Path(DATABASE_PATH)

    # Create a timestamped backup before deleting any data.
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    backup_path = database_path.with_name(
        f"bizpilot_backup_{timestamp}.db"
    )

    if database_path.exists():
        shutil.copy2(database_path, backup_path)
    else:
        raise FileNotFoundError("Database file was not found.")

    # Delete records in an order that respects foreign-key relationships.
    with get_connection() as connection:

        connection.execute("DELETE FROM invoice_items")
        connection.execute("DELETE FROM stock_movements")
        connection.execute("DELETE FROM invoices")
        connection.execute("DELETE FROM products")
        connection.execute("DELETE FROM suppliers")
        connection.execute("DELETE FROM settings")

        # Restart the automatic ID sequences for business records.
        connection.execute("""
            DELETE FROM sqlite_sequence
            WHERE name IN (
                'products',
                'suppliers',
                'invoices',
                'invoice_items',
                'stock_movements'
            )
        """)

        # Restore the default application settings.
        connection.executemany(
            """
            INSERT INTO settings (setting_key, setting_value)
            VALUES (?, ?)
            """,
            DEFAULT_SETTINGS
        )

    return backup_path