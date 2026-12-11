
from agent.workflow import pharma_app


def main():

    print("\n========== PHARMA AI AGENT ==========")
    print("Educational Medical Information Assistant")
    print("Type 'exit' to close the application.")

    while True:

        user_query = input("\nAsk your medical question: ").strip()

        if user_query.lower() == "exit":
            print("Pharma AI Agent closed.")
            break

        if not user_query:
            print("Please enter a question.")
            continue

        initial_state = {
            "user_query": user_query,
            "condition_name": None,
            "condition_information": None,
            "complications": [],
            "medicines": [],
            "safety_information": [],
            "emergency_information": [],
            "emergency_detected": False,
            "information_found": False,
            "final_response": None
        }

        try:
            result = pharma_app.invoke(initial_state)

            print("\n========== AGENT RESPONSE ==========")
            print(result.get("final_response", "No response generated."))

        except Exception as error:
            print("\nAn error occurred:")
            print(error)


if __name__ == "__main__":
    main()
