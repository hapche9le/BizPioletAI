
"""Inventory analytics and data-driven restocking recommendations."""

from datetime import date, timedelta
from math import ceil

from database.connection import get_connection


def get_inventory_analytics(days=30, target_cover_days=30):
    """Return demand analysis, inventory statistics and reorder suggestions."""

    days = max(7, min(int(days), 365))
    target_cover_days = max(7, min(int(target_cover_days), 90))
    start_date = (date.today() - timedelta(days=days - 1)).isoformat()

    with get_connection() as connection:

        # Calculate outgoing demand for every product.
        products = connection.execute(
            """
            SELECT
                p.id,
                p.product_code,
                p.name,
                p.category,
                p.quantity,
                p.minimum_stock,
                p.purchase_price,
                p.selling_price,
                COALESCE(
                    SUM(
                        CASE
                            WHEN m.movement_type = 'Outgoing'
                             AND date(m.movement_date) >= date(?)
                            THEN m.quantity
                            ELSE 0
                        END
                    ), 0
                ) AS units_out
            FROM products AS p
            LEFT JOIN stock_movements AS m
                ON m.product_id = p.id
            GROUP BY p.id
            ORDER BY units_out DESC, p.name COLLATE NOCASE
            """,
            (start_date,)
        ).fetchall()

        # Daily outgoing stock for the demand chart.
        daily_rows = connection.execute(
            """
            SELECT
                date(movement_date) AS movement_day,
                SUM(quantity) AS units_out
            FROM stock_movements
            WHERE movement_type = 'Outgoing'
              AND date(movement_date) >= date(?)
            GROUP BY date(movement_date)
            ORDER BY movement_day
            """,
            (start_date,)
        ).fetchall()

        # Inventory distribution by category.
        category_rows = connection.execute(
            """
            SELECT
                category,
                SUM(quantity) AS units_in_stock,
                SUM(quantity * purchase_price) AS inventory_cost
            FROM products
            GROUP BY category
            ORDER BY inventory_cost DESC, category
            """
        ).fetchall()

        # Supplier activity from confirmed invoices.
        supplier_rows = connection.execute(
            """
            SELECT
                supplier_name,
                COUNT(*) AS confirmed_invoices,
                SUM(total_amount) AS purchase_total
            FROM invoices
            WHERE status = 'Confirmed'
            GROUP BY supplier_name
            ORDER BY confirmed_invoices DESC, purchase_total DESC
            LIMIT 5
            """
        ).fetchall()

        # Main inventory totals.
        totals = connection.execute(
            """
            SELECT
                COUNT(*) AS total_products,
                SUM(
                    CASE
                        WHEN quantity <= minimum_stock
                        THEN 1
                        ELSE 0
                    END
                ) AS low_stock,
                COALESCE(
                    SUM(quantity * purchase_price), 0
                ) AS inventory_value,
                COALESCE(SUM(quantity), 0) AS units_in_stock
            FROM products
            """
        ).fetchone()

    product_rows = [dict(row) for row in products]
    recommendations = []

    for product in product_rows:

        units_out = int(product["units_out"] or 0)
        current_stock = int(product["quantity"] or 0)
        minimum_stock = int(product["minimum_stock"] or 0)

        average_daily_demand = units_out / days

        if units_out > 0:

            # Minimum stock acts as a safety buffer.
            target_stock = minimum_stock + ceil(
                average_daily_demand * target_cover_days
            )

            reorder_quantity = max(
                0,
                target_stock - current_stock
            )

            reason = (
                f"Based on {units_out} outgoing units over "
                f"{days} days "
                f"({average_daily_demand:.2f} units/day)."
            )

        elif current_stock <= minimum_stock:

            # Fallback when there is no demand history.
            reorder_quantity = max(
                0,
                (minimum_stock * 2) - current_stock
            )

            reason = (
                "No outgoing demand history. Fallback: "
                "restore stock to twice the minimum level."
            )

        else:

            reorder_quantity = 0

            reason = (
                "No outgoing demand recorded in this period."
            )

        if reorder_quantity > 0:

            recommendations.append({
                "product_id": product["id"],
                "product_code": product["product_code"],
                "product_name": product["name"],
                "current_stock": current_stock,
                "minimum_stock": minimum_stock,
                "units_out": units_out,
                "average_daily_demand": round(
                    average_daily_demand, 2
                ),
                "recommended_order": reorder_quantity,
                "reason": reason
            })

    # Put products already at or below minimum stock first.
    recommendations.sort(
        key=lambda item: (
            item["current_stock"] > item["minimum_stock"],
            -item["recommended_order"],
            item["product_name"].lower()
        )
    )

    return {
        "period_days": days,

        "totals": dict(totals),

        "top_products": [
            row for row in product_rows
            if row["units_out"] > 0
        ][:5],

        "slow_products": sorted(
            product_rows,
            key=lambda row: (
                row["units_out"],
                row["name"].lower()
            )
        )[:5],

        "recommendations": recommendations,

        "daily_demand": [
            dict(row) for row in daily_rows
        ],

        "category_stock": [
            dict(row) for row in category_rows
        ],

        "top_suppliers": [
            dict(row) for row in supplier_rows
        ],

        "has_demand_history": any(
            row["units_out"] > 0
            for row in product_rows
        )
    }
