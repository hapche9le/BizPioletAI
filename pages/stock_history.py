import sqlite3

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QHBoxLayout, QLineEdit, QComboBox, QPushButton,
    QTableWidgetItem, QMessageBox, QDialog, QFormLayout,
    QSpinBox, QDialogButtonBox, QDateEdit
)

from Backend.products import get_all_products
from Backend.stock import get_all_movements, add_stock_movement
from components.tables import create_page_title, create_data_table


#function to create the stock history page
#parameters: none
#return: the stock history page widget
def create_stock_history_page(current_user=None):

    authenticated_user_id = (
        current_user.get("id")
        if isinstance(current_user, dict)
        else None
    )
    page, layout = create_page_title(
        "Stock History",
        "Track all incoming and outgoing stock movements."
    )

    controls = QHBoxLayout()

    search = QLineEdit()
    search.setPlaceholderText("Search product...")

    movement_filter = QComboBox()
    movement_filter.addItems(
        ["All Movements", "Incoming", "Outgoing"]
    )

    adjustment_button = QPushButton("+ Manual Adjustment")

    controls.addWidget(search)
    controls.addWidget(movement_filter)
    controls.addWidget(adjustment_button)

    layout.addLayout(controls)

    columns = [
        "Movement ID", "Product", "Type",
        "Quantity", "Date", "Source"
    ]

    table = create_data_table(columns, [])
    layout.addWidget(table)

    #function to filter movements by product name and movement type
    #parameters: none
    #return: nothing
    def apply_filters():
        search_text = search.text().strip().lower()
        selected_type = movement_filter.currentText()

        for row in range(table.rowCount()):
            product_name = table.item(row, 1).text().lower()
            movement_type = table.item(row, 2).text()

            matches_search = search_text in product_name

            matches_type = (
                selected_type == "All Movements"
                or movement_type == selected_type
            )

            table.setRowHidden(
                row, not (matches_search and matches_type)
            )

    #function to refresh the stock movement table from SQLite
    #parameters: none
    #return: nothing
    def refresh_table():
        movements = get_all_movements()
        table.setRowCount(0)

        for movement in movements:
            row = table.rowCount()
            table.insertRow(row)

            values = [
                movement["movement_code"],
                movement["product_name"],
                movement["movement_type"],
                movement["quantity"],
                movement["movement_date"],
                movement["source"]
            ]

            for col, value in enumerate(values):
                table.setItem(
                    row, col, QTableWidgetItem(str(value))
                )

        apply_filters()

    #function to open the form and create a manual stock movement
    #parameters: none
    #return: nothing
    def manual_adjustment():
        products = get_all_products()

        if not products:
            QMessageBox.warning(
                page, "No Products",
                "Add a product before recording a movement."
            )
            return

        dialog = QDialog(page)
        dialog.setWindowTitle("Manual Stock Adjustment")
        dialog.setMinimumWidth(400)

        form = QFormLayout(dialog)

        product_box = QComboBox()

        for product in products:
            product_box.addItem(
                product["name"], product["id"]
            )

        type_box = QComboBox()
        type_box.addItems(["Incoming", "Outgoing"])

        quantity_box = QSpinBox()
        quantity_box.setRange(1, 100000)
        quantity_box.setValue(1)

        date_box = QDateEdit()
        date_box.setCalendarPopup(True)
        date_box.setDisplayFormat("yyyy-MM-dd")
        date_box.setDate(QDate.currentDate())

        source_box = QLineEdit("Manual Adjustment")
        notes_box = QLineEdit()

        form.addRow("Product:", product_box)
        form.addRow("Movement Type:", type_box)
        form.addRow("Quantity:", quantity_box)
        form.addRow("Date:", date_box)
        form.addRow("Source:", source_box)
        form.addRow("Notes:", notes_box)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        form.addRow(buttons)

        if not dialog.exec():
            return

        try:
            add_stock_movement(
                product_box.currentData(),
                type_box.currentText(),
                quantity_box.value(),
                date_box.date().toString("yyyy-MM-dd"),
                source_box.text(),
                notes_box.text(),
                authenticated_user_id
            )

            refresh_table()

            QMessageBox.information(
                page, "Movement Added",
                "Stock movement saved and product quantity updated."
            )

        except (ValueError, sqlite3.Error) as error:
            QMessageBox.warning(page, "Invalid Movement", str(error))

    search.textChanged.connect(apply_filters)
    movement_filter.currentTextChanged.connect(apply_filters)
    adjustment_button.clicked.connect(manual_adjustment)

    refresh_table()
    page.refresh_data = refresh_table

    return page