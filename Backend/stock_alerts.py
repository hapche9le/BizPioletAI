
from database.connection import get_connection
from Backend.settings import get_settings
from Backend.email_service import send_email


def check_and_send_low_stock_alerts():

    settings = get_settings()

    if not settings["notifications"]:
        return {
            "sent": 0,
            "skipped": 0,
            "errors": []
        }

    recipient = settings["notification_email"].strip()

    if not recipient:
        return {
            "sent": 0,
            "skipped": 0,
            "errors": [
                "No notification recipient email is configured."
            ]
        }

    interval = settings["low_stock_email_interval_hours"]

    sent = 0
    skipped = 0
    errors = []

    with get_connection() as connection:

        low_stock_products = connection.execute(
            """
            SELECT id, product_code, name, quantity, minimum_stock
            FROM products
            WHERE quantity <= minimum_stock
            ORDER BY name
            """
        ).fetchall()

        low_stock_ids = [
            product["id"]
            for product in low_stock_products
        ]

        # Remove alert history for products that recovered.
        if low_stock_ids:

            placeholders = ",".join(
                "?" for _ in low_stock_ids
            )

            connection.execute(
                f"""
                DELETE FROM low_stock_alerts
                WHERE product_id NOT IN ({placeholders})
                """,
                low_stock_ids
            )

        else:

            connection.execute(
                "DELETE FROM low_stock_alerts"
            )

        for product in low_stock_products:

            previous_alert = connection.execute(
                """
                SELECT last_alerted_at
                FROM low_stock_alerts
                WHERE product_id = ?
                """,
                (product["id"],)
            ).fetchone()

            if previous_alert:

                # Skip this product if its previous alert is
                # still within the configured reminder interval.
                recent_alert = connection.execute(
                    """
                    SELECT product_id
                    FROM low_stock_alerts
                    WHERE product_id = ?
                    AND datetime(last_alerted_at) >
                        datetime('now', ?)
                    """,
                    (
                        product["id"],
                        f"-{interval} hours"
                    )
                ).fetchone()

                if recent_alert:
                    skipped += 1
                    continue

            subject = (
                f"BizPilot AI - Low Stock Alert: {product['name']}"
            )

            body = (
                "BizPilot AI detected a low-stock product.\n\n"
                f"Product: {product['name']}\n"
                f"Product Code: {product['product_code']}\n"
                f"Current Quantity: {product['quantity']}\n"
                f"Minimum Stock: {product['minimum_stock']}\n\n"
                "Please review your inventory and consider "
                "restocking this product.\n\n"
                "This is an automatic notification from BizPilot AI."
            )

            try:

                send_email(
                    recipient,
                    subject,
                    body
                )

                # Insert the first alert or update its timestamp
                # when a reminder is successfully sent.
                connection.execute(
                    """
                    INSERT INTO low_stock_alerts (
                        product_id,
                        last_alerted_at
                    )
                    VALUES (?, CURRENT_TIMESTAMP)
                    ON CONFLICT(product_id) DO UPDATE
                    SET last_alerted_at = CURRENT_TIMESTAMP
                    """,
                    (product["id"],)
                )

                sent += 1

            except Exception as error:

                errors.append(
                    f"{product['name']}: {error}"
                )

    return {
        "sent": sent,
        "skipped": skipped,
        "errors": errors
    }
