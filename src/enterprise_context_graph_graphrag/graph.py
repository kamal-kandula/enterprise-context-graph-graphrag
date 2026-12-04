"""LangGraph workflow for evidence-grounded context-graph exploration."""
from __future__ import annotations

import os
from typing import Any, TypedDict

from .neo4j_store import Neo4jGraphStore


class ContextState(TypedDict, total=False):
    question: str
    start_entity: str
    max_hops: int
    relation_filter: str | None
    graph_context: dict[str, Any]
    answer: str


def build_context_graph(store: Neo4jGraphStore):
    try:
        from langgraph.graph import END, StateGraph
        from langchain_openai import AzureChatOpenAI
        from langchain_core.prompts import ChatPromptTemplate
    except ImportError as exc:
        raise RuntimeError("GraphRAG workflow requires pip install -e '.[agentic]'") from exc
    endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
    deployment = os.environ.get("AZURE_OPENAI_DEPLOYMENT")
    api_key = os.environ.get("AZURE_OPENAI_API_KEY")
    if not all([endpoint, deployment, api_key]):
        raise RuntimeError("Set Azure OpenAI endpoint, deployment, and API key")
    llm = AzureChatOpenAI(
        azure_endpoint=endpoint, azure_deployment=deployment, api_key=api_key,
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        temperature=0,
    )
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Answer only from the supplied graph facts. Distinguish direct edges from inferred multi-hop relationships. If evidence is missing, say so."),
        ("human", "Question: {question}\nGraph facts: {facts}"),
    ])

    def retrieve(state: ContextState) -> ContextState:
        context = store.neighborhood(
            state["start_entity"], state.get("max_hops", 2), state.get("relation_filter")
        )
        return {"graph_context": context}

    def synthesize(state: ContextState) -> ContextState:
        facts = state.get("graph_context", {})
        response = (prompt | llm).invoke({
            "question": state["question"],
            "facts": str(facts),
        })
        return {"answer": str(response.content).strip()}

    workflow = StateGraph(ContextState)
    workflow.add_node("retrieve_graph_context", retrieve)
    workflow.add_node("synthesize_answer", synthesize)
    workflow.set_entry_point("retrieve_graph_context")
    workflow.add_edge("retrieve_graph_context", "synthesize_answer")
    workflow.add_edge("synthesize_answer", END)
    return workflow.compile()
