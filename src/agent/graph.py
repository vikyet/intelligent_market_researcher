"""LangGraph workflow definition."""

from langgraph.graph import StateGraph, END

from .nodes import research_node, respond_node


def create_graph():
    """Build and compile the agent graph."""
    workflow = StateGraph(dict)

    # Add nodes
    workflow.add_node("research", research_node)
    workflow.add_node("respond", respond_node)

    # Set entry and define edges
    workflow.set_entry_point("research")
    workflow.add_edge("research", "respond")
    workflow.add_edge("respond", END)

    return workflow.compile()
