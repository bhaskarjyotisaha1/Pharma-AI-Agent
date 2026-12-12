
from langgraph.graph import StateGraph, START, END

from agent.state import PharmaAgentState

from agent.nodes import (
    query_analysis_node,
    condition_analysis_node,
    pharmaceutical_information_node,
    safety_analysis_node,
    database_retrieval_node,
    generate_response_node
)


def create_pharma_workflow():

    workflow = StateGraph(PharmaAgentState)

    # Register all six nodes
    workflow.add_node(
        "query_analysis",
        query_analysis_node
    )

    workflow.add_node(
        "condition_analysis",
        condition_analysis_node
    )

    workflow.add_node(
        "pharmaceutical_information",
        pharmaceutical_information_node
    )

    workflow.add_node(
        "safety_analysis",
        safety_analysis_node
    )

    workflow.add_node(
        "database_retrieval",
        database_retrieval_node
    )

    workflow.add_node(
        "generate_response",
        generate_response_node
    )

    # Define execution order
    workflow.add_edge(START, "query_analysis")

    workflow.add_edge(
        "query_analysis",
        "condition_analysis"
    )

    workflow.add_edge(
        "condition_analysis",
        "pharmaceutical_information"
    )

    workflow.add_edge(
        "pharmaceutical_information",
        "safety_analysis"
    )

    workflow.add_edge(
        "safety_analysis",
        "database_retrieval"
    )

    workflow.add_edge(
        "database_retrieval",
        "generate_response"
    )

    workflow.add_edge(
        "generate_response",
        END
    )

    return workflow.compile()


pharma_app = create_pharma_workflow()
