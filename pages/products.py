import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox,
    QTableWidgetItem, QMessageBox
)

# import the product functions from the backend
from Backend.products import (
    get_all_products,
    add_product as db_add_product,
    update_product as db_update_product,
    delete_product as db_delete_product
)

from components.tables import create_data_table
from components.dialogs import create_form_dialog


#function to create the products page
#parameters: none
#return: the products page widget
def create_products_page(current_user=None):

    authenticated_user_id = (
        current_user.get("id")
        if isinstance(current_user, dict)
        else None
    )

    page = QWidget()  #create the products page container
    layout = QVBoxLayout(page)  #arrange the page elements vertically
    layout.setContentsMargins(30, 25, 30, 25)  #margins
    layout.setSpacing(18)  #spacing

    #create the page title and its header layout
    header = QHBoxLayout()

    title = QLabel("Products")
    title.setStyleSheet("""
        font-size: 28px;
        font-weight: bold;
        color: #17243A;
    """)

    #create the Add Product button
    add_button = QPushButton("+ Add Product")
    add_button.setStyleSheet("""
        QPushButton {
            background-color: #2878D0;
            color: white;
            padding: 10px 18px;
            border-radius: 6px;
            font-weight: bold;
        }
        QPushButton:hover { background-color: #1D5FA8; }
    """)

    #create the Edit Product button
    edit_button = QPushButton("Edit Product")
    edit_button.setEnabled(False)

    #create the Delete Product button
    delete_button = QPushButton("Delete Product")
    delete_button.setEnabled(False)

    #add the title and buttons to the header
    header.addWidget(title)
    header.addStretch()
    header.addWidget(add_button)
    header.addWidget(edit_button)
    header.addWidget(delete_button)

    layout.addLayout(header)

    #create the search field and category filter
    filters = QHBoxLayout()

    search = QLineEdit()
    search.setPlaceholderText("Search products...")
    search.setMinimumHeight(38)

    category_filter = QComboBox()
    category_filter.addItems([
        "All Categories", "Electronics", "Accessories"
    ])
    category_filter.setMinimumHeight(38)

    filters.addWidget(search, 3)
    filters.addWidget(category_filter, 1)

    layout.addLayout(filters)

    #table column names
    columns = [
        "ID", "Product Name", "Category", "Stock",
        "Minimum", "Purchase Price", "Selling Price"
    ]

    #create an empty table that will be filled with database products
    table = create_data_table(columns, [])
    layout.addWidget(table)

    #function to filter products by name and category
    #parameters: none
    #return: nothing
    def apply_filters():

        search_text = search.text().strip().lower()
        selected_category = category_filter.currentText()

        for row in range(table.rowCount()):

            product_name = table.item(row, 1).text().lower()
            category = table.item(row, 2).text()

            matches_search = search_text in product_name

            matches_category = (
                selected_category == "All Categories"
                or selected_category == category
            )

            #hide rows that do not match the selected filters
            table.setRowHidden(
                row, not (matches_search and matches_category)
            )

    #function to refresh the table with products from SQLite
    #parameters: none
    #return: nothing
    def refresh_table():

        #retrieve the latest products from the database
        products = get_all_products()

        table.setRowCount(0)

        for product in products:

            row = table.rowCount()
            table.insertRow(row)

            #prepare the values displayed in the table
            values = [
                product["product_code"],
                product["name"],
                product["category"],
                product["quantity"],
                product["minimum_stock"],
                f'{product["purchase_price"]:.2f}',
                f'{product["selling_price"]:.2f}'
            ]

            #fill the current row with product information
            for col, value in enumerate(values):

                item = QTableWidgetItem(str(value))

                #store the database ID inside the ID column
                if col == 0:
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        product["id"]
                    )

                table.setItem(row, col, item)

        #apply the current search and category filters
        apply_filters()

        #disable Edit and Delete when no row is selected
        edit_button.setEnabled(False)
        delete_button.setEnabled(False)

    #function to get the ID of the selected product
    #parameters: none
    #return: product database ID or None
    def get_selected_product_id():

        row = table.currentRow()

        if row < 0:
            return None

        #get the real database ID stored in the first column
        return table.item(
            row, 0
        ).data(Qt.ItemDataRole.UserRole)

    #function to enable Edit and Delete when a product is selected
    #parameters: none
    #return: nothing
    def update_action_buttons():

        selected = get_selected_product_id() is not None

        edit_button.setEnabled(selected)
        delete_button.setEnabled(selected)

    #function to open the form and add a new product
    #parameters: none
    #return: nothing
    def handle_add_product():

        data = create_form_dialog(
            "Add Product",
            {
                "Product Name": "",
                "Category": "Accessories",
                "Stock": "0",
                "Minimum Stock": "5",
                "Purchase Price": "0.00",
                "Selling Price": "0.00"
            }
        )

        #stop if the dialog was cancelled
        if data is None:
            return

        try:
            #send the entered information to the backend
            db_add_product(
                data["Product Name"],
                data["Category"],
                data["Stock"],
                data["Minimum Stock"],
                data["Purchase Price"],
                data["Selling Price"],
                authenticated_user_id
            )

            #refresh the table after adding the product
            refresh_table()

            QMessageBox.information(
                page, "Success", "Product added successfully."
            )

        except (ValueError, sqlite3.Error) as error:

            #display an error if the product cannot be added
            QMessageBox.warning(
                page, "Invalid Data", str(error)
            )

    #function to edit the selected product
    #parameters: none
    #return: nothing
    def handle_edit_product():

        product_id = get_selected_product_id()

        #stop if no product is selected
        if product_id is None:
            return

        #retrieve the current product information
        products = get_all_products()

        product = next(
            (p for p in products if p["id"] == product_id),
            None
        )

        if product is None:
            QMessageBox.warning(
                page, "Error", "Product was not found."
            )
            refresh_table()
            return

        #open the form with the current product information
        data = create_form_dialog(
            "Edit Product",
            {
                "Product Name": product["name"],
                "Category": product["category"],
                "Stock": product["quantity"],
                "Minimum Stock": product["minimum_stock"],
                "Purchase Price": product["purchase_price"],
                "Selling Price": product["selling_price"]
            }
        )

        #stop if the dialog was cancelled
        if data is None:
            return

        try:
            #send the changes to the backend
            db_update_product(
                product_id,
                data["Product Name"],
                data["Category"],
                data["Stock"],
                data["Minimum Stock"],
                data["Purchase Price"],
                data["Selling Price"],
                authenticated_user_id
            )

            refresh_table()

            QMessageBox.information(
                page, "Success", "Product updated successfully."
            )

        except (ValueError, sqlite3.Error) as error:

            QMessageBox.warning(
                page, "Invalid Data", str(error)
            )

    #function to delete the selected product
    #parameters: none
    #return: nothing
    def handle_delete_product():

        product_id = get_selected_product_id()

        #stop if no product is selected
        if product_id is None:
            return

        row = table.currentRow()
        product_name = table.item(row, 1).text()

        #ask for confirmation before deleting the product
        answer = QMessageBox.question(
            page,
            "Confirm Deletion",
            f"Are you sure you want to delete {product_name}?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        #stop if the user does not confirm
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            #delete the product from the database
            db_delete_product(
                product_id,
                authenticated_user_id
            )

            refresh_table()

            QMessageBox.information(
                page, "Success", "Product deleted successfully."
            )

        except sqlite3.IntegrityError:

            #a product with stock movements cannot be deleted
            QMessageBox.warning(
                page,
                "Cannot Delete",
                "This product is linked to stock movements or invoices."
            )

        except (ValueError, sqlite3.Error) as error:

            QMessageBox.warning(
                page, "Error", str(error)
            )

    #connect buttons and filters to their functions
    search.textChanged.connect(apply_filters)
    category_filter.currentTextChanged.connect(apply_filters)

    add_button.clicked.connect(handle_add_product)
    edit_button.clicked.connect(handle_edit_product)
    delete_button.clicked.connect(handle_delete_product)

    table.itemSelectionChanged.connect(update_action_buttons)

    #load products when the page is created
    refresh_table()

    #allow Main.py to refresh this page automatically
    page.refresh_data = refresh_table

    return page