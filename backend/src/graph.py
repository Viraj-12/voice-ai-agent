"""LangGraph StateGraph connecting Calling, Detail, RAG, Decision, and Human Handoff."""

from typing import Any, Dict
from langgraph.graph import StateGraph, END

from src.state import AgentState
from src.agents.calling_agent import calling_agent_node
from src.agents.detail_agent import detail_agent_node
from src.agents.rag_agent import rag_agent_node
from src.agents.decision_agent import decision_agent_node


def human_handoff_node(state: AgentState) -> Dict[str, Any]:
    """Terminal node for cases escalated to a human operator."""
    transcript = list(state.get("transcript") or [])
    reason = state.get("human_handoff_reason") or state.get("decision_reason") or "Escalated to human."
    transcript.append({"speaker": "human_handoff", "text": f"Escalated to human agent: {reason}"})
    return {
        "needs_human": True,
        "decision": state.get("decision") or "human_handoff",
        "human_handoff_reason": reason,
        "transcript": transcript,
    }


def _route_after_calling(state: AgentState) -> str:
    outcome = state.get("call_outcome", "")
    if outcome in ("confirmed", "rescheduled"):
        return "detail_agent"
    if outcome in ("wrong_key", "no_answer"):
        return "human_handoff"
    # cancelled or opt_out
    return END


def _route_after_detail(state: AgentState) -> str:
    details = state.get("extracted_details") or {}
    decision = state.get("decision")
    if decision in ("cancelled", "opt_out"):
        return END
    if state.get("needs_human"):
        return "human_handoff"
    if details.get("intent") == "question" or details.get("question_asked"):
        return "rag_agent"
    return "decision_agent"


def _route_after_rag(state: AgentState) -> str:
    if state.get("needs_human") or not state.get("rag_found"):
        return "human_handoff"
    return "decision_agent"


def _route_after_decision(state: AgentState) -> str:
    if state.get("needs_human"):
        return "human_handoff"
    return END


def build_voice_agent_graph():
    """Compile and return the LangGraph multi-agent workflow."""
    graph = StateGraph(AgentState)

    graph.add_node("calling_agent", calling_agent_node)
    graph.add_node("detail_agent", detail_agent_node)
    graph.add_node("rag_agent", rag_agent_node)
    graph.add_node("decision_agent", decision_agent_node)
    graph.add_node("human_handoff", human_handoff_node)

    graph.set_entry_point("calling_agent")

    graph.add_conditional_edges(
        "calling_agent",
        _route_after_calling,
        {
            "detail_agent": "detail_agent",
            "human_handoff": "human_handoff",
            END: END,
        },
    )
    graph.add_conditional_edges(
        "detail_agent",
        _route_after_detail,
        {
            "rag_agent": "rag_agent",
            "human_handoff": "human_handoff",
            "decision_agent": "decision_agent",
            END: END,
        },
    )
    graph.add_conditional_edges(
        "rag_agent",
        _route_after_rag,
        {
            "human_handoff": "human_handoff",
            "decision_agent": "decision_agent",
        },
    )
    graph.add_conditional_edges(
        "decision_agent",
        _route_after_decision,
        {
            "human_handoff": "human_handoff",
            END: END,
        },
    )
    graph.add_edge("human_handoff", END)

    return graph.compile()
