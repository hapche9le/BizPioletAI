
import os
import smtplib
import ssl

from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv(override=True)


def send_email(recipient, subject, body):

    smtp_host = os.getenv("BIZPILOT_SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("BIZPILOT_SMTP_PORT", "587"))

    smtp_username = os.getenv(
        "BIZPILOT_SMTP_USERNAME", ""
    ).strip()

    smtp_password = os.getenv(
        "BIZPILOT_SMTP_PASSWORD", ""
    ).strip()

    sender_email = os.getenv(
        "BIZPILOT_SENDER_EMAIL",
        smtp_username
    ).strip()

    use_ssl = os.getenv(
        "BIZPILOT_SMTP_USE_SSL", "0"
    ).strip() == "1"

    if not smtp_host:
        raise ValueError("SMTP server is not configured.")

    if not smtp_username or not smtp_password:
        raise ValueError("SMTP username or password is missing.")

    if not sender_email:
        raise ValueError("Sender email is not configured.")

    if not recipient or "@" not in recipient:
        raise ValueError("The notification recipient email is invalid.")

    message = EmailMessage()
    message["From"] = sender_email
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)

    context = ssl.create_default_context()

    if use_ssl:
        with smtplib.SMTP_SSL(
            smtp_host,
            smtp_port,
            timeout=30,
            context=context
        ) as server:

            server.login(smtp_username, smtp_password)
            server.send_message(message)

    else:
        with smtplib.SMTP(
            smtp_host,
            smtp_port,
            timeout=30
        ) as server:

            server.ehlo()
            server.starttls(context=context)
            server.ehlo()

            server.login(smtp_username, smtp_password)
            server.send_message(message)

    return True
