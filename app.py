"""Streamlit frontend for the Intelligent Market Researcher agent."""

from dotenv import load_dotenv

load_dotenv()

import streamlit as st

from src.agent.agent import create_researcher_writer_agent

st.set_page_config(
    page_title="Intelligent Market Researcher",
    page_icon="🔍",
    layout="centered",
)

st.title("🔍 Intelligent Market Researcher")
st.markdown(
    "Enter a research question below. The agent will search the web (Tavily), "
    "summarize findings, and automatically run more searches if it detects gaps."
)

query = st.text_input(
    "Research query",
    placeholder="e.g. Latest market trends for AI coding assistants in 2025",
    label_visibility="collapsed",
)

if st.button("Run research", type="primary", use_container_width=True):
    if not query.strip():
        st.warning("Please enter a research query.")
        st.stop()

    with st.spinner("Researching… (searching and summarizing; may take 30–60 seconds)"):
        try:
            agent = create_researcher_writer_agent()
            result = agent.invoke({
                "query": query.strip(),
                "research_findings": [],
                "research_rounds": 0,
            })
        except ValueError as e:
            st.error(str(e))
            st.info("Add your API keys to the `.env` file (OPENAI_API_KEY, TAVILY_API_KEY).")
            st.stop()
        except Exception as e:
            st.error(f"Something went wrong: {e}")
            st.stop()

    st.success("Done!")

    st.subheader("Summary")
    st.markdown(result.get("summary", "_No summary produced._"))

    rounds = result.get("research_rounds", 0)
    if rounds:
        st.caption(f"Completed in {rounds} research round(s).")

    with st.expander("View raw research findings"):
        findings = result.get("research_findings", [])
        for i, block in enumerate(findings, 1):
            st.markdown(f"**Round {i}**")
            st.text(block[:2000] + ("…" if len(block) > 2000 else ""))
            if i < len(findings):
                st.divider()
