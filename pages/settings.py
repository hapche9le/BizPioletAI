
import sqlite3

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QInputDialog,
    QGroupBox,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QComboBox,
    QCheckBox,
    QHBoxLayout,
    QPushButton,
    QMessageBox,
    QLabel
)

from Backend.reset import reset_application_data
from Backend.settings import get_settings, save_settings
from Backend.email_service import send_email
from components.tables import create_page_title


# Sends the test email without blocking the Settings interface.
class EmailTestWorker(QThread):

    finished_successfully = Signal()
    failed = Signal(str)

    def __init__(self, recipient):
        super().__init__()
        self.recipient = recipient

    def run(self):

        try:
            send_email(
                self.recipient,
                "BizPilot AI - Test Email",
                "This is a test email from BizPilot AI.\n\n"
                "If you received this message, your email "
                "configuration is working correctly."
            )

            self.finished_successfully.emit()

        except Exception as error:
            self.failed.emit(str(error))


# Function to create the settings page.
def create_settings_page(current_user=None):

    authenticated_user_id = (
        current_user.get("id")
        if isinstance(current_user, dict)
        else None
    )

    page, layout = create_page_title(
        "Settings",
        "Configure your business and application preferences."
    )

    settings_values = get_settings()

    # --------------------------------------------------------
    # BUSINESS INFORMATION
    # --------------------------------------------------------

    business_group = QGroupBox("Business Information")
    business_form = QFormLayout(business_group)

    business_name = QLineEdit(settings_values["business"])
    business_email = QLineEdit(settings_values["email"])
    business_phone = QLineEdit(settings_values["phone"])

    business_form.addRow("Business Name:", business_name)
    business_form.addRow("Email:", business_email)
    business_form.addRow("Phone:", business_phone)

    layout.addWidget(business_group)

    # --------------------------------------------------------
    # INVENTORY SETTINGS
    # --------------------------------------------------------

    inventory_group = QGroupBox("Inventory Settings")
    inventory_form = QFormLayout(inventory_group)

    threshold = QSpinBox()
    threshold.setRange(1, 10000)
    threshold.setValue(settings_values["threshold"])

    inventory_form.addRow(
        "Default Low Stock Threshold:",
        threshold
    )

    layout.addWidget(inventory_group)

    # --------------------------------------------------------
    # EMAIL NOTIFICATION SETTINGS
    # --------------------------------------------------------

    notification_group = QGroupBox("Email Notifications")
    notification_form = QFormLayout(notification_group)

    notification_email = QLineEdit(
        settings_values["notification_email"]
    )

    notification_email.setPlaceholderText(
        "Enter the email address that receives stock alerts"
    )

    notification_form.addRow(
        "Alert Recipient Email:",
        notification_email
    )

    notification_frequency = QComboBox()

    # Values are stored in hours.
    # Fractional values represent minutes.
    frequency_options = {
        "Every minute": 1 / 60,
        "Every 5 minutes": 5 / 60,
        "Every 10 minutes": 10 / 60,
        "Every 15 minutes": 15 / 60,
        "Every 30 minutes": 30 / 60,
        "Every hour": 1,
        "Every 2 hours": 2,
        "Every 3 hours": 3,
        "Every 6 hours": 6,
        "Every 12 hours": 12,
        "Every 24 hours": 24,
        "Every 2 days": 48,
        "Every 3 days": 72,
        "Every 7 days": 168
    }

    for label, hours in frequency_options.items():
        notification_frequency.addItem(label, hours)

    saved_interval = float(
        settings_values["low_stock_email_interval_hours"]
    )

    saved_index = notification_frequency.findData(saved_interval)

    if saved_index < 0:
        for index in range(notification_frequency.count()):
            option_value = float(
                notification_frequency.itemData(index)
            )

            if abs(option_value - saved_interval) < 0.000001:
                saved_index = index
                break

    if saved_index >= 0:
        notification_frequency.setCurrentIndex(saved_index)

    notification_form.addRow(
        "Reminder Frequency:",
        notification_frequency
    )

    notification_note = QLabel(
        "Low-stock alerts will be sent to this address. "
        "By default, this is the administrator's login email. "
        "Changing it does not change the login email."
    )

    notification_note.setWordWrap(True)
    notification_note.setStyleSheet(
        "color: #64748B; font-size: 9pt;"
    )

    notification_form.addRow(notification_note)

    frequency_description = QLabel(
        "Reminder emails are sent again when a product remains "
        "below its minimum stock level for the selected interval."
    )

    frequency_description.setWordWrap(True)
    frequency_description.setStyleSheet(
        "color: #64748B; font-size: 9pt;"
    )

    notification_form.addRow(frequency_description)

    # --------------------------------------------------------
    # MANUAL EMAIL TEST
    # --------------------------------------------------------

    test_email_button = QPushButton("Send Test Email")

    test_email_status = QLabel(
        "Send a test message manually to verify your SMTP settings."
    )

    test_email_status.setWordWrap(True)
    test_email_status.setStyleSheet(
        "color: #64748B; font-size: 9pt;"
    )

    notification_form.addRow(test_email_button)
    notification_form.addRow(test_email_status)

    email_worker = None

    def handle_test_email():

        nonlocal email_worker

        recipient = notification_email.text().strip()

        if not recipient or "@" not in recipient:
            QMessageBox.warning(
                page,
                "Invalid Email",
                "Enter a valid recipient email address first."
            )
            return

        if email_worker is not None and email_worker.isRunning():
            return

        test_email_button.setEnabled(False)
        test_email_status.setText("Sending test email...")

        email_worker = EmailTestWorker(recipient)

        def email_sent():

            test_email_button.setEnabled(True)

            test_email_status.setText(
                "Test email sent successfully."
            )

            QMessageBox.information(
                page,
                "Email Sent",
                f"Test email sent successfully to:\n{recipient}"
            )

        def email_failed(error):

            test_email_button.setEnabled(True)

            test_email_status.setText(
                "Test email failed. Check your SMTP configuration."
            )

            QMessageBox.warning(
                page,
                "Email Test Failed",
                f"Could not send the test email:\n\n{error}"
            )

        email_worker.finished_successfully.connect(email_sent)
        email_worker.failed.connect(email_failed)

        email_worker.start()

    test_email_button.clicked.connect(handle_test_email)

    layout.addWidget(notification_group)

    # --------------------------------------------------------
    # DISPLAY PREFERENCES
    # --------------------------------------------------------

    display_group = QGroupBox("Display Preferences")
    display_form = QFormLayout(display_group)

    currency = QComboBox()
    currency.addItems(["TND", "EUR", "USD"])
    currency.setCurrentText(settings_values["currency"])

    notifications = QCheckBox(
        "Enable low-stock notifications"
    )

    notifications.setChecked(
        settings_values["notifications"]
    )

    display_form.addRow("Currency:", currency)
    display_form.addRow("Notifications:", notifications)

    layout.addWidget(display_group)

    # --------------------------------------------------------
    # SAVE AND RESET BUTTONS
    # --------------------------------------------------------

    buttons = QHBoxLayout()

    save_button = QPushButton("Save Settings")
    reset_button = QPushButton("Reset")

    buttons.addWidget(save_button)
    buttons.addWidget(reset_button)

    layout.addLayout(buttons)

    # --------------------------------------------------------
    # SAVE SETTINGS
    # --------------------------------------------------------

    def save_settings_page():

        values = {
            "business": business_name.text(),
            "email": business_email.text(),
            "notification_email": notification_email.text(),
            "phone": business_phone.text(),
            "threshold": threshold.value(),
            "currency": currency.currentText(),
            "notifications": notifications.isChecked(),
            "low_stock_email_interval_hours":
                notification_frequency.currentData()
        }

        try:

            save_settings(
                values,
                authenticated_user_id
            )

            QMessageBox.information(
                page,
                "Settings Saved",
                "Your settings have been saved successfully."
            )

        except (ValueError, sqlite3.Error) as error:

            QMessageBox.warning(
                page,
                "Invalid Settings",
                str(error)
            )

    # --------------------------------------------------------
    # DANGER ZONE
    # --------------------------------------------------------

    reset_everything_button = QPushButton(
        "Reset Everything"
    )

    reset_everything_button.setStyleSheet("""
        QPushButton {
            background-color: #FEE2E2;
            color: #B91C1C;
            border: 1px solid #FECACA;
            border-radius: 7px;
            padding: 10px;
            font-weight: bold;
        }

        QPushButton:hover {
            background-color: #FECACA;
        }
    """)

    layout.addWidget(reset_everything_button)

    def handle_reset_everything():

        answer = QMessageBox.question(
            page,
            "Reset Everything",
            "This will permanently delete:\n\n"
            "- All products\n"
            "- All suppliers\n"
            "- All invoices\n"
            "- All stock movements\n"
            "- Saved settings\n\n"
            "A database backup will be created first.\n\n"
            "Do you want to continue?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        confirmation, accepted = QInputDialog.getText(
            page,
            "Final Confirmation",
            "Type RESET to confirm:"
        )

        if not accepted or confirmation.strip() != "RESET":

            QMessageBox.information(
                page,
                "Reset Cancelled",
                "No data was deleted."
            )

            return

        try:

            backup_path = reset_application_data(
                authenticated_user_id
            )

            QMessageBox.information(
                page,
                "Reset Complete",
                "All application data was reset successfully.\n\n"
                f"Your backup is saved at:\n{backup_path}\n\n"
                "Please close and reopen BizPilot AI."
            )

        except Exception as error:

            QMessageBox.critical(
                page,
                "Reset Failed",
                f"Could not reset the application:\n{error}"
            )

    reset_everything_button.clicked.connect(
        handle_reset_everything
    )

    # --------------------------------------------------------
    # RESET FORM VALUES
    # --------------------------------------------------------

    def reset_settings():

        business_name.setText("My Retail Store")
        business_email.clear()

        notification_email.setText(
            settings_values["notification_email"]
        )

        notification_frequency.setCurrentIndex(
            notification_frequency.findData(24)
        )

        business_phone.clear()
        threshold.setValue(10)
        currency.setCurrentText("TND")
        notifications.setChecked(True)

    save_button.clicked.connect(save_settings_page)
    reset_button.clicked.connect(reset_settings)

    return page
