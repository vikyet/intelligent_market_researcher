"""LangGraph agent: researcher (Tavily search) + writer (summarize), with conditional loop when info is missing."""

from typing import Literal, TypedDict

from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph

from .tools import tavily_search


class AgentState(TypedDict, total=False):
    """State for the researcher-writer agent."""

    query: str
    research_findings: list[str]
    summary: str
    information_missing: bool
    follow_up_query: str | None
    research_rounds: int


def researcher_node(state: AgentState) -> dict:
    """Run Tavily search using the initial query or writer's follow-up query."""
    query = state.get("follow_up_query") or state["query"]
    max_rounds = 5
    rounds = state.get("research_rounds", 0)
    if rounds >= max_rounds:
        return {
            "research_findings": state["research_findings"],
            "research_rounds": rounds,
            "follow_up_query": None,
        }

    result = tavily_search.invoke({"query": query, "max_results": 8})
    findings = list(state.get("research_findings", []))
    findings.append(result)

    return {
        "research_findings": findings,
        "research_rounds": rounds + 1,
        "follow_up_query": None,
    }


def writer_node(state: AgentState) -> dict:
    """Summarize findings and decide if information is missing (with optional follow-up query)."""
    findings = state.get("research_findings", [])
    if not findings:
        return {
            "summary": "No research findings available yet.",
            "information_missing": True,
            "follow_up_query": state["query"],
        }

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    combined = "\n\n---\n\n".join(findings)

    prompt = """You are a writer summarizing research findings. Your task:

1. Summarize the following research in a clear, structured way (key facts, sources, conclusions).
2. Decide if important information is still MISSING to fully answer the original query. Consider: gaps, conflicting info, outdated or insufficient data.
3. If information is missing, suggest exactly one short follow-up search query to find that information (one line, no explanation).

Original query: {query}

Research findings:
{findings}

Respond in this exact format (keep the labels):
SUMMARY:
<your summary here>

INFORMATION_MISSING: yes or no

FOLLOW_UP_QUERY: <one short search query, or "none" if nothing is missing>
"""

    response = llm.invoke(
        prompt.format(query=state["query"], findings=combined)
    )
    text = response.content.strip()

    summary = ""
    information_missing = False
    follow_up_query = None
    section = None
    buf = []
    for line in text.split("\n"):
        u = line.upper()
        if u.startswith("SUMMARY:"):
            section = "summary"
            buf = [line.split(":", 1)[-1].strip()]
        elif u.startswith("INFORMATION_MISSING:"):
            if section == "summary" and buf:
                summary = "\n".join(buf).strip()
            section = None
            information_missing = "yes" in line.split(":", 1)[-1].strip().lower()
        elif u.startswith("FOLLOW_UP_QUERY:"):
            if section == "summary" and buf:
                summary = "\n".join(buf).strip()
            section = None
            q = line.split(":", 1)[-1].strip()
            if q and q.lower() != "none":
                follow_up_query = q
        elif section == "summary":
            buf.append(line)
    if section == "summary" and buf:
        summary = "\n".join(buf).strip()

    if information_missing and not follow_up_query:
        follow_up_query = state["query"]

    return {
        "summary": summary or "Unable to produce summary.",
        "information_missing": information_missing,
        "follow_up_query": follow_up_query,
    }


def route_after_writer(state: AgentState) -> Literal["researcher", "end"]:
    """Route to researcher for more search or to END."""
    if state.get("information_missing") and state.get("follow_up_query") and state.get("research_rounds", 0) < 5:
        return "researcher"
    return "end"


def create_researcher_writer_agent():
    """Build and compile the researcher -> writer state machine with conditional loop."""
    workflow = StateGraph(AgentState)

    workflow.add_node("researcher", researcher_node)
    workflow.add_node("writer", writer_node)

    workflow.set_entry_point("researcher")
    workflow.add_edge("researcher", "writer")
    workflow.add_conditional_edges(
        "writer",
        route_after_writer,
        path_map={"researcher": "researcher", "end": END},
    )

    return workflow.compile()
