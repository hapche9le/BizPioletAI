
from datetime import date
from math import isfinite

from database.connection import get_connection
from Backend.auth import require_role


def get_all_invoices(authenticated_user_id):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                id,
                invoice_code,
                supplier_id,
                supplier_name,
                supplier_invoice_number,
                invoice_date,
                total_amount,
                status,
                pdf_path
            FROM invoices
            ORDER BY id DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def get_invoice(invoice_id, authenticated_user_id):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )

    with get_connection() as connection:

        row = connection.execute(
            """
            SELECT *
            FROM invoices
            WHERE id = ?
            """,
            (invoice_id,)
        ).fetchone()

    return dict(row) if row else None


def get_invoice_items(invoice_id, authenticated_user_id):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                id,
                invoice_id,
                product_id,
                product_name,
                quantity,
                unit_price,
                line_total
            FROM invoice_items
            WHERE invoice_id = ?
            ORDER BY id
            """,
            (invoice_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def _next_invoice_code(connection):

    next_id = connection.execute(
        """
        SELECT COALESCE(
            (
                SELECT seq
                FROM sqlite_sequence
                WHERE name = 'invoices'
            ),
            0
        ) + 1
        """
    ).fetchone()[0]

    return f"INV{next_id:03d}"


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


def _next_supplier_code(connection):

    next_id = connection.execute(
        """
        SELECT COALESCE(
            (
                SELECT seq
                FROM sqlite_sequence
                WHERE name = 'suppliers'
            ),
            0
        ) + 1
        """
    ).fetchone()[0]

    return f"S{next_id:03d}"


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


def _find_supplier(connection, supplier_name):

    return connection.execute(
        """
        SELECT id, name
        FROM suppliers
        WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))
        LIMIT 1
        """,
        (supplier_name,)
    ).fetchone()


def _find_product(connection, product_name):

    return connection.execute(
        """
        SELECT id, name
        FROM products
        WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))
        LIMIT 1
        """,
        (product_name,)
    ).fetchone()


def create_invoice_draft(
    pdf_path,
    supplier_name="To be reviewed",
    invoice_date=None,
    supplier_invoice_number="",
    authenticated_user_id=None
):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )

    supplier_name = (
        str(supplier_name).strip() or "To be reviewed"
    )

    invoice_date = invoice_date or date.today().isoformat()

    supplier_invoice_number = str(
        supplier_invoice_number or ""
    ).strip()

    with get_connection() as connection:

        invoice_code = _next_invoice_code(connection)

        cursor = connection.execute(
            """
            INSERT INTO invoices (
                invoice_code,
                supplier_name,
                supplier_invoice_number,
                invoice_date,
                total_amount,
                status,
                pdf_path
            )
            VALUES (?, ?, ?, ?, 0, 'Pending Review', ?)
            """,
            (
                invoice_code,
                supplier_name,
                supplier_invoice_number,
                invoice_date,
                str(pdf_path)
            )
        )

        return cursor.lastrowid


def save_invoice_review(
    invoice_id,
    supplier_name,
    invoice_date,
    items,
    supplier_invoice_number="",
    authenticated_user_id=None
):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )

    supplier_name = str(supplier_name).strip()

    supplier_invoice_number = str(
        supplier_invoice_number or ""
    ).strip()

    if not supplier_name:
        raise ValueError("Supplier name is required.")

    if not invoice_date:
        raise ValueError("Invoice date is required.")

    cleaned_items = []
    total_amount = 0.0

    with get_connection() as connection:

        invoice = connection.execute(
            """
            SELECT status
            FROM invoices
            WHERE id = ?
            """,
            (invoice_id,)
        ).fetchone()

        if invoice is None:
            raise ValueError("Invoice was not found.")

        if invoice["status"] != "Pending Review":
            raise ValueError(
                "Only pending invoices can be edited."
            )

        # Match an existing supplier if one is registered.
        supplier = _find_supplier(
            connection,
            supplier_name
        )

        supplier_id = (
            supplier["id"] if supplier else None
        )

        for item in items:

            product_name = str(
                item.get("product_name", "")
            ).strip()

            if not product_name:
                continue

            try:
                quantity = int(item.get("quantity", 0))

                unit_price = float(
                    str(
                        item.get("unit_price", 0)
                    ).replace(",", ".")
                )

            except (TypeError, ValueError):
                raise ValueError(
                    "Item quantity and price must be valid numbers."
                )

            if quantity <= 0:
                raise ValueError(
                    "Item quantities must be greater than zero."
                )

            if (
                not isfinite(unit_price)
                or unit_price < 0
            ):
                raise ValueError(
                    "Item prices must be valid non-negative numbers."
                )

            # Link existing products, but allow new products.
            product = _find_product(
                connection,
                product_name
            )

            product_id = (
                product["id"] if product else None
            )

            saved_product_name = (
                product["name"] if product else product_name
            )

            line_total = round(
                quantity * unit_price,
                3
            )

            total_amount += line_total

            cleaned_items.append((
                product_id,
                saved_product_name,
                quantity,
                unit_price,
                line_total
            ))

        if not cleaned_items:
            raise ValueError(
                "Add at least one valid product to the invoice."
            )

        connection.execute(
            """
            DELETE FROM invoice_items
            WHERE invoice_id = ?
            """,
            (invoice_id,)
        )

        for (
            product_id,
            product_name,
            quantity,
            unit_price,
            line_total
        ) in cleaned_items:

            connection.execute(
                """
                INSERT INTO invoice_items (
                    invoice_id,
                    product_id,
                    product_name,
                    quantity,
                    unit_price,
                    line_total
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    invoice_id,
                    product_id,
                    product_name,
                    quantity,
                    unit_price,
                    line_total
                )
            )

        connection.execute(
            """
            UPDATE invoices
            SET
                supplier_id = ?,
                supplier_name = ?,
                supplier_invoice_number = ?,
                invoice_date = ?,
                total_amount = ?
            WHERE id = ?
            """,
            (
                supplier_id,
                supplier_name,
                supplier_invoice_number,
                invoice_date,
                round(total_amount, 3),
                invoice_id
            )
        )

    return round(total_amount, 3)


def _create_supplier_if_missing(
    connection,
    supplier_name
):

    supplier = _find_supplier(
        connection,
        supplier_name
    )

    if supplier:
        return supplier["id"]

    supplier_code = _next_supplier_code(connection)

    cursor = connection.execute(
        """
        INSERT INTO suppliers (
            supplier_code,
            name,
            phone,
            email,
            location
        )
        VALUES (?, ?, '', '', '')
        """,
        (
            supplier_code,
            supplier_name
        )
    )

    return cursor.lastrowid


def _create_product_from_invoice(
    connection,
    product_name,
    purchase_price
):

    product = _find_product(
        connection,
        product_name
    )

    if product:
        return product["id"]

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
        VALUES (?, ?, ?, 0, 0, ?, 0)
        """,
        (
            product_code,
            product_name,
            "Uncategorized",
            purchase_price
        )
    )

    return cursor.lastrowid


def confirm_invoice(invoice_id, authenticated_user_id):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )

    with get_connection() as connection:

        invoice = connection.execute(
            """
            SELECT *
            FROM invoices
            WHERE id = ?
            """,
            (invoice_id,)
        ).fetchone()

        if invoice is None:
            raise ValueError("Invoice was not found.")

        if invoice["status"] != "Pending Review":
            raise ValueError(
                "Only pending invoices can be confirmed."
            )

        items = connection.execute(
            """
            SELECT *
            FROM invoice_items
            WHERE invoice_id = ?
            ORDER BY id
            """,
            (invoice_id,)
        ).fetchall()

        if not items:
            raise ValueError(
                "Review the invoice and add at least one product before confirming."
            )

        supplier_name = str(
            invoice["supplier_name"] or ""
        ).strip()

        if (
            not supplier_name
            or supplier_name.lower() == "to be reviewed"
        ):
            raise ValueError(
                "Please enter a valid supplier name before confirming."
            )

        # Create or find the supplier.
        supplier_id = _create_supplier_if_missing(
            connection,
            supplier_name
        )

        # Process each invoice product.
        for item in items:

            product_name = str(
                item["product_name"]
            ).strip()

            quantity = int(item["quantity"])
            unit_price = float(item["unit_price"])

            if not product_name:
                raise ValueError(
                    "An invoice item has no product name."
                )

            if quantity <= 0:
                raise ValueError(
                    f"Invalid quantity for '{product_name}'."
                )

            if (
                not isfinite(unit_price)
                or unit_price < 0
            ):
                raise ValueError(
                    f"Invalid price for '{product_name}'."
                )

            # Use an existing product or create a new one.
            product_id = _create_product_from_invoice(
                connection,
                product_name,
                unit_price
            )

            # Link the invoice item to the inventory product.
            connection.execute(
                """
                UPDATE invoice_items
                SET product_id = ?
                WHERE id = ?
                """,
                (
                    product_id,
                    item["id"]
                )
            )

            # Add the invoice quantity to existing stock.
            connection.execute(
                """
                UPDATE products
                SET
                    quantity = quantity + ?,
                    purchase_price = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    quantity,
                    unit_price,
                    product_id
                )
            )

            movement_code = _next_movement_code(
                connection
            )

            connection.execute(
                """
                INSERT INTO stock_movements (
                    movement_code,
                    product_id,
                    movement_type,
                    quantity,
                    movement_date,
                    source,
                    invoice_id,
                    notes
                )
                VALUES (?, ?, 'Incoming', ?, ?, ?, ?, ?)
                """,
                (
                    movement_code,
                    product_id,
                    quantity,
                    date.today().isoformat(),
                    "Supplier Invoice",
                    invoice_id,
                    f"Confirmed invoice item: {product_name}"
                )
            )

        # Link the supplier and mark the invoice confirmed.
        connection.execute(
            """
            UPDATE invoices
            SET
                supplier_id = ?,
                status = 'Confirmed',
                confirmed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                supplier_id,
                invoice_id
            )
        )


def reject_invoice(invoice_id, authenticated_user_id):

    require_role(
        authenticated_user_id,
        ("manager", "admin")
    )

    with get_connection() as connection:

        cursor = connection.execute(
            """
            UPDATE invoices
            SET status = 'Rejected'
            WHERE id = ?
              AND status = 'Pending Review'
            """,
            (invoice_id,)
        )

        if cursor.rowcount == 0:
            raise ValueError(
                "Invoice was not found or is no longer pending review."
            )
