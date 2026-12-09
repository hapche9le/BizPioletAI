
import html
import re

from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QTextBrowser,
    QLineEdit,
    QPushButton,
    QLabel,
    QFrame
)

from AI.assistant_service import AssistantService
from AI.suggestions import get_suggestions


class GeminiWorker(QThread):

    response_ready = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, assistant, message):
        super().__init__()

        self.assistant = assistant
        self.message = message

    def run(self):

        try:
            response = self.assistant.send_message(
                self.message
            )

            self.response_ready.emit(response)

        except Exception as error:
            self.error_occurred.emit(str(error))


class AIAssistantPage(QWidget):

    def __init__(self, current_user=None):
        super().__init__()

        self.current_user = current_user

        self.assistant = AssistantService(
            authenticated_user_id=(
                current_user.get("id")
                if isinstance(current_user, dict)
                else None
            )
        )

        self.worker = None

        self.setup_ui()

    def setup_ui(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        # Header
        header_layout = QHBoxLayout()

        title_layout = QVBoxLayout()

        title = QLabel("BizPilot AI Assistant")
        title.setStyleSheet("""
            font-size: 23px;
            font-weight: bold;
            color: #183B63;
        """)

        subtitle = QLabel(
            "Your intelligent business assistant"
        )
        subtitle.setStyleSheet("""
            color: #8491A3;
            font-size: 12px;
        """)

        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)

        header_layout.addLayout(title_layout)
        header_layout.addStretch()

        self.clear_button = QPushButton("Clear Chat")
        self.clear_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: white;
                color: #64748B;
                border: 1px solid #D8E0EA;
                border-radius: 7px;
                padding: 9px 14px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #F1F5F9;
                color: #183B63;
            }

            QPushButton:disabled {
                color: #A0AAB8;
            }
        """)

        self.clear_button.clicked.connect(
            self.clear_conversation
        )

        header_layout.addWidget(self.clear_button)

        main_layout.addLayout(header_layout)

        # Chat container
        chat_frame = QFrame()
        chat_frame.setObjectName("chatFrame")
        chat_frame.setStyleSheet("""
            QFrame#chatFrame {
                border: 1px solid #DCE3EC;
                border-radius: 12px;
                background-color: #FFFFFF;
            }
        """)

        chat_layout = QVBoxLayout(chat_frame)
        chat_layout.setContentsMargins(12, 12, 12, 12)

        self.chat_display = QTextBrowser()
        self.chat_display.setOpenExternalLinks(False)
        self.chat_display.setOpenLinks(False)
        self.chat_display.setStyleSheet("""
            QTextBrowser {
                border: none;
                background-color: #FFFFFF;
                color: #263445;
                font-size: 13px;
                padding: 8px;
                selection-background-color: #DCEBFF;
            }
        """)

        self.chat_display.document().setDefaultStyleSheet("""
            body {
                font-family: Arial;
                font-size: 13px;
                color: #263445;
            }

            h1 {
                color: #183B63;
                font-size: 21px;
                margin-top: 12px;
                margin-bottom: 8px;
            }

            h2 {
                color: #244F7D;
                font-size: 18px;
                margin-top: 12px;
                margin-bottom: 7px;
            }

            h3 {
                color: #315F91;
                font-size: 15px;
                margin-top: 10px;
                margin-bottom: 6px;
            }

            p {
                margin-top: 5px;
                margin-bottom: 8px;
                line-height: 1.4;
            }

            strong {
                color: #183B63;
            }

            ul, ol {
                margin-left: 15px;
                margin-top: 5px;
                margin-bottom: 8px;
            }

            li {
                margin-bottom: 4px;
            }

            code {
                background-color: #EEF2F7;
                color: #315F91;
                padding: 3px;
            }

            pre {
                background-color: #F1F5F9;
                color: #263445;
                padding: 10px;
            }

            blockquote {
                background-color: #F0F6FF;
                border-left: 3px solid #3985D6;
                padding: 8px;
                color: #49627E;
            }

            a {
                color: #3985D6;
            }

            table {
                border-collapse: collapse;
                margin-top: 8px;
                margin-bottom: 10px;
            }

            th {
                background-color: #EAF2FC;
                color: #183B63;
                padding: 7px;
                border: 1px solid #D8E3F0;
            }

            td {
                padding: 7px;
                border: 1px solid #D8E3F0;
            }
        """)

        chat_layout.addWidget(self.chat_display)

        main_layout.addWidget(chat_frame, 1)

        # Suggested questions
        suggestion_title = QLabel("Suggested questions")
        suggestion_title.setStyleSheet("""
            font-size: 12px;
            font-weight: bold;
            color: #64748B;
            margin-top: 4px;
        """)

        main_layout.addWidget(suggestion_title)

        self.suggestions_layout = QGridLayout()
        self.suggestions_layout.setSpacing(8)

        suggestions = get_suggestions(
            self.current_user.get("id")
            if isinstance(self.current_user, dict)
            else None
        )

        for index, suggestion in enumerate(suggestions):

            suggestion_button = QPushButton(suggestion)

            suggestion_button.setCursor(
                Qt.CursorShape.PointingHandCursor
            )

            suggestion_button.setMinimumHeight(38)

            suggestion_button.setStyleSheet("""
                QPushButton {
                    background-color: #EEF4FC;
                    color: #315F91;
                    border: 1px solid #D5E3F4;
                    border-radius: 7px;
                    padding: 7px 10px;
                    text-align: left;
                    font-size: 11px;
                    font-weight: 500;
                }

                QPushButton:hover {
                    background-color: #DCEBFF;
                    border-color: #A9C8EE;
                }

                QPushButton:disabled {
                    color: #9CA3AF;
                    background-color: #F3F4F6;
                }
            """)

            suggestion_button.clicked.connect(
                lambda checked=False, text=suggestion:
                self.insert_suggestion(text)
            )

            row = index // 2
            column = index % 2

            self.suggestions_layout.addWidget(
                suggestion_button,
                row,
                column
            )

        main_layout.addLayout(
            self.suggestions_layout
        )

        # Message input
        input_layout = QHBoxLayout()

        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText(
            "Ask BizPilot anything..."
        )
        self.message_input.setMinimumHeight(45)
        self.message_input.setStyleSheet("""
            QLineEdit {
                background-color: white;
                border: 1px solid #D8E0EA;
                border-radius: 8px;
                padding: 10px;
                font-size: 13px;
            }

            QLineEdit:focus {
                border: 1px solid #3985D6;
            }
        """)

        self.message_input.returnPressed.connect(
            self.send_message
        )

        self.send_button = QPushButton("Send")
        self.send_button.setMinimumHeight(45)
        self.send_button.setMinimumWidth(90)
        self.send_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.send_button.setStyleSheet("""
            QPushButton {
                background-color: #3985D6;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 18px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #286FB9;
            }

            QPushButton:disabled {
                background-color: #A8BED7;
            }
        """)

        self.send_button.clicked.connect(
            self.send_message
        )

        input_layout.addWidget(self.message_input, 1)
        input_layout.addWidget(self.send_button)

        main_layout.addLayout(input_layout)

        # Status
        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("""
            color: #8491A3;
            font-size: 11px;
        """)

        main_layout.addWidget(self.status_label)

        self.show_welcome_message()

    # Convert Markdown into safe Qt-rendered HTML.
    def markdown_to_html(self, markdown_text):

        document = QTextDocument()

        document.setDefaultStyleSheet("""
            body {
                font-family: Arial;
                font-size: 13px;
                color: #263445;
            }

            h1, h2, h3 {
                color: #183B63;
            }

            strong {
                color: #183B63;
            }

            code {
                background-color: #EEF2F7;
                color: #315F91;
            }

            pre {
                background-color: #F1F5F9;
                padding: 10px;
            }

            blockquote {
                background-color: #F0F6FF;
                border-left: 3px solid #3985D6;
                padding: 8px;
            }

            table {
                border-collapse: collapse;
            }

            th {
                background-color: #EAF2FC;
                color: #183B63;
                padding: 7px;
                border: 1px solid #D8E3F0;
            }

            td {
                padding: 7px;
                border: 1px solid #D8E3F0;
            }
        """)

        document.setMarkdown(markdown_text)

        rendered_html = document.toHtml()

        # Extract only the body content.
        match = re.search(
            r"<body[^>]*>(.*?)</body>",
            rendered_html,
            re.DOTALL | re.IGNORECASE
        )

        if match:
            return match.group(1)

        return html.escape(markdown_text)

    # Add an AI message with Markdown formatting.
    def append_ai_message(self, response):

        formatted_response = self.markdown_to_html(
            response
        )

        self.chat_display.append(f"""
            <table width="100%" cellspacing="0" cellpadding="0">
                <tr>
                    <td>
                        <div style="
                            background-color: #F5F8FC;
                            border: 1px solid #E1E9F2;
                            border-radius: 10px;
                            padding: 12px;
                            margin-top: 12px;
                            margin-bottom: 12px;
                        ">
                            <p style="
                                color: #26865B;
                                font-weight: bold;
                                font-size: 13px;
                            ">
                                ✦ BizPilot AI
                            </p>

                            {formatted_response}

                            <p style="
                                color: #94A3B8;
                                font-size: 10px;
                            ">
                                AI-generated response
                            </p>
                        </div>
                    </td>
                </tr>
            </table>
        """)

        self.scroll_to_bottom()

    # Add a user message.
    def append_user_message(self, message):

        safe_message = html.escape(message)
        safe_message = safe_message.replace(
            "\n", "<br>"
        )

        self.chat_display.append(f"""
            <table width="100%" cellspacing="0" cellpadding="0">
                <tr>
                    <td align="right">
                        <table cellspacing="0" cellpadding="0">
                            <tr>
                                <td style="
                                    background-color: #EAF3FF;
                                    border: 1px solid #D5E5F7;
                                    border-radius: 10px;
                                    padding: 11px;
                                ">
                                    <p style="
                                        color: #315F91;
                                        font-weight: bold;
                                        font-size: 12px;
                                    ">
                                        You
                                    </p>

                                    <p style="color: #263445;">
                                        {safe_message}
                                    </p>
                                </td>
                            </tr>
                        </table>
                    </td>
                </tr>
            </table>
        """)

        self.scroll_to_bottom()

    def scroll_to_bottom(self):

        scrollbar = self.chat_display.verticalScrollBar()

        scrollbar.setValue(
            scrollbar.maximum()
        )

    def insert_suggestion(self, suggestion):

        self.message_input.setText(suggestion)
        self.message_input.setFocus()
        self.message_input.setCursorPosition(
            len(suggestion)
        )

    def show_welcome_message(self):

        self.append_ai_message(
            """# Welcome to BizPilot AI!

Hello! I'm your intelligent business assistant.

I can help you with:

- **Inventory:** Monitor products and stock levels.
- **Suppliers:** Find and review supplier information.
- **Invoices:** Understand invoice data.
- **Business insights:** Analyze your business performance.

What would you like to explore today?"""
        )

    def send_message(self):

        message = self.message_input.text().strip()

        if not message:
            return

        if self.worker and self.worker.isRunning():
            return

        self.append_user_message(message)

        self.message_input.clear()

        self.set_loading(True)

        self.worker = GeminiWorker(
            self.assistant,
            message
        )

        self.worker.response_ready.connect(
            self.handle_response
        )

        self.worker.error_occurred.connect(
            self.handle_error
        )

        self.worker.finished.connect(
            self.worker.deleteLater
        )

        self.worker.start()

    def handle_response(self, response):

        self.append_ai_message(response)

        self.set_loading(False)

    def handle_error(self, error):

        safe_error = html.escape(error)

        self.chat_display.append(f"""
            <div style="
                background-color: #FFF1F0;
                border: 1px solid #F4C7C3;
                border-radius: 9px;
                padding: 10px;
                margin-top: 10px;
                margin-bottom: 10px;
            ">
                <b style="color: #D9534F;">
                    ⚠ Assistant Error
                </b>
                <p style="color: #8D3530;">
                    {safe_error}
                </p>
            </div>
        """)

        self.scroll_to_bottom()
        self.set_loading(False)

    def set_loading(self, loading):

        self.send_button.setDisabled(loading)
        self.message_input.setDisabled(loading)
        self.clear_button.setDisabled(loading)

        for index in range(
            self.suggestions_layout.count()
        ):

            widget = self.suggestions_layout.itemAt(
                index
            ).widget()

            if widget:
                widget.setDisabled(loading)

        if loading:

            self.send_button.setText("Sending...")
            self.status_label.setText(
                "✦ BizPilot AI is thinking..."
            )

        else:

            self.send_button.setText("Send")
            self.status_label.setText("Ready")
            self.message_input.setFocus()

    def clear_conversation(self):

        if self.worker and self.worker.isRunning():
            return

        self.assistant.clear_history()
        self.chat_display.clear()

        self.show_welcome_message()

        self.status_label.setText(
            "Conversation cleared"
        )
