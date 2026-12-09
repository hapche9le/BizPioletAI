
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidgetItem,
    QScrollArea
)

from Backend.dashboard import get_dashboard_data
from Backend.analytics import get_inventory_analytics

from components.cards import create_stat_card
from components.tables import create_data_table


try:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg

    MATPLOTLIB_AVAILABLE = True

except ImportError:

    MATPLOTLIB_AVAILABLE = False


def create_dashboard_page():

    page = QWidget()

    # Scroll area keeps the expanded dashboard usable.
    outer_layout = QVBoxLayout(page)
    outer_layout.setContentsMargins(0, 0, 0, 0)

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QScrollArea.Shape.NoFrame)

    outer_layout.addWidget(scroll)

    content = QWidget()

    page_layout = QVBoxLayout(content)
    page_layout.setContentsMargins(30, 25, 30, 30)
    page_layout.setSpacing(18)

    scroll.setWidget(content)

    # ========================================================
    # DASHBOARD HEADER
    # ========================================================

    header = QHBoxLayout()

    heading_layout = QVBoxLayout()

    title = QLabel("Dashboard")

    title.setStyleSheet(
        "font-size: 28px; font-weight: bold; color: #17243A;"
    )

    subtitle = QLabel(
        "Business overview, product demand and restocking recommendations."
    )

    subtitle.setStyleSheet(
        "font-size: 14px; color: #7A8699;"
    )

    heading_layout.addWidget(title)
    heading_layout.addWidget(subtitle)

    header.addLayout(heading_layout)
    header.addStretch()

    refresh_button = QPushButton("Refresh Dashboard")

    header.addWidget(refresh_button)

    page_layout.addLayout(header)

    # ========================================================
    # STATISTICS CARDS
    # ========================================================

    stats_layout = QGridLayout()
    stats_layout.setSpacing(15)

    page_layout.addLayout(stats_layout)

    # ========================================================
    # CHARTS
    # ========================================================

    charts_title = QLabel("Inventory Visual Reports")

    charts_title.setStyleSheet(
        "font-size: 19px; font-weight: bold; color: #17243A;"
    )

    page_layout.addWidget(charts_title)

    if MATPLOTLIB_AVAILABLE:

        figure = Figure(
            figsize=(11, 4),
            tight_layout=True
        )

        canvas = FigureCanvasQTAgg(figure)
        canvas.setMinimumHeight(300)

        page_layout.addWidget(canvas)

    else:

        figure = None
        canvas = None

        chart_message = QLabel(
            "Matplotlib is not installed. "
            "Run: pip install matplotlib"
        )

        chart_message.setStyleSheet(
            "color: #7A8699; padding: 12px;"
        )

        page_layout.addWidget(chart_message)

    # ========================================================
    # RESTOCKING RECOMMENDATIONS
    # ========================================================

    recommendations_title = QLabel(
        "Automatic Restocking Suggestions"
    )

    recommendations_title.setStyleSheet(
        "font-size: 19px; font-weight: bold; color: #17243A;"
    )

    page_layout.addWidget(recommendations_title)

    recommendations_table = create_data_table(
        [
            "Product",
            "Current Stock",
            "Minimum",
            "30-Day Demand",
            "Suggested Order"
        ],
        []
    )

    recommendations_table.setMinimumHeight(170)

    page_layout.addWidget(recommendations_table)

    # ========================================================
    # RECENT INVOICES AND LOW STOCK
    # ========================================================

    lower_layout = QHBoxLayout()

    recent_layout = QVBoxLayout()
    low_stock_layout = QVBoxLayout()

    recent_title = QLabel("Recent Invoices")
    low_stock_title = QLabel("Low Stock Products")

    for label in (recent_title, low_stock_title):

        label.setStyleSheet(
            "font-size: 17px; font-weight: bold; color: #17243A;"
        )

    recent_table = create_data_table(
        ["Invoice", "Supplier", "Date", "Status"],
        []
    )

    low_stock_table = create_data_table(
        ["Product", "Stock", "Minimum"],
        []
    )

    recent_layout.addWidget(recent_title)
    recent_layout.addWidget(recent_table)

    low_stock_layout.addWidget(low_stock_title)
    low_stock_layout.addWidget(low_stock_table)

    lower_layout.addLayout(recent_layout, 3)
    lower_layout.addLayout(low_stock_layout, 2)

    page_layout.addLayout(lower_layout)

    # ========================================================
    # POPULAR PRODUCTS AND SUPPLIERS
    # ========================================================

    analysis_layout = QHBoxLayout()

    popular_layout = QVBoxLayout()
    supplier_layout = QVBoxLayout()

    popular_title = QLabel("Most Popular Products")
    supplier_title = QLabel("Top Suppliers")

    for label in (popular_title, supplier_title):

        label.setStyleSheet(
            "font-size: 17px; font-weight: bold; color: #17243A;"
        )

    popular_table = create_data_table(
        ["Product", "Category", "Units Out"],
        []
    )

    supplier_table = create_data_table(
        ["Supplier", "Invoices", "Purchase Total"],
        []
    )

    popular_layout.addWidget(popular_title)
    popular_layout.addWidget(popular_table)

    supplier_layout.addWidget(supplier_title)
    supplier_layout.addWidget(supplier_table)

    analysis_layout.addLayout(popular_layout, 1)
    analysis_layout.addLayout(supplier_layout, 1)

    page_layout.addLayout(analysis_layout)

    # ========================================================
    # INFORMATION NOTE
    # ========================================================

    note = QLabel(
        "Demand is calculated from recorded Outgoing stock movements. "
        "Restocking quantities are estimates and do not create purchase orders."
    )

    note.setWordWrap(True)

    note.setStyleSheet(
        "font-size: 11px; color: #7A8699; padding-top: 5px;"
    )

    page_layout.addWidget(note)

    # ========================================================
    # TABLE HELPER
    # ========================================================

    def fill_table(table, rows):

        table.setRowCount(0)

        for values in rows:

            row = table.rowCount()
            table.insertRow(row)

            for column, value in enumerate(values):

                table.setItem(
                    row,
                    column,
                    QTableWidgetItem(str(value))
                )

    # ========================================================
    # DASHBOARD REFRESH
    # ========================================================

    def refresh_dashboard():

        data = get_dashboard_data()

        analytics = get_inventory_analytics(
            days=30,
            target_cover_days=30
        )

        totals = analytics["totals"]

        # ----------------------------------------------------
        # Refresh statistic cards
        # ----------------------------------------------------

        while stats_layout.count():

            item = stats_layout.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        cards = [
            (
                "TOTAL PRODUCTS",
                totals["total_products"],
                "Products in inventory",
                "#3985D6"
            ),

            (
                "LOW STOCK",
                totals["low_stock"] or 0,
                "At or below minimum stock",
                "#D99A32"
            ),

            (
                "TOTAL SUPPLIERS",
                data["total_suppliers"],
                "Registered suppliers",
                "#3985D6"
            ),

            (
                "PENDING INVOICES",
                data["pending_invoices"],
                "Awaiting confirmation",
                "#D99A32"
            ),

            (
                "INVENTORY VALUE",
                f'{totals["inventory_value"]:,.2f} TND',
                "Calculated at purchase cost",
                "#3985D6"
            ),

            (
                "UNITS IN STOCK",
                totals["units_in_stock"],
                "Current inventory quantity",
                "#3985D6"
            )
        ]

        for index, (
            card_title,
            value,
            description,
            color
        ) in enumerate(cards):

            stats_layout.addWidget(
                create_stat_card(
                    card_title,
                    value,
                    description,
                    color
                ),
                index // 3,
                index % 3
            )

        # ----------------------------------------------------
        # Recent invoices and low stock
        # ----------------------------------------------------

        fill_table(
            recent_table,
            data["recent_invoices"]
        )

        fill_table(
            low_stock_table,
            data["low_stock_products"]
        )

        # ----------------------------------------------------
        # Restocking recommendations
        # ----------------------------------------------------

        recommendation_rows = []

        for item in analytics["recommendations"]:

            recommendation_rows.append((
                item["product_name"],
                item["current_stock"],
                item["minimum_stock"],
                item["units_out"],
                item["recommended_order"]
            ))

        fill_table(
            recommendations_table,
            recommendation_rows
        )

        if not recommendation_rows:

            fill_table(
                recommendations_table,
                [("No restocking needed", "-", "-", "-", "-")]
            )

        # ----------------------------------------------------
        # Popular products
        # ----------------------------------------------------

        fill_table(
            popular_table,
            [
                (
                    item["name"],
                    item["category"],
                    item["units_out"]
                )
                for item in analytics["top_products"]
            ]
        )

        if not analytics["top_products"]:

            fill_table(
                popular_table,
                [("No demand data yet", "-", "-")]
            )

        # ----------------------------------------------------
        # Supplier activity
        # ----------------------------------------------------

        fill_table(
            supplier_table,
            [
                (
                    item["supplier_name"],
                    item["confirmed_invoices"],
                    f'{item["purchase_total"] or 0:,.2f} TND'
                )
                for item in analytics["top_suppliers"]
            ]
        )

        if not analytics["top_suppliers"]:

            fill_table(
                supplier_table,
                [("No confirmed supplier invoices", "-", "-")]
            )

        # ----------------------------------------------------
        # Matplotlib charts
        # ----------------------------------------------------

        if figure is not None:

            figure.clear()

            demand_axis = figure.add_subplot(1, 3, 1)
            popular_axis = figure.add_subplot(1, 3, 2)
            category_axis = figure.add_subplot(1, 3, 3)

            # Daily outgoing demand.
            daily = analytics["daily_demand"]

            if daily:

                dates = [
                    row["movement_day"][-5:]
                    for row in daily
                ]

                quantities = [
                    row["units_out"]
                    for row in daily
                ]

                demand_axis.plot(
                    dates,
                    quantities,
                    marker="o"
                )

                demand_axis.tick_params(
                    axis="x",
                    labelrotation=45
                )

                demand_axis.set_title(
                    "Outgoing Units by Day"
                )

                demand_axis.set_ylabel("Units")
                demand_axis.grid(True, alpha=0.25)

            else:

                demand_axis.text(
                    0.5,
                    0.5,
                    "No outgoing movements",
                    ha="center",
                    va="center",
                    transform=demand_axis.transAxes
                )

                demand_axis.set_title(
                    "Outgoing Units by Day"
                )

                demand_axis.set_xticks([])
                demand_axis.set_yticks([])

            # Most popular products.
            top_products = analytics["top_products"][:5]

            if top_products:

                names = [
                    item["name"]
                    for item in top_products
                ]

                quantities = [
                    item["units_out"]
                    for item in top_products
                ]

                popular_axis.barh(
                    names[::-1],
                    quantities[::-1]
                )

                popular_axis.set_title(
                    "Most Popular Products"
                )

                popular_axis.set_xlabel("Units Out")
                popular_axis.grid(axis="x", alpha=0.25)

            else:

                popular_axis.text(
                    0.5,
                    0.5,
                    "No demand data",
                    ha="center",
                    va="center",
                    transform=popular_axis.transAxes
                )

                popular_axis.set_title(
                    "Most Popular Products"
                )

                popular_axis.set_xticks([])
                popular_axis.set_yticks([])

            # Stock value by category.
            categories = analytics["category_stock"]

            if categories:

                category_names = [
                    item["category"]
                    for item in categories
                ]

                category_values = [
                    item["inventory_cost"] or 0
                    for item in categories
                ]

                category_axis.bar(
                    category_names,
                    category_values
                )

                category_axis.set_title(
                    "Inventory Cost by Category"
                )

                category_axis.set_ylabel("TND")

                category_axis.tick_params(
                    axis="x",
                    labelrotation=45
                )

                category_axis.grid(
                    axis="y",
                    alpha=0.25
                )

            else:

                category_axis.text(
                    0.5,
                    0.5,
                    "No category data",
                    ha="center",
                    va="center",
                    transform=category_axis.transAxes
                )

                category_axis.set_title(
                    "Inventory Cost by Category"
                )

                category_axis.set_xticks([])
                category_axis.set_yticks([])

            figure.tight_layout()
            canvas.draw_idle()

    # ========================================================
    # CONNECT AND INITIALIZE
    # ========================================================

    refresh_button.clicked.connect(refresh_dashboard)

    refresh_dashboard()

    # Other parts of the application can refresh this page.
    page.refresh_data = refresh_dashboard

    return page
