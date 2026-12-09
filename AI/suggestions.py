
ROLE_SUGGESTIONS = {

    "employee": [
        "Which products are currently low in stock?",
        "Do we have enough stock for a specific product?",
        "Show me the latest stock movements.",
        "Which products had the most outgoing stock?"
    ],

    "manager": [
        "Give me an overview of the current inventory.",
        "Which products should we restock first?",
        "How many invoices are pending review?",
        "Show me our supplier activity."
    ],

    "admin": [
        "Give me an overview of the business inventory.",
        "Which products need urgent restocking?",
        "Summarize our invoice statuses.",
        "Which suppliers have the highest confirmed purchases?",
        "Analyze the recent stock movements."
    ]
}


def get_suggestions(current_user):
    """
    Return suggested questions according to the logged-in role.
    """

    if isinstance(current_user, dict):
        role = str(
            current_user.get("role", "employee")
        ).strip().lower()
    else:
        role = "employee"

    return ROLE_SUGGESTIONS.get(
        role,
        ROLE_SUGGESTIONS["employee"]
    )
