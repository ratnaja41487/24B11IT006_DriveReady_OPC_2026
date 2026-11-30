import uuid

from langgraph.types import Command

from graph import graph


def main() -> None:
    while True:
        message = input("\nCustomer (or 'quit'): ").strip()

        if message.lower() == "quit":
            break
        if not message:
            continue

        # Start a new thread for each order and reuse it when resuming.
        config = {"configurable": {"thread_id": str(uuid.uuid4())}}

        try:
            result = graph.invoke({"message": message}, config)

            if result.get("__interrupt__"):
                order = result["__interrupt__"][0].value["order"]

                print(
                    f"OWNER, approve? {order['name']} · "
                    f"{order['quantity_kg']:g} kg of {order['item']} · "
                    f"{order['date']} · Rs {order['total']:.2f}"
                )

                answer = input("Enter yes or no: ").strip().lower()
                while answer not in {"yes", "no"}:
                    answer = input("Please enter yes or no: ").strip().lower()

                result = graph.invoke(Command(resume=answer), config)

            print("Bot:", result["reply"])

        except Exception as exc:
            print("Bot: I couldn't complete that request.")
            print(f"Error: {exc}")


if __name__ == "__main__":
    main()
