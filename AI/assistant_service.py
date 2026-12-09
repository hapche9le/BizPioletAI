
from AI.gemini_client import GeminiClient
from AI.prompts import SYSTEM_PROMPT
from Backend.ai_context import (
    get_ai_database_context,
    format_ai_database_context
)


class AssistantService:

    def __init__(self, authenticated_user_id=None):

        self.gemini = GeminiClient()
        self.authenticated_user_id = authenticated_user_id

        self.history = []

    def send_message(self, message):

        message = message.strip()

        if not message:
            return ""

        # Retrieve a fresh, read-only database snapshot.
        database_context = get_ai_database_context(
            self.authenticated_user_id
        )

        formatted_context = format_ai_database_context(
            database_context
        )

        # Add the database context to the system instructions.
        system_instruction = (
            SYSTEM_PROMPT
            + "\n\n"
            + formatted_context
        )

        # Keep the previous conversation and add the new message.
        conversation = self.history + [
            {
                "role": "user",
                "parts": [{"text": message}]
            }
        ]

        # Generate the response.
        response = self.gemini.generate_response(
            messages=conversation,
            system_instruction=system_instruction
        )

        # Save messages only after a successful response.
        self.history = conversation + [
            {
                "role": "model",
                "parts": [{"text": response}]
            }
        ]

        return response

    def clear_history(self):

        self.history.clear()
