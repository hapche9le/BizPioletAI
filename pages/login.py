
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QDialog,
    QListWidget,
    QListWidgetItem
)

from PySide6.QtGui import (
    QPixmap,
    QPainter,
    QColor,
    QFont,
    QIcon
)

from PySide6.QtCore import Qt, QSize

from Backend.auth import (
    owner_exists,
    create_owner,
    get_login_profiles,
    login_user_by_id
)


class LoginPage(QWidget):

    def __init__(self):
        super().__init__()

        self.current_user = None
        self.setup_mode = not owner_exists()

        self.profiles = []
        self.selected_profile_id = None

        self.setWindowTitle("BizPilot AI - Login")
        self.setFixedSize(460, 520)

        self.setStyleSheet("""
            QWidget {
                background-color: #F7F9FC;
                font-family: Arial;
                color: #263445;
            }

            QLineEdit {
                background-color: white;
                border: 1px solid #D9E1EA;
                border-radius: 7px;
                padding: 10px;
                min-height: 20px;
            }

            QLineEdit:focus {
                border: 1px solid #3985D6;
            }

            QPushButton {
                background-color: #3985D6;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 11px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #286FB9;
            }

            QListWidget {
                background-color: transparent;
                border: none;
                outline: none;
            }

            QListWidget::item {
                background-color: white;
                border: 1px solid #E1E7EF;
                border-radius: 9px;
                margin: 4px 0;
                padding: 8px;
            }

            QListWidget::item:selected {
                background-color: #EAF3FF;
                border: 1px solid #3985D6;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 25, 28, 25)
        layout.setSpacing(12)

        title = QLabel("BizPilot AI")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            font-size: 27px;
            font-weight: bold;
            color: #183B63;
        """)

        subtitle = QLabel("Business Management System")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #718096;")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Selected profile information.
        self.selected_profile_label = QLabel()
        self.selected_profile_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.selected_profile_label.setWordWrap(True)
        self.selected_profile_label.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
            color: #183B63;
            padding: 10px;
        """)

        layout.addWidget(self.selected_profile_label)

        # Form.
        self.form = QFormLayout()
        self.form.setSpacing(12)

        self.name_input = QLineEdit()
        self.email_input = QLineEdit()

        self.confirm_input = QLineEdit()
        self.confirm_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.password_input.setPlaceholderText(
            "Enter your password"
        )

        self.form.addRow("Full Name:", self.name_input)
        self.form.addRow("Email:", self.email_input)
        self.form.addRow("Password:", self.password_input)
        self.form.addRow("Confirm Password:", self.confirm_input)

        layout.addLayout(self.form)

        # Account selection list.
        self.profile_list = QListWidget()
        self.profile_list.setSpacing(3)
        self.profile_list.setIconSize(QSize(52, 52))
        self.profile_list.setMinimumHeight(220)

        layout.addWidget(self.profile_list)

        # Buttons.
        self.submit_button = QPushButton()
        self.change_profile_button = QPushButton(
            "Change Account"
        )

        self.change_profile_button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #3985D6;
                border: 1px solid #3985D6;
            }

            QPushButton:hover {
                background-color: #EAF3FF;
            }
        """)

        layout.addWidget(self.submit_button)
        layout.addWidget(self.change_profile_button)

        layout.addStretch()

        self.submit_button.clicked.connect(
            self.handle_submit
        )

        self.change_profile_button.clicked.connect(
            self.show_profile_selection
        )

        # Selecting an account only highlights it.
        self.profile_list.itemClicked.connect(
            self.select_profile
        )

        if self.setup_mode:
            self.setup_owner_screen()
        else:
            self.show_profile_selection()

    # Generate a circular avatar using the user's initials.
    def create_avatar(self, full_name):

        initials = "".join(
            word[0].upper()
            for word in full_name.split()
            if word
        )[:2]

        colors = [
            "#3985D6",
            "#278B70",
            "#A16CBA",
            "#D18A38",
            "#D15D72",
            "#477A9E"
        ]

        color_index = sum(
            ord(char) for char in full_name
        ) % len(colors)

        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.setBrush(QColor(colors[color_index]))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(2, 2, 60, 60)

        painter.setPen(QColor("white"))

        font = QFont("Arial", 18)
        font.setBold(True)
        painter.setFont(font)

        painter.drawText(
            pixmap.rect(),
            Qt.AlignmentFlag.AlignCenter,
            initials
        )

        painter.end()

        return QIcon(pixmap)

    # Show or hide a form field and its label.
    def _set_field_visible(self, widget, visible):

        widget.setVisible(visible)

        label = self.form.labelForField(widget)

        if label:
            label.setVisible(visible)

    # Initial owner setup.
    def setup_owner_screen(self):

        self.setWindowTitle("Create Owner Account")

        self._set_field_visible(self.name_input, True)
        self._set_field_visible(self.email_input, True)
        self._set_field_visible(self.password_input, True)
        self._set_field_visible(self.confirm_input, True)

        self.profile_list.hide()
        self.selected_profile_label.hide()
        self.change_profile_button.hide()

        self.submit_button.setText(
            "Create Owner Account"
        )

    # Load active user profiles.
    def load_profiles(self):

        self.profiles = get_login_profiles()
        self.profile_list.clear()

        for profile in self.profiles:

            full_name = profile["full_name"]
            email = profile["email"]
            role = profile["role"].capitalize()

            item = QListWidgetItem()

            item.setIcon(
                self.create_avatar(full_name)
            )

            item.setText(
                f"{full_name}\n"
                f"{email}\n"
                f"{role}"
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                profile["id"]
            )

            item.setSizeHint(QSize(0, 82))

            self.profile_list.addItem(item)

    # Display account selection.
    def show_profile_selection(self):

        self.selected_profile_id = None
        self.password_input.clear()

        self.load_profiles()

        self._set_field_visible(self.name_input, False)
        self._set_field_visible(self.email_input, False)
        self._set_field_visible(self.password_input, False)
        self._set_field_visible(self.confirm_input, False)

        self.selected_profile_label.hide()

        self.profile_list.show()
        self.change_profile_button.hide()

        self.submit_button.show()
        self.submit_button.setEnabled(True)
        self.submit_button.setText("Continue")

        self.setWindowTitle("BizPilot AI - Select Account")

        if not self.profiles:

            self.submit_button.setEnabled(False)

            QMessageBox.warning(
                self,
                "No Available Accounts",
                "There are no active user accounts available."
            )

    # Handle account selection.
    def select_profile(self, item):

        # Do not authenticate here.
        # Continue will open the password screen.
        self.selected_profile_id = item.data(
            Qt.ItemDataRole.UserRole
        )

    # Display password screen.
    def show_password_screen(self):

        item = self.profile_list.currentItem()

        if item is None:
            QMessageBox.warning(
                self,
                "Select Account",
                "Please select an account first."
            )
            return

        self.selected_profile_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        selected_profile = next(
            (
                profile
                for profile in self.profiles
                if profile["id"] == self.selected_profile_id
            ),
            None
        )

        if selected_profile is None:

            QMessageBox.warning(
                self,
                "Account Not Found",
                "Please select another account."
            )

            self.show_profile_selection()
            return

        role = selected_profile["role"].capitalize()

        self.selected_profile_label.setText(
            f"{selected_profile['full_name']}\n"
            f"{selected_profile['email']}\n"
            f"{role}"
        )

        self.profile_list.hide()

        self._set_field_visible(
            self.password_input,
            True
        )

        self.selected_profile_label.show()

        self.submit_button.setText("Login")
        self.change_profile_button.show()

        self.password_input.clear()
        self.password_input.setFocus()

        self.setWindowTitle("BizPilot AI - Login")

    # Handle setup and login.
    def handle_submit(self):

        try:

            if self.setup_mode:

                name = self.name_input.text().strip()
                email = self.email_input.text().strip()
                password = self.password_input.text()
                confirmation = self.confirm_input.text()

                if not name:
                    raise ValueError(
                        "Please enter your full name."
                    )

                if not email:
                    raise ValueError(
                        "Please enter your email."
                    )

                if password != confirmation:
                    raise ValueError(
                        "Passwords do not match."
                    )

                create_owner(
                    name,
                    email,
                    password
                )

                QMessageBox.information(
                    self,
                    "Account Created",
                    "Owner account created successfully."
                )

                self.setup_mode = False

                self.name_input.clear()
                self.email_input.clear()
                self.password_input.clear()
                self.confirm_input.clear()

                self.show_profile_selection()
                return

            # First step: account selection screen.
            if self.profile_list.isVisible():

                self.show_password_screen()
                return

            # Second step: authenticate selected account.
            password = self.password_input.text()

            if not password:
                raise ValueError(
                    "Please enter your password."
                )

            if self.selected_profile_id is None:
                raise ValueError(
                    "Please select an account first."
                )

            user = login_user_by_id(
                self.selected_profile_id,
                password
            )

            if user is None:
                raise ValueError(
                    "Incorrect password."
                )

            self.current_user = user

            dialog = self.window()

            if isinstance(dialog, QDialog):
                dialog.accept()

        except Exception as error:

            QMessageBox.warning(
                self,
                "Login Error",
                str(error)
            )

    # Open login dialog.
    def exec_login(self):

        dialog = QDialog()
        dialog.setWindowTitle("BizPilot AI Login")
        dialog.setFixedSize(480, 550)
        dialog.setModal(True)

        layout = QVBoxLayout(dialog)

        self.setParent(dialog)
        layout.addWidget(self)

        result = dialog.exec()

        if result == QDialog.DialogCode.Accepted:
            return self.current_user

        return None
