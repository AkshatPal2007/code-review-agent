"""
LangGraph workflow definition.
Wires all nodes together into a stateful, cyclical graph with conditional edges.

Graph Flow:
  START → planner → prioritizer → analyzer ⟲ (loop) → security → summarizer → END
"""

from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes.planner import planner_node
from agent.nodes.prioritizer import prioritizer_node
from agent.nodes.analyzer import analyzer_node
from agent.nodes.security import security_node
from agent.nodes.summarizer import summarizer_node


def should_continue_analyzing(state: AgentState) -> str:
    """
    Conditional edge: decide whether to continue the analyzer loop
    or move to the security node.
    """
    idx = state.get("current_file_index", 0)
    total = len(state.get("prioritized_files", []))

    if idx < total:
        return "analyzer"  # More files to analyze
    else:
        return "security"  # All files done — move to security scan


def build_graph() -> StateGraph:
    """Build and compile the code review agent graph."""

    workflow = StateGraph(AgentState)

    # Add all nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("prioritizer", prioritizer_node)
    workflow.add_node("analyzer", analyzer_node)
    workflow.add_node("security", security_node)
    workflow.add_node("summarizer", summarizer_node)

    # Wire edges
    workflow.set_entry_point("planner")
    workflow.add_edge("planner", "prioritizer")
    workflow.add_edge("prioritizer", "analyzer")

    # Conditional loop: analyzer → analyzer OR analyzer → security
    workflow.add_conditional_edges(
        "analyzer",
        should_continue_analyzing,
        {
            "analyzer": "analyzer",
            "security": "security",
        },
    )

    workflow.add_edge("security", "summarizer")
    workflow.add_edge("summarizer", END)

    return workflow.compile()


# Pre-compiled graph instance
graph = build_graph()
