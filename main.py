"""Entry point for the LangGraph agent."""

from dotenv import load_dotenv

load_dotenv()

from src.agent.graph import create_graph


def main():
    """Run the agent graph."""
    graph = create_graph()
    # Example: invoke with initial state
    result = graph.invoke({"messages": []})
    print(result)


if __name__ == "__main__":
    main()
