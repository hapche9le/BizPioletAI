
from database.connection import get_connection
from Backend.auth import require_role
from datetime import date
from math import isfinite


# Validate product information and convert it to the required data types.
def validate_product_data(
    name,
    category,
    quantity,
    minimum_stock,
    purchase_price,
    selling_price
):

    name = str(name).strip()
    category = str(category).strip()

    if not name:
        raise ValueError("Product name is required.")

    if not category:
        raise ValueError("Product category is required.")

    try:
        quantity = int(quantity)
        minimum_stock = int(minimum_stock)
        purchase_price = float(purchase_price)
        selling_price = float(selling_price)

    except (TypeError, ValueError):
        raise ValueError(
            "Stock and prices must contain valid numbers."
        )

    if quantity < 0 or minimum_stock < 0:
        raise ValueError("Stock values cannot be negative.")

    if (
        not isfinite(purchase_price)
        or not isfinite(selling_price)
        or purchase_price < 0
        or selling_price < 0
    ):
        raise ValueError(
            "Prices must be valid non-negative numbers."
        )

    return (
        name,
        category,
        quantity,
        minimum_stock,
        purchase_price,
        selling_price
    )


# Generate the next product code.
def _next_product_code(connection):

    next_id = connection.execute(
        """
        SELECT COALESCE(
            (
                SELECT seq
                FROM sqlite_sequence
                WHERE name = 'products'
            ),
            0
        ) + 1
        """
    ).fetchone()[0]

    return f"P{next_id:03d}"


# Generate the next stock movement code.
def _next_movement_code(connection):

    next_id = connection.execute(
        """
        SELECT COALESCE(
            (
                SELECT seq
                FROM sqlite_sequence
                WHERE name = 'stock_movements'
            ),
            0
        ) + 1
        """
    ).fetchone()[0]

    return f"M{next_id:03d}"


# Retrieve all products from the database.
def get_all_products():

    with get_connection() as connection:

        products = connection.execute(
            """
            SELECT
                id,
                product_code,
                name,
                category,
                quantity,
                minimum_stock,
                purchase_price,
                selling_price
            FROM products
            ORDER BY id
            """
        ).fetchall()

    return [dict(product) for product in products]


# Add a new product after validating its information.
def add_product(
    name,
    category,
    quantity,
    minimum_stock,
    purchase_price,
    selling_price,
    authenticated_user_id
):

    require_role(
        authenticated_user_id,
        ("employee", "manager", "admin")
    )

    values = validate_product_data(
        name,
        category,
        quantity,
        minimum_stock,
        purchase_price,
        selling_price
    )

    with get_connection() as connection:

        product_code = _next_product_code(connection)

        cursor = connection.execute(
            """
            INSERT INTO products (
                product_code,
                name,
                category,
                quantity,
                minimum_stock,
                purchase_price,
                selling_price
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (product_code, *values)
        )

        return cursor.lastrowid


# Update an existing product and record stock changes.
def update_product(
    product_id,
    name,
    category,
    quantity,
    minimum_stock,
    purchase_price,
    selling_price,
    authenticated_user_id
):

    require_role(
        authenticated_user_id,
        ("employee", "manager", "admin")
    )

    values = validate_product_data(
        name,
        category,
        quantity,
        minimum_stock,
        purchase_price,
        selling_price
    )

    with get_connection() as connection:

        old_product = connection.execute(
            """
            SELECT quantity
            FROM products
            WHERE id = ?
            """,
            (product_id,)
        ).fetchone()

        if old_product is None:
            raise ValueError("Product was not found.")

        old_quantity = old_product["quantity"]
        new_quantity = values[2]

        connection.execute(
            """
            UPDATE products
            SET
                name = ?,
                category = ?,
                quantity = ?,
                minimum_stock = ?,
                purchase_price = ?,
                selling_price = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (*values, product_id)
        )

        if new_quantity != old_quantity:

            movement_type = (
                "Incoming"
                if new_quantity > old_quantity
                else "Outgoing"
            )

            movement_quantity = abs(
                new_quantity - old_quantity
            )

            movement_code = _next_movement_code(connection)

            connection.execute(
                """
                INSERT INTO stock_movements (
                    movement_code,
                    product_id,
                    movement_type,
                    quantity,
                    movement_date,
                    source,
                    notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    movement_code,
                    product_id,
                    movement_type,
                    movement_quantity,
                    date.today().isoformat(),
                    "Product Edit",
                    (
                        f"Stock changed from {old_quantity} "
                        f"to {new_quantity}"
                    )
                )
            )


# Delete a product from the database.
def delete_product(product_id, authenticated_user_id):

    require_role(
        authenticated_user_id,
        ("employee", "manager", "admin")
    )

    with get_connection() as connection:

        cursor = connection.execute(
            """
            DELETE FROM products
            WHERE id = ?
            """,
            (product_id,)
        )

        if cursor.rowcount == 0:
            raise ValueError("Product was not found.")
