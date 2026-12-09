
import sys
import os
import subprocess

from PySide6.QtCore import QTimer, QThread, Signal

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget
)

# Import existing pages.
from pages.dashboard import create_dashboard_page
from pages.products import create_products_page
from pages.invoices import create_invoices_page
from pages.stock_history import create_stock_history_page
from pages.suppliers import create_suppliers_page
from pages.settings import create_settings_page
from pages.users import create_users_page
from pages.login import LoginPage

# Import AI Assistant.
from pages.ai_assistant import AIAssistantPage

from database.connection import initialize_database
from Backend.stock_alerts import check_and_send_low_stock_alerts


# Initialize the existing SQLite database.
initialize_database()


# ============================================================
# APPLICATION SETUP
# ============================================================

app = QApplication(sys.argv)
app.setStyle("Fusion")

app.setStyleSheet("""
    QMainWindow, QWidget {
        background-color: #F5F7FB;
        color: #263449;
        font-family: "Segoe UI";
        font-size: 10pt;
    }

    QLabel {
        color: #263449;
        background: transparent;
    }

    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox,
    QDateEdit, QPlainTextEdit, QTextEdit {
        background-color: white;
        color: #1F2937;
        border: 1px solid #D7DFEA;
        border-radius: 7px;
        padding: 7px;
    }

    QPushButton {
        background-color: #E8F0FE;
        color: #235A9F;
        border: 1px solid #C7D8F2;
        border-radius: 7px;
        padding: 8px 12px;
        font-weight: 600;
    }

    QPushButton:hover {
        background-color: #DCEBFF;
    }

    QTableWidget, QTableView {
        background-color: white;
        color: #233044;
        alternate-background-color: #F7FAFD;
        gridline-color: #E3EAF2;
        border: 1px solid #DCE3EC;
        selection-background-color: #DCEBFF;
        selection-color: #183B63;
    }

    QHeaderView::section {
        background-color: #EEF3F9;
        color: #45556D;
        padding: 8px;
        border: none;
        border-bottom: 1px solid #DCE3EC;
        font-weight: 600;
    }

    QCheckBox {
        color: #263449;
        spacing: 7px;
    }

    QDialog {
        background-color: #F5F7FB;
    }
""")


# ============================================================
# LOGIN
# ============================================================

login_page = LoginPage()

current_user = login_page.exec_login()

if current_user is None:
    sys.exit(0)


# ============================================================
# ROLE-BASED NAVIGATION
# ============================================================

role_pages = {

    "admin": [
        "Dashboard",
        "Products",
        "Invoices",
        "Stock History",
        "Suppliers",
        "Settings",
        "Users",
        "AI Assistant"
    ],

    "manager": [
        "Dashboard",
        "Products",
        "Invoices",
        "Stock History",
        "Suppliers",
        "AI Assistant"
    ],

    "employee": [
        "Dashboard",
        "Products",
        "Stock History",
        "AI Assistant"
    ]
}


menu_items = role_pages.get(
    current_user["role"],
    ["Dashboard"]
)


# ============================================================
# PAGE BUILDERS
# ============================================================

page_builders = {

    "Dashboard": create_dashboard_page,
    "Products": create_products_page,
    "Invoices": create_invoices_page,
    "Stock History": create_stock_history_page,
    "Suppliers": create_suppliers_page,
    "Settings": create_settings_page,
    "Users": create_users_page

}


# ============================================================
# MAIN APPLICATION WINDOW
# ============================================================

window = QMainWindow()

window.setWindowTitle("BizPilot AI")
window.resize(1200, 750)

main_widget = QWidget()

window.setCentralWidget(main_widget)

main_layout = QHBoxLayout(main_widget)

main_layout.setContentsMargins(0, 0, 0, 0)
main_layout.setSpacing(0)


# ============================================================
# SIDEBAR
# ============================================================

sidebar = QWidget()

sidebar.setFixedWidth(230)

sidebar.setStyleSheet("""
    QWidget {
        background-color: #EAF0F7;
        color: #334155;
    }

    QLabel {
        color: #183B63;
        background-color: transparent;
    }
""")

sidebar_layout = QVBoxLayout(sidebar)


# Application logo.
logo = QLabel("BizPilot AI")

logo.setStyleSheet("""
    font-size: 22px;
    font-weight: bold;
    padding: 15px;
    color: #183B63;
""")

sidebar_layout.addWidget(logo)


# Current logged-in user.
user_label = QLabel(
    f"{current_user['full_name']}\n"
    f"{current_user['role'].capitalize()}"
)

user_label.setStyleSheet("""
    padding: 10px 15px;
    color: #64748B;
    font-size: 12px;
""")

sidebar_layout.addWidget(user_label)


# ============================================================
# MAIN CONTENT AREA
# ============================================================

content_area = QWidget()

content_layout = QVBoxLayout(content_area)

content_layout.setContentsMargins(0, 0, 0, 0)

pages = QStackedWidget()


# Create only pages permitted for the logged-in role.
for name in menu_items:

    if name == "AI Assistant":

        page = AIAssistantPage(
            current_user=current_user
        )

    else:
        if name in (
            "Products",
            "Invoices",
            "Stock History",
            "Suppliers",
            "Settings",
            "Users"
        ):
            page = page_builders[name](
                current_user=current_user
            )
        else:
            page = page_builders[name]()

    pages.addWidget(page)


content_layout.addWidget(pages)

main_layout.addWidget(sidebar)
main_layout.addWidget(content_area)


# ============================================================
# NAVIGATION
# ============================================================

nav_buttons = []


# Style the selected navigation button.
def set_nav_button_style(button, active=False):

    if active:

        button.setStyleSheet("""
            QPushButton {
                color: #1D4E89;
                background-color: #DCEBFF;
                border: none;
                border-left: 4px solid #3B82F6;
                text-align: left;
                padding: 12px 15px;
                font-size: 14px;
                font-weight: bold;
            }
        """)

    else:

        button.setStyleSheet("""
            QPushButton {
                color: #46576D;
                background-color: transparent;
                border: none;
                text-align: left;
                padding: 12px 15px;
                font-size: 14px;
            }

            QPushButton:hover {
                background-color: #DCE5F1;
                color: #183B63;
            }
        """)


# Display the selected page.
def change_page(index):

    pages.setCurrentIndex(index)

    # Refresh the selected page when supported.
    current_page = pages.widget(index)

    if hasattr(current_page, "refresh_data"):

        current_page.refresh_data()

    for i, button in enumerate(nav_buttons):

        set_nav_button_style(
            button,
            active=(i == index)
        )


# Create navigation buttons.
for index, item in enumerate(menu_items):

    button = QPushButton(item)

    nav_buttons.append(button)

    button.clicked.connect(
        lambda checked=False, i=index: change_page(i)
    )

    sidebar_layout.addWidget(button)


sidebar_layout.addStretch()


# ============================================================
# SWITCH ACCOUNT / LOGOUT
# ============================================================

logout_button = QPushButton("Switch Account / Logout")

logout_button.setStyleSheet("""
    QPushButton {
        color: #B91C1C;
        background-color: #FEE2E2;
        border: 1px solid #FECACA;
        padding: 10px;
        margin: 10px;
    }

    QPushButton:hover {
        background-color: #FECACA;
    }
""")


def switch_account():

    try:

        application_path = os.path.abspath(sys.argv[0])

        working_directory = os.path.dirname(
            application_path
        )

        subprocess.Popen(
            [
                sys.executable,
                application_path,
                *sys.argv[1:]
            ],
            cwd=working_directory
        )

        app.quit()

    except Exception as error:

        print(
            f"Unable to restart BizPilot: {error}"
        )


logout_button.clicked.connect(switch_account)

sidebar_layout.addWidget(logout_button)


# ============================================================
# INITIAL PAGE
# ============================================================

change_page(0)


# ============================================================
# LOW-STOCK EMAIL CHECK
# ============================================================

class LowStockAlertWorker(QThread):

    completed = Signal(object)
    failed = Signal(str)

    def run(self):

        try:
            result = check_and_send_low_stock_alerts()
            self.completed.emit(result)

        except Exception as error:
            self.failed.emit(str(error))


low_stock_worker = None


def run_low_stock_check():

    global low_stock_worker

    if (
        low_stock_worker is not None
        and low_stock_worker.isRunning()
    ):
        return

    low_stock_worker = LowStockAlertWorker()

    def handle_completed(result):

        if result["sent"] > 0:

            print(
                f"BizPilot: sent "
                f"{result['sent']} low-stock alert(s)."
            )

        for error in result["errors"]:

            print(
                f"BizPilot email alert error: {error}"
            )

    def handle_failed(error):

        print(
            f"BizPilot low-stock check failed: {error}"
        )

    def clear_worker():

        global low_stock_worker
        low_stock_worker = None

    low_stock_worker.completed.connect(handle_completed)
    low_stock_worker.failed.connect(handle_failed)
    low_stock_worker.finished.connect(clear_worker)
    low_stock_worker.finished.connect(
        low_stock_worker.deleteLater
    )
    low_stock_worker.start()


# Check every 60 seconds while the application is running.
stock_alert_timer = QTimer(window)

stock_alert_timer.timeout.connect(
    run_low_stock_check
)

stock_alert_timer.start(60 * 1000)


# Perform the first check shortly after the window opens.
QTimer.singleShot(
    2000,
    run_low_stock_check
)


# ============================================================
# RUN APPLICATION
# ============================================================

window.show()

sys.exit(app.exec())
