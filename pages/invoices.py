
import sqlite3

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QHBoxLayout, QPushButton, QFileDialog, QMessageBox,
    QDialog, QVBoxLayout, QFormLayout, QLabel, QComboBox,
    QDateEdit, QPlainTextEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QDialogButtonBox, QLineEdit
)

from Backend.invoices import (
    get_all_invoices,
    get_invoice,
    get_invoice_items,
    create_invoice_draft,
    save_invoice_review,
    confirm_invoice as db_confirm_invoice,
    reject_invoice as db_reject_invoice
)

from Backend.suppliers import get_all_suppliers

from Backend.pdf_reader import (
    extract_pdf_text,
    parse_invoice_text
)

from components.tables import (
    create_page_title,
    create_data_table
)


# Create the invoices page.
def create_invoices_page(current_user=None):

    authenticated_user_id = (
        current_user.get("id")
        if isinstance(current_user, dict)
        else None
    )

    page, layout = create_page_title(
        "Invoices",
        "Import, automatically read, review and manage supplier invoices."
    )

    buttons_layout = QHBoxLayout()

    upload_button = QPushButton("+ Import PDF")
    review_button = QPushButton("Review Invoice")
    confirm_button = QPushButton("Confirm Invoice")
    reject_button = QPushButton("Reject Invoice")

    buttons_layout.addWidget(upload_button)
    buttons_layout.addWidget(review_button)
    buttons_layout.addWidget(confirm_button)
    buttons_layout.addWidget(reject_button)

    layout.addLayout(buttons_layout)

    columns = [
        "Invoice ID",
        "Supplier",
        "Date",
        "Total",
        "Status"
    ]

    table = create_data_table(columns, [])
    layout.addWidget(table)

    # Refresh invoice information from SQLite.
    def refresh_table():

        invoices = get_all_invoices(
            authenticated_user_id
        )

        table.setRowCount(0)

        for invoice in invoices:

            row = table.rowCount()
            table.insertRow(row)

            values = [
                invoice["invoice_code"],
                invoice["supplier_name"],
                invoice["invoice_date"],
                f'{invoice["total_amount"]:.2f}',
                invoice["status"]
            ]

            for col, value in enumerate(values):

                item = QTableWidgetItem(str(value))

                if col == 0:
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        invoice["id"]
                    )

                table.setItem(row, col, item)

    # Get the selected invoice database ID.
    def get_selected_invoice_id():

        row = table.currentRow()

        if row < 0:
            return None

        item = table.item(row, 0)

        if item is None:
            return None

        return item.data(Qt.ItemDataRole.UserRole)

    # Import a PDF, extract its text and pre-read its fields.
    def import_invoice():

        file_path, _ = QFileDialog.getOpenFileName(
            page,
            "Select Supplier Invoice",
            "",
            "PDF Files (*.pdf)"
        )

        if not file_path:
            return

        try:

            extracted_text = extract_pdf_text(file_path)

            if not extracted_text:

                QMessageBox.warning(
                    page,
                    "No Selectable Text",
                    "No selectable text was found in this PDF.\n\n"
                    "It may be a scanned document. OCR is not connected yet."
                )

                return

            extracted = parse_invoice_text(extracted_text)

            supplier_name = (
                extracted["supplier_name"] or "To be reviewed"
            )

            invoice_date = (
                extracted["invoice_date"]
                or QDate.currentDate().toString("yyyy-MM-dd")
            )

            invoice_id = create_invoice_draft(
                file_path,
                supplier_name,
                invoice_date,
                extracted["invoice_number"],
                authenticated_user_id
            )

            refresh_table()

            # Automatically select the newly imported invoice.
            for row in range(table.rowCount()):

                item = table.item(row, 0)

                if (
                    item is not None
                    and item.data(Qt.ItemDataRole.UserRole) == invoice_id
                ):

                    table.selectRow(row)
                    break

            detected_items = len(extracted["items"])

            QMessageBox.information(
                page,
                "PDF Imported",
                "The PDF was imported successfully.\n\n"
                f"Supplier detected: {supplier_name}\n"
                f"Invoice number: {extracted['invoice_number'] or 'Not detected'}\n"
                f"Date detected: {invoice_date}\n"
                f"Product lines detected: {detected_items}\n\n"
                "Open Review Invoice to verify and correct the extracted information."
            )

        except (
            FileNotFoundError,
            RuntimeError,
            sqlite3.Error,
            ValueError
        ) as error:

            QMessageBox.warning(
                page,
                "Import Failed",
                str(error)
            )

    # Open the invoice review window.
    def open_review_dialog(invoice_id):

        invoice = get_invoice(
            invoice_id,
            authenticated_user_id
        )

        if invoice is None:

            QMessageBox.warning(
                page,
                "Error",
                "Invoice was not found."
            )

            refresh_table()
            return

        if invoice["status"] != "Pending Review":

            QMessageBox.warning(
                page,
                "Cannot Edit Invoice",
                "Only invoices with Pending Review status can be edited."
            )

            return

        try:

            extracted_text = extract_pdf_text(
                invoice["pdf_path"]
            )

            extracted = parse_invoice_text(
                extracted_text
            )

        except (
            FileNotFoundError,
            RuntimeError
        ) as error:

            extracted_text = (
                f"Unable to read PDF text: {error}"
            )

            extracted = {
                "supplier_name": "",
                "invoice_number": "",
                "invoice_date": "",
                "items": [],
                "currency": ""
            }

        dialog = QDialog(page)

        dialog.setWindowTitle(
            f"Review Invoice - {invoice['invoice_code']}"
        )

        dialog.setMinimumSize(780, 730)

        dialog_layout = QVBoxLayout(dialog)

        heading = QLabel(
            f"Reviewing Invoice: {invoice['invoice_code']}"
        )

        heading.setStyleSheet(
            "font-size: 20px; font-weight: bold;"
        )

        dialog_layout.addWidget(heading)

        warning = QLabel(
            "Automatically extracted information is a draft. "
            "Verify every field before saving."
        )

        warning.setStyleSheet(
            "color: #D97706; font-weight: bold;"
        )

        dialog_layout.addWidget(warning)

        # Supplier, original invoice number and date fields.
        invoice_form = QFormLayout()

        supplier_box = QComboBox()
        supplier_box.setEditable(True)

        suppliers = get_all_suppliers(
            authenticated_user_id
        )

        supplier_box.addItems([
            supplier["name"]
            for supplier in suppliers
        ])

        # Prefer the newly extracted supplier name.
        # Fall back to the name already saved in the draft.
        detected_supplier = (
            extracted["supplier_name"]
            or (
                invoice["supplier_name"]
                if invoice["supplier_name"] != "To be reviewed"
                else ""
            )
        )

        supplier_box.setCurrentText(
            detected_supplier or ""
        )

        supplier_invoice_number = QLineEdit()

        supplier_invoice_number.setText(
            invoice.get("supplier_invoice_number")
            or extracted["invoice_number"]
        )

        date_box = QDateEdit()

        date_box.setCalendarPopup(True)
        date_box.setDisplayFormat("yyyy-MM-dd")

        detected_date = (
            extracted["invoice_date"]
            or invoice["invoice_date"]
        )

        saved_date = QDate.fromString(
            detected_date,
            "yyyy-MM-dd"
        )

        date_box.setDate(
            saved_date if saved_date.isValid()
            else QDate.currentDate()
        )

        invoice_form.addRow(
            "Supplier:",
            supplier_box
        )

        invoice_form.addRow(
            "Supplier Invoice Number:",
            supplier_invoice_number
        )

        invoice_form.addRow(
            "Invoice Date:",
            date_box
        )

        dialog_layout.addLayout(invoice_form)

        # Display the text extracted from the PDF.
        extracted_preview = QPlainTextEdit()

        extracted_preview.setReadOnly(True)
        extracted_preview.setMaximumHeight(145)

        extracted_preview.setPlaceholderText(
            "No selectable text was extracted from this PDF."
        )

        extracted_preview.setPlainText(
            extracted_text
        )

        dialog_layout.addWidget(
            QLabel("Text extracted from PDF:")
        )

        dialog_layout.addWidget(
            extracted_preview
        )

        # Editable invoice product lines.
        items_table = QTableWidget(0, 3)

        items_table.setHorizontalHeaderLabels([
            "Product Name",
            "Quantity",
            "Unit Price"
        ])

        items_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        items_table.setMinimumHeight(190)

        dialog_layout.addWidget(
            QLabel("Invoice Items:")
        )

        dialog_layout.addWidget(
            items_table
        )

        # Previously saved review items take priority.
        saved_items = get_invoice_items(
            invoice_id,
            authenticated_user_id
        )

        if saved_items:
            initial_items = saved_items
        else:
            initial_items = extracted["items"]

        for saved_item in initial_items:

            row = items_table.rowCount()
            items_table.insertRow(row)

            items_table.setItem(
                row,
                0,
                QTableWidgetItem(
                    saved_item["product_name"]
                )
            )

            items_table.setItem(
                row,
                1,
                QTableWidgetItem(
                    str(saved_item["quantity"])
                )
            )

            items_table.setItem(
                row,
                2,
                QTableWidgetItem(
                    str(saved_item["unit_price"])
                )
            )

        # Add an empty row if no product was detected.
        if not initial_items:

            items_table.insertRow(0)

            items_table.setItem(
                0, 0, QTableWidgetItem("")
            )

            items_table.setItem(
                0, 1, QTableWidgetItem("1")
            )

            items_table.setItem(
                0, 2, QTableWidgetItem("0.00")
            )

        # Buttons for adding and removing invoice lines.
        item_buttons = QHBoxLayout()

        add_line_button = QPushButton("+ Add Item")

        remove_line_button = QPushButton(
            "Remove Selected Item"
        )

        item_buttons.addWidget(add_line_button)
        item_buttons.addWidget(remove_line_button)

        dialog_layout.addLayout(item_buttons)

        def add_item_row():

            row = items_table.rowCount()
            items_table.insertRow(row)

            items_table.setItem(
                row, 0, QTableWidgetItem("")
            )

            items_table.setItem(
                row, 1, QTableWidgetItem("1")
            )

            items_table.setItem(
                row, 2, QTableWidgetItem("0.00")
            )

        def remove_item_row():

            row = items_table.currentRow()

            if row >= 0:
                items_table.removeRow(row)

        add_line_button.clicked.connect(
            add_item_row
        )

        remove_line_button.clicked.connect(
            remove_item_row
        )

        total_label = QLabel(
            f"Saved invoice total: {invoice['total_amount']:.2f}"
        )

        dialog_layout.addWidget(total_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        dialog_layout.addWidget(buttons)

        # Save reviewed information without changing stock.
        def save_review():

            items = []

            try:

                for row in range(items_table.rowCount()):

                    name_item = items_table.item(row, 0)
                    quantity_item = items_table.item(row, 1)
                    price_item = items_table.item(row, 2)

                    product_name = (
                        name_item.text().strip()
                        if name_item else ""
                    )

                    if not product_name:
                        continue

                    if (
                        quantity_item is None
                        or price_item is None
                    ):

                        raise ValueError(
                            "Complete the quantity and unit price "
                            "for every product."
                        )

                    items.append({
                        "product_name": product_name,
                        "quantity": quantity_item.text().strip(),
                        "unit_price": price_item.text().strip()
                    })

                if not items:

                    raise ValueError(
                        "Add at least one product before saving the invoice."
                    )

                total = save_invoice_review(
                    invoice_id,
                    supplier_box.currentText(),
                    date_box.date().toString("yyyy-MM-dd"),
                    items,
                    supplier_invoice_number.text(),
                    authenticated_user_id
                )

                QMessageBox.information(
                    dialog,
                    "Review Saved",
                    f"Invoice review saved.\n"
                    f"Product lines: {len(items)}\n"
                    f"Calculated total: {total:.2f}\n\n"
                    "Stock has NOT changed.\n"
                    "New suppliers and products will be created "
                    "when you confirm the invoice."
                )

                dialog.accept()

            except (
                ValueError,
                sqlite3.Error
            ) as error:

                QMessageBox.warning(
                    dialog,
                    "Invalid Invoice",
                    str(error)
                )

        buttons.accepted.connect(save_review)
        buttons.rejected.connect(dialog.reject)

        dialog.exec()

        refresh_table()

    # Review the selected invoice.
    def review_invoice():

        invoice_id = get_selected_invoice_id()

        if invoice_id is None:

            QMessageBox.warning(
                page,
                "No Selection",
                "Please select an invoice first."
            )

            return

        open_review_dialog(invoice_id)

    # Confirm the selected invoice and update stock.
    def confirm_selected_invoice():

        invoice_id = get_selected_invoice_id()

        if invoice_id is None:

            QMessageBox.warning(
                page,
                "No Selection",
                "Please select an invoice first."
            )

            return

        answer = QMessageBox.question(
            page,
            "Confirm Invoice",
            "Are you sure you want to confirm this invoice?\n\n"
            "The application will:\n"
            "- Create new suppliers if necessary.\n"
            "- Create new products if necessary.\n"
            "- Link invoice items to inventory.\n"
            "- Increase product stock quantities.\n"
            "- Record incoming stock movements.\n\n"
            "This operation cannot be undone from this screen. Continue?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:

            db_confirm_invoice(
                invoice_id,
                authenticated_user_id
            )

            refresh_table()

            QMessageBox.information(
                page,
                "Invoice Confirmed",
                "Invoice confirmed successfully.\n\n"
                "New suppliers and products were registered if needed. "
                "Product quantities and stock history were updated."
            )

        except (
            ValueError,
            sqlite3.Error
        ) as error:

            QMessageBox.warning(
                page,
                "Cannot Confirm Invoice",
                str(error)
            )

    # Reject the selected pending invoice.
    def reject_selected_invoice():

        invoice_id = get_selected_invoice_id()

        if invoice_id is None:

            QMessageBox.warning(
                page,
                "No Selection",
                "Please select an invoice first."
            )

            return

        answer = QMessageBox.question(
            page,
            "Reject Invoice",
            "Are you sure you want to reject this invoice? "
            "It will not update stock.",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:

            db_reject_invoice(
                invoice_id,
                authenticated_user_id
            )

            refresh_table()

            QMessageBox.information(
                page,
                "Invoice Rejected",
                "Invoice rejected. Stock was not changed."
            )

        except (
            ValueError,
            sqlite3.Error
        ) as error:

            QMessageBox.warning(
                page,
                "Cannot Reject Invoice",
                str(error)
            )

    upload_button.clicked.connect(import_invoice)
    review_button.clicked.connect(review_invoice)
    confirm_button.clicked.connect(confirm_selected_invoice)
    reject_button.clicked.connect(reject_selected_invoice)

    refresh_table()

    page.refresh_data = refresh_table

    return page
