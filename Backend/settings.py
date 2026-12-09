
from database.connection import get_connection
from Backend.auth import require_role


# Default values used when a setting is missing from the database.
DEFAULT_SETTINGS = {
    "business": "My Retail Store",
    "email": "",
    "notification_email": "",
    "phone": "",
    "threshold": 10,
    "currency": "TND",
    "notifications": True,
    "low_stock_email_interval_hours": 24.0
}


# Reminder intervals are stored in hours.
# Fractional values allow minute-based reminders.
LOW_STOCK_EMAIL_INTERVALS = [
    1 / 60,    # 1 minute
    5 / 60,    # 5 minutes
    10 / 60,   # 10 minutes
    15 / 60,   # 15 minutes
    30 / 60,   # 30 minutes
    1,         # 1 hour
    2,
    3,
    6,
    12,
    24,
    48,
    72,
    168        # 7 days
]


def get_settings():

    with get_connection() as connection:

        rows = connection.execute(
            "SELECT setting_key, setting_value FROM settings"
        ).fetchall()

        admin = connection.execute(
            """
            SELECT email
            FROM users
            WHERE role = 'admin' AND is_active = 1
            ORDER BY id
            LIMIT 1
            """
        ).fetchone()

    values = DEFAULT_SETTINGS.copy()

    for row in rows:

        key = row["setting_key"]
        value = row["setting_value"]

        if key == "threshold":
            values[key] = int(value)

        elif key == "notifications":
            values[key] = value == "1"

        elif key == "low_stock_email_interval_hours":

            try:
                interval = float(value)

                if any(
                    abs(interval - allowed) < 0.000001
                    for allowed in LOW_STOCK_EMAIL_INTERVALS
                ):
                    values[key] = interval

            except (TypeError, ValueError):
                pass

        elif key in values:
            values[key] = value

    if not values["notification_email"] and admin:
        values["notification_email"] = admin["email"]

    return values


def save_settings(values, authenticated_user_id):

    require_role(authenticated_user_id, "admin")

    required = (
        "business",
        "email",
        "notification_email",
        "phone",
        "threshold",
        "currency",
        "notifications"
    )

    if any(key not in values for key in required):
        raise ValueError("One or more settings are missing.")

    business = str(values["business"]).strip()

    notification_email = str(
        values["notification_email"]
    ).strip()

    if not business:
        raise ValueError("Business name cannot be empty.")

    if notification_email and (
        "@" not in notification_email
        or "." not in notification_email.split("@")[-1]
    ):
        raise ValueError("Enter a valid notification email address.")

    try:
        threshold = int(values["threshold"])
    except (TypeError, ValueError):
        raise ValueError("Stock threshold must be a whole number.")

    if threshold < 1:
        raise ValueError("Stock threshold must be at least 1.")

    try:
        interval = float(
            values.get(
                "low_stock_email_interval_hours",
                DEFAULT_SETTINGS["low_stock_email_interval_hours"]
            )
        )
    except (TypeError, ValueError):
        raise ValueError("Invalid low-stock email interval.")

    if not any(
        abs(interval - allowed) < 0.000001
        for allowed in LOW_STOCK_EMAIL_INTERVALS
    ):
        raise ValueError("Choose a valid low-stock email interval.")

    cleaned = {
        "business": business,
        "email": str(values["email"]).strip(),
        "notification_email": notification_email,
        "phone": str(values["phone"]).strip(),
        "threshold": str(threshold),
        "currency": str(values["currency"]).strip(),
        "notifications": "1" if values["notifications"] else "0",
        "low_stock_email_interval_hours": str(interval)
    }

    with get_connection() as connection:

        for key, value in cleaned.items():

            connection.execute(
                """
                INSERT INTO settings (setting_key, setting_value)
                VALUES (?, ?)
                ON CONFLICT(setting_key) DO UPDATE
                SET setting_value = excluded.setting_value
                """,
                (key, value)
            )
