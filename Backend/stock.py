
from datetime import date

from database.connection import get_connection
from Backend.auth import require_role


# Retrieve all stock movements and include the related product names.
# Parameters: None.
# Returns: A list of stock movement dictionaries.
def get_all_movements():
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT m.id, m.movement_code, m.product_id, p.name AS product_name,
                      m.movement_type, m.quantity, m.movement_date,
                      m.source, m.invoice_id, m.notes
               FROM stock_movements AS m
               JOIN products AS p ON p.id = m.product_id
               ORDER BY m.id DESC"""
        ).fetchall()

    return [dict(row) for row in rows]


# Generate the next stock movement code.
# Parameters: An active database connection.
# Returns: The next movement code.
def _next_movement_code(connection):
    next_id = connection.execute(
        """SELECT COALESCE(
               (SELECT seq FROM sqlite_sequence WHERE name = 'stock_movements'), 0
           ) + 1"""
    ).fetchone()[0]

    return f"M{next_id:03d}"


# Add a stock movement and update the related product quantity.
# Parameters: Product ID, movement type, quantity, date, source, and notes.
# Returns: The ID of the newly created stock movement.
def add_stock_movement(product_id, movement_type, quantity,
                       movement_date=None, source="Manual Adjustment",
                       notes="", authenticated_user_id=None):

    require_role(
        authenticated_user_id,
        ("employee", "manager", "admin")
    )

    movement_type = str(movement_type).strip()
    source = str(source).strip() or "Manual Adjustment"
    notes = str(notes).strip()

    if movement_type not in ("Incoming", "Outgoing"):
        raise ValueError("Movement type must be Incoming or Outgoing.")

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        raise ValueError("Quantity must be a whole number.")

    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    movement_date = movement_date or date.today().isoformat()

    with get_connection() as connection:

        # Get the product's current quantity.
        product = connection.execute(
            "SELECT quantity FROM products WHERE id = ?", (product_id,)
        ).fetchone()

        if product is None:
            raise ValueError("Product was not found.")

        current_quantity = product["quantity"]

        # Prevent outgoing stock from exceeding the available quantity.
        if movement_type == "Outgoing" and quantity > current_quantity:
            raise ValueError(
                f"Insufficient stock. Available quantity: {current_quantity}."
            )

        # Calculate the product's new quantity.
        new_quantity = (
            current_quantity + quantity
            if movement_type == "Incoming"
            else current_quantity - quantity
        )

        # Update the product quantity.
        connection.execute(
            """UPDATE products
               SET quantity = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (new_quantity, product_id)
        )

        movement_code = _next_movement_code(connection)

        # Save the stock movement in the history.
        cursor = connection.execute(
            """INSERT INTO stock_movements
               (movement_code, product_id, movement_type, quantity,
                movement_date, source, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (movement_code, product_id, movement_type, quantity,
             movement_date, source, notes)
        )

        return cursor.lastrowid
