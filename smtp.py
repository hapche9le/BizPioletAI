import os
import smtplib
import ssl
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv(override=True)

username = os.getenv("BIZPILOT_SMTP_USERNAME", "devolper066@gmail.com").strip()
password = os.getenv("BIZPILOT_SMTP_PASSWORD", "zijpaafegjtqmtjv").strip()
sender = os.getenv("BIZPILOT_SENDER_EMAIL", username).strip()

# Send to your own email for testing
recipient = username

message = EmailMessage()
message["Subject"] = "BizPilot AI - SMTP Test"
message["From"] = sender
message["To"] = recipient
message.set_content(
    "Congratulations! Your BizPilot AI email notification system works."
)

try:
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
        server.ehlo()
        server.starttls(context=ssl.create_default_context())
        server.ehlo()
        server.login(username, password)
        server.send_message(message)

    print("SUCCESS: Test email sent!")

except Exception as e:
    print("FAILED:", type(e).__name__, str(e))