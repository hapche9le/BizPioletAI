
from AI.assistant_service import AssistantService


def main():

    try:
        assistant = AssistantService()

        print("Gemini connection initialized!")
        print("Type 'exit' to stop.\n")

        while True:

            message = input("You: ").strip()

            if message.lower() == "exit":
                break

            if not message:
                continue

            response = assistant.send_message(message)

            print("\nBizPilot AI:", response, "\n")

    except Exception as error:
        print("\nConnection failed:")
        print(error)


if __name__ == "__main__":
    main()
