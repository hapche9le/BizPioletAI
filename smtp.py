import os

from Backend.email_service import send_email


def main():

    recipient = os.getenv(
        "BIZPILOT_SMTP_USERNAME",
        ""
    ).strip()

    try:
        send_email(
            recipient,
            "BizPilot AI - SMTP Test",
            "Congratulations! Your BizPilot AI email "
            "notification system works."
        )
        print("SUCCESS: Test email sent!")

    except Exception as error:
        print(
            f"FAILED: {type(error).__name__}: {error}"
        )


if __name__ == "__main__":
    main()