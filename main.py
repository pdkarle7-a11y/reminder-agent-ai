from agent import agent_reply

def main():
    print("Your AI Reminder Assistant is running!")
    print("Type 'exit' or 'quit' to stop.\n")

    while True:
        user = input("You: ")

        if user.strip().lower() in ["exit", "quit", "bye"]:
            print("Assistant: Goodbye! 👋")
            break

        response = agent_reply(user)
        print(f"Assistant: {response}\n")

if __name__ == "__main__":
    main()
