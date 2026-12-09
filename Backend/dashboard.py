
from database.connection import get_connection


# Retrieve the summary information displayed on the dashboard.
# Parameters: None.
# Returns: Dashboard statistics, recent invoices, and low-stock products.
def get_dashboard_data():
    with get_connection() as connection:

        total_products = connection.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        low_stock = connection.execute(
            """SELECT COUNT(*) FROM products
               WHERE quantity <= minimum_stock"""
        ).fetchone()[0]

        total_suppliers = connection.execute(
            "SELECT COUNT(*) FROM suppliers"
        ).fetchone()[0]

        pending_invoices = connection.execute(
            """SELECT COUNT(*) FROM invoices
               WHERE status = 'Pending Review'"""
        ).fetchone()[0]

        recent_invoices = connection.execute(
            """SELECT invoice_code, supplier_name, invoice_date, status
               FROM invoices ORDER BY id DESC LIMIT 5"""
        ).fetchall()

        low_stock_products = connection.execute(
            """SELECT name, quantity, minimum_stock
               FROM products
               WHERE quantity <= minimum_stock
               ORDER BY quantity ASC, name ASC LIMIT 10"""
        ).fetchall()

    return {
        "total_products": total_products,
        "low_stock": low_stock,
        "total_suppliers": total_suppliers,
        "pending_invoices": pending_invoices,
        "recent_invoices": [list(row) for row in recent_invoices],
        "low_stock_products": [list(row) for row in low_stock_products]
    }
