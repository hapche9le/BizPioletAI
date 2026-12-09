import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QLineEdit, QPushButton, QHBoxLayout,
    QTableWidgetItem, QMessageBox
)

from Backend.suppliers import (
    get_all_suppliers,
    add_supplier as db_add_supplier,
    update_supplier as db_update_supplier,
    delete_supplier as db_delete_supplier
)

from components.tables import create_page_title, create_data_table
from components.dialogs import create_form_dialog


#function to create the suppliers page
#parameters: none
#return: the suppliers page widget
def create_suppliers_page(current_user=None):

    authenticated_user_id = (
        current_user.get("id")
        if isinstance(current_user, dict)
        else None
    )
    page, layout = create_page_title(
        "Suppliers",
        "Manage your suppliers and their contact information."
    )

    search = QLineEdit()
    search.setPlaceholderText("Search suppliers...")

    add_button = QPushButton("+ Add Supplier")
    edit_button = QPushButton("Edit Supplier")
    delete_button = QPushButton("Delete Supplier")

    edit_button.setEnabled(False)
    delete_button.setEnabled(False)

    buttons_layout = QHBoxLayout()
    buttons_layout.addWidget(search)
    buttons_layout.addWidget(add_button)
    buttons_layout.addWidget(edit_button)
    buttons_layout.addWidget(delete_button)

    layout.addLayout(buttons_layout)

    columns = ["ID", "Supplier Name", "Phone", "Email", "Location"]
    table = create_data_table(columns, [])
    layout.addWidget(table)

    #function to filter suppliers by name
    #parameter: text is the search text
    #return: nothing
    def filter_suppliers(text):
        search_text = text.strip().lower()

        for row in range(table.rowCount()):
            name = table.item(row, 1).text().lower()
            table.setRowHidden(row, search_text not in name)

    #function to refresh the supplier table from SQLite
    #parameters: none
    #return: nothing
    def refresh_table():
        suppliers = get_all_suppliers(
            authenticated_user_id
        )
        table.setRowCount(0)

        for supplier in suppliers:
            row = table.rowCount()
            table.insertRow(row)

            values = [
                supplier["supplier_code"],
                supplier["name"],
                supplier["phone"] or "",
                supplier["email"] or "",
                supplier["location"] or ""
            ]

            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))

                #store the database ID inside the first column
                if col == 0:
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        supplier["id"]
                    )

                table.setItem(row, col, item)

        filter_suppliers(search.text())

        edit_button.setEnabled(False)
        delete_button.setEnabled(False)

    #function to retrieve the selected supplier database ID
    #parameters: none
    #return: supplier ID or None
    def get_selected_supplier_id():
        row = table.currentRow()

        if row < 0:
            return None

        return table.item(row, 0).data(Qt.ItemDataRole.UserRole)

    #function to enable supplier actions when a row is selected
    #parameters: none
    #return: nothing
    def update_action_buttons():
        selected = get_selected_supplier_id() is not None

        edit_button.setEnabled(selected)
        delete_button.setEnabled(selected)

    #function to open the form and add a new supplier
    #parameters: none
    #return: nothing
    def add_supplier():
        data = create_form_dialog(
            "Add Supplier",
            {
                "Supplier Name": "",
                "Phone": "",
                "Email": "",
                "Location": ""
            }
        )

        if data is None:
            return

        try:
            db_add_supplier(
                data["Supplier Name"],
                data["Phone"],
                data["Email"],
                data["Location"],
                authenticated_user_id
            )

            refresh_table()

            QMessageBox.information(
                page, "Success", "Supplier added successfully."
            )

        except (ValueError, sqlite3.Error) as error:
            QMessageBox.warning(page, "Invalid Data", str(error))

    #function to edit the selected supplier
    #parameters: none
    #return: nothing
    def edit_supplier():
        supplier_id = get_selected_supplier_id()

        if supplier_id is None:
            return

        supplier = next(
            (
                item for item in get_all_suppliers(
                    authenticated_user_id
                )
                if item["id"] == supplier_id
            ),
            None
        )

        if supplier is None:
            QMessageBox.warning(
                page, "Error", "Supplier was not found."
            )
            refresh_table()
            return

        data = create_form_dialog(
            "Edit Supplier",
            {
                "Supplier Name": supplier["name"],
                "Phone": supplier["phone"] or "",
                "Email": supplier["email"] or "",
                "Location": supplier["location"] or ""
            }
        )

        if data is None:
            return

        try:
            db_update_supplier(
                supplier_id,
                data["Supplier Name"],
                data["Phone"],
                data["Email"],
                data["Location"],
                authenticated_user_id
            )

            refresh_table()

            QMessageBox.information(
                page, "Success", "Supplier updated successfully."
            )

        except (ValueError, sqlite3.Error) as error:
            QMessageBox.warning(page, "Invalid Data", str(error))

    #function to delete the selected supplier
    #parameters: none
    #return: nothing
    def delete_supplier():
        supplier_id = get_selected_supplier_id()

        if supplier_id is None:
            return

        row = table.currentRow()
        supplier_name = table.item(row, 1).text()

        answer = QMessageBox.question(
            page,
            "Delete Supplier",
            f"Are you sure you want to delete {supplier_name}?\n"
            "Existing invoices will keep their supplier name.",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            db_delete_supplier(
                supplier_id,
                authenticated_user_id
            )
            refresh_table()

            QMessageBox.information(
                page, "Success", "Supplier deleted successfully."
            )

        except (ValueError, sqlite3.Error) as error:
            QMessageBox.warning(page, "Error", str(error))

    search.textChanged.connect(filter_suppliers)
    add_button.clicked.connect(add_supplier)
    edit_button.clicked.connect(edit_supplier)
    delete_button.clicked.connect(delete_supplier)

    table.itemSelectionChanged.connect(update_action_buttons)

    refresh_table()
    page.refresh_data = refresh_table

    return page