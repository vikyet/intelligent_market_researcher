# Intelligent Market Researcher

A LangGraph-based agent that researches topics using web search (Tavily) and summarizes findings. The writer node can request additional research when it detects gaps, forming a **researcher → writer** loop until the summary is complete or a maximum round count is reached.

---

## Architecture

High-level components and how they connect:

```mermaid
flowchart LR
    subgraph Frontend
        A[Streamlit app.py]
    end
    subgraph Agent
        B[LangGraph StateGraph]
        C[researcher node]
        D[writer node]
    end
    subgraph External
        E[Tavily API]
        F[OpenAI API]
    end
    A --> B
    B --> C
    B --> D
    C --> E
    D --> F
```

- **Streamlit** (`app.py`) is the UI: one text input and a “Run research” button; it invokes the compiled graph and displays the final summary and optional raw findings.
- **LangGraph** compiles a state machine with two nodes and a conditional edge (see [Data flow](#data-flow)).
- **Researcher** uses the Tavily search tool from `src/agent/tools.py`; **Writer** uses `ChatOpenAI` (e.g. `gpt-4o-mini`) to summarize and decide if more research is needed.

---

## Data flow

End-to-end flow from user query to final summary:

```mermaid
sequenceDiagram
    participant User
    participant App as app.py
    participant Graph as LangGraph
    participant Researcher
    participant Writer
    participant Tavily
    participant OpenAI

    User->>App: Enter query, click Run
    App->>Graph: invoke({ query, research_findings: [], research_rounds: 0 })
    loop researcher → writer [until no gap or max rounds]
        Graph->>Researcher: state
        Researcher->>Tavily: search(query or follow_up_query)
        Tavily-->>Researcher: results text
        Researcher-->>Graph: research_findings, research_rounds
        Graph->>Writer: state
        Writer->>OpenAI: summarize + INFORMATION_MISSING + FOLLOW_UP_QUERY
        OpenAI-->>Writer: SUMMARY / yes|no / query
        Writer-->>Graph: summary, information_missing, follow_up_query
        alt information_missing && follow_up_query && rounds < 5
            Graph->>Researcher: (loop back)
        else done
            Graph-->>App: final state
        end
    end
    App-->>User: Show summary + expandable findings
```

- **State** is a single `AgentState` dict shared by both nodes; each node returns a partial update (e.g. `research_findings`, `summary`, `information_missing`, `follow_up_query`, `research_rounds`).
- The **conditional edge** after the writer decides whether to go back to the researcher or to `END` (see [State machine](#state-machine)).

---

## State machine

The graph is a small state machine: **researcher** → **writer** → conditional edge (back to researcher or end).

```mermaid
stateDiagram-v2
    [*] --> researcher
    researcher --> writer
    writer --> researcher: information_missing && follow_up_query && rounds < 5
    writer --> [*]: else (done)
```

- **Entry**: `researcher`.
- **researcher**: Runs Tavily search with `query` (first time) or `follow_up_query` (on loop). Appends one block of search results to `research_findings` and increments `research_rounds`. Capped at 5 rounds; after that it stops adding new findings and clears `follow_up_query` so the writer cannot loop again.
- **writer**: Concatenates all `research_findings`, sends them to the LLM with the original `query`, and asks for:
  - **SUMMARY**: structured summary.
  - **INFORMATION_MISSING**: yes/no.
  - **FOLLOW_UP_QUERY**: one short search query, or “none”.
- **Conditional edge**: If `information_missing` is true, `follow_up_query` is non-empty, and `research_rounds < 5`, the graph goes back to **researcher**; otherwise it goes to **END**.

---

## Complex logic

### 1. Researcher node

- **Query source**: Uses `state.get("follow_up_query") or state["query"]` so the first round uses the user’s query and later rounds use the writer’s follow-up query.
- **Round cap**: If `research_rounds >= 5`, the node no longer calls Tavily; it just returns the current `research_findings` and clears `follow_up_query` so the writer will not trigger another loop.
- **Accumulation**: Each run appends one Tavily result string to `research_findings`; the writer sees the full list.

### 2. Writer node

- **Structured output**: The LLM is prompted to reply with fixed section headers (`SUMMARY:`, `INFORMATION_MISSING:`, `FOLLOW_UP_QUERY:`). The code parses the response line-by-line:
  - Multi-line **SUMMARY** is collected until the next section.
  - **INFORMATION_MISSING** is true if the line contains “yes” (case-insensitive).
  - **FOLLOW_UP_QUERY** is the rest of the line; if it’s empty or “none”, it’s treated as no follow-up.
- **Fallback**: If the writer says information is missing but does not provide a follow-up query, the code sets `follow_up_query` to the original `query` so the researcher has something to search.

### 3. Routing

- **route_after_writer** reads the updated state (after the writer’s return) and returns `"researcher"` or `"end"`. The graph’s `path_map` maps these to the researcher node and `END`, so the loop is controlled entirely by this condition.

### 4. Env and API keys

- **`.env`** is loaded in `app.py` and `main.py` via `load_dotenv()`. `tools.py` also calls `load_dotenv()` with the project-root `.env` path so Tavily works even when the module is imported from other entry points.
- **OPENAI_API_KEY** and **TAVILY_API_KEY** are read from the environment; no keys are hardcoded.

---

## Project layout

```
intelligent_market_researcher/
├── .cursor/
│   └── rules/
│       └── project-conventions.mdc   # Cursor instructions + README update rule
├── .env                             # API keys (not committed)
├── .env.example
├── .gitignore
├── app.py                           # Streamlit UI
├── main.py                          # CLI entry (alternate)
├── README.md
├── requirements.txt
└── src/
    ├── __init__.py
    └── agent/
        ├── __init__.py
        ├── agent.py                 # Researcher–writer graph + state + nodes
        ├── graph.py                 # Legacy simple graph (research → respond)
        ├── nodes.py                 # Placeholder nodes for graph.py
        └── tools.py                 # Tavily search tool (and raw helper)
```

The main application path is **app.py** → **agent.create_researcher_writer_agent()** → **tools.tavily_search** and **ChatOpenAI** in the writer.

---

## Getting started

1. **Clone and venv**
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure env**
   - Copy `.env.example` to `.env`.
   - Set `OPENAI_API_KEY` and `TAVILY_API_KEY` in `.env`.

3. **Run the app**
   ```bash
   streamlit run app.py
   ```
   Or run the CLI agent:
   ```bash
   python main.py
   ```
   (If using `main.py`, point it at the researcher–writer agent in `src/agent/agent.py` and pass initial state with `query`, `research_findings`, and `research_rounds`.)

4. In the Streamlit UI, enter a research query and click **Run research**. The summary and (optionally) raw findings appear when the graph finishes.

---

## Dependencies

- **langgraph** – state machine and graph execution.
- **langchain-openai** – ChatOpenAI for the writer.
- **langchain-core** – tool decorator and types; kept at `>=0.3.72,<1.0.0` for compatibility with `langchain`.
- **tavily-python** – Tavily search client.
- **python-dotenv** – load `.env`.
- **streamlit** – web UI.
