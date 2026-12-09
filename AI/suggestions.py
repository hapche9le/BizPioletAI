
from Backend.auth import get_authenticated_user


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


def get_suggestions(authenticated_user_id):
    """
    Return suggested questions according to the logged-in role.
    """

    role = get_authenticated_user(
        authenticated_user_id
    )["role"]

    return ROLE_SUGGESTIONS.get(
        role,
        ROLE_SUGGESTIONS["employee"]
    )
