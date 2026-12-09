from Backend.email_service import send_email

recipient = "devolper066@gmail.com"

send_email(
    recipient,
    "BizPilot AI Test",
    "Success! BizPilot AI email notifications are working."
)

print("Email sent successfully!")