"""Agent node logic for the LangGraph workflow."""


def research_node(state: dict) -> dict:
    """Process research step (placeholder for your logic)."""
    messages = state.get("messages", [])
    # Add your research/Tavily logic here
    return {"messages": messages}


def respond_node(state: dict) -> dict:
    """Generate final response (placeholder for your logic)."""
    messages = state.get("messages", [])
    # Add your LLM response logic here
    return {"messages": messages}
