from rag import FAQAgent

def main():
    agent = FAQAgent(verbose=False)
    try:
        # Test query
        question = "How can I receive payment on eClinic?"
        print(f"Asking agent: {question}")
        answer = agent.get_answer(question)
        print(f"\nAnswer:\n{answer}")
    finally:
        agent.close()


if __name__ == "__main__":
    main()

