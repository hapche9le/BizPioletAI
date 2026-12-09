
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLineEdit,
    QComboBox,
    QPushButton,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QDialog,
    QInputDialog,
    QLabel
)

from Backend.users import (
    get_all_users,
    add_user,
    change_user_status,
    change_user_role,
    reset_user_password
)


def create_users_page(current_user=None):

    authenticated_user_id = (
        current_user.get("id")
        if isinstance(current_user, dict)
        else None
    )

    page = QWidget()

    layout = QVBoxLayout(page)
    layout.setContentsMargins(30, 25, 30, 25)
    layout.setSpacing(15)

    # ========================================================
    # PAGE HEADER
    # ========================================================

    heading = QLabel("User Management")

    heading.setStyleSheet(
        "font-size: 26px; font-weight: bold; color: #17243A;"
    )

    subtitle = QLabel(
        "Create accounts and manage employee permissions."
    )

    subtitle.setStyleSheet(
        "font-size: 13px; color: #7A8699;"
    )

    layout.addWidget(heading)
    layout.addWidget(subtitle)

    # ========================================================
    # USERS TABLE
    # ========================================================

    users_table = QTableWidget(0, 5)

    users_table.setHorizontalHeaderLabels([
        "Full Name",
        "Email",
        "Role",
        "Status",
        "ID"
    ])

    users_table.setAlternatingRowColors(True)
    users_table.setSelectionBehavior(
        QTableWidget.SelectionBehavior.SelectRows
    )

    users_table.setEditTriggers(
        QTableWidget.EditTrigger.NoEditTriggers
    )

    users_table.verticalHeader().setVisible(False)
    users_table.horizontalHeader().setStretchLastSection(True)

    layout.addWidget(users_table)

    # ========================================================
    # ACTION BUTTONS
    # ========================================================

    buttons_layout = QHBoxLayout()

    add_button = QPushButton("Add User")
    status_button = QPushButton("Enable / Disable")
    role_button = QPushButton("Change Role")
    password_button = QPushButton("Reset Password")
    refresh_button = QPushButton("Refresh")

    buttons_layout.addWidget(add_button)
    buttons_layout.addWidget(status_button)
    buttons_layout.addWidget(role_button)
    buttons_layout.addWidget(password_button)
    buttons_layout.addWidget(refresh_button)

    layout.addLayout(buttons_layout)

    # ========================================================
    # REFRESH TABLE
    # ========================================================

    def refresh_table():

        users_table.setRowCount(0)

        for user in get_all_users(
            authenticated_user_id
        ):

            row = users_table.rowCount()
            users_table.insertRow(row)

            values = [
                user["full_name"],
                user["email"],
                user["role"].capitalize(),
                "Active" if user["is_active"] else "Disabled",
                str(user["id"])
            ]

            for column, value in enumerate(values):

                users_table.setItem(
                    row,
                    column,
                    QTableWidgetItem(str(value))
                )

    # ========================================================
    # SELECTED USER
    # ========================================================

    def get_selected_user():

        row = users_table.currentRow()

        if row < 0:

            QMessageBox.warning(
                page,
                "No Selection",
                "Please select a user first."
            )

            return None

        user_id_item = users_table.item(row, 4)

        if user_id_item is None:
            return None

        user_id = int(user_id_item.text())

        return next(
            (
                user for user in get_all_users(
                    authenticated_user_id
                )
                if user["id"] == user_id
            ),
            None
        )

    # ========================================================
    # ADD USER
    # ========================================================

    def add_user_dialog():

        dialog = QDialog(page)
        dialog.setWindowTitle("Create User Account")
        dialog.setMinimumWidth(380)

        form = QFormLayout(dialog)

        name_input = QLineEdit()
        email_input = QLineEdit()
        password_input = QLineEdit()
        role_input = QComboBox()

        password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        role_input.addItems([
            "manager",
            "employee"
        ])

        form.addRow("Full Name:", name_input)
        form.addRow("Email:", email_input)
        form.addRow("Password:", password_input)
        form.addRow("Role:", role_input)

        create_button = QPushButton("Create Account")

        form.addRow(create_button)

        def save_user():

            try:

                add_user(
                    name_input.text(),
                    email_input.text(),
                    password_input.text(),
                    role_input.currentText(),
                    authenticated_user_id
                )

                QMessageBox.information(
                    dialog,
                    "Success",
                    "User account created successfully."
                )

                dialog.accept()
                refresh_table()

            except Exception as error:

                QMessageBox.warning(
                    dialog,
                    "Error",
                    str(error)
                )

        create_button.clicked.connect(save_user)

        dialog.exec()

    # ========================================================
    # ENABLE / DISABLE USER
    # ========================================================

    def toggle_status():

        user = get_selected_user()

        if user is None:
            return

        if user["role"] == "admin":

            QMessageBox.warning(
                page,
                "Not Allowed",
                "Administrator accounts cannot be disabled here."
            )

            return

        new_status = not bool(user["is_active"])

        try:

            change_user_status(
                user["id"],
                new_status,
                authenticated_user_id
            )

            refresh_table()

        except Exception as error:

            QMessageBox.warning(
                page,
                "Error",
                str(error)
            )

    # ========================================================
    # CHANGE USER ROLE
    # ========================================================

    def change_role_dialog():

        user = get_selected_user()

        if user is None:
            return

        dialog = QDialog(page)
        dialog.setWindowTitle("Change User Role")

        form = QFormLayout(dialog)

        role_input = QComboBox()

        role_input.addItems([
            "admin",
            "manager",
            "employee"
        ])

        role_input.setCurrentText(user["role"])

        form.addRow(
            f"Role for {user['full_name']}:",
            role_input
        )

        save_button = QPushButton("Save Role")

        form.addRow(save_button)

        def save_role():

            try:

                change_user_role(
                    user["id"],
                    role_input.currentText(),
                    authenticated_user_id
                )

                dialog.accept()
                refresh_table()

                QMessageBox.information(
                    page,
                    "Success",
                    "User role updated."
                )

            except Exception as error:

                QMessageBox.warning(
                    dialog,
                    "Error",
                    str(error)
                )

        save_button.clicked.connect(save_role)

        dialog.exec()

    # ========================================================
    # RESET PASSWORD
    # ========================================================

    def password_dialog():

        user = get_selected_user()

        if user is None:
            return

        password, accepted = QInputDialog.getText(
            page,
            "Reset Password",
            f"Enter a new password for {user['full_name']}:",
            QLineEdit.EchoMode.Password
        )

        if not accepted:
            return

        if not password:

            QMessageBox.warning(
                page,
                "Invalid Password",
                "Password cannot be empty."
            )

            return

        try:

            reset_user_password(
                user["id"],
                password,
                authenticated_user_id
            )

            QMessageBox.information(
                page,
                "Success",
                "Password updated successfully."
            )

        except Exception as error:

            QMessageBox.warning(
                page,
                "Error",
                str(error)
            )

    # ========================================================
    # BUTTON CONNECTIONS
    # ========================================================

    add_button.clicked.connect(add_user_dialog)
    status_button.clicked.connect(toggle_status)
    role_button.clicked.connect(change_role_dialog)
    password_button.clicked.connect(password_dialog)
    refresh_button.clicked.connect(refresh_table)

    refresh_table()

    page.refresh_data = refresh_table

    return page
