# BACKEND/app/graph/graph.py

from langgraph.graph import StateGraph, START, END
from BACKEND.app.graph.state import ManufacturingState
from BACKEND.app.graph.nodes.requirement_parser_node import requirement_parser_node
from BACKEND.app.graph.nodes.requirement_validator_node import requirement_validator_node
from BACKEND.app.graph.nodes.ask_user_node import ask_user_node
from BACKEND.app.graph.nodes.constraint_checker_node import constraint_checker_node
from BACKEND.app.graph.nodes.hybrid_retrieval_node import hybrid_retrieval_node
from BACKEND.app.graph.nodes.reranker_node import reranker_node
from BACKEND.app.graph.nodes.answer_generation_node import answer_generation_node


# ============================================================
# REQUIREMENT VALIDATION ROUTER
# ============================================================

def route_after_requirement_validation(
    state: ManufacturingState,
) -> str:
    """
    Decide whether the graph should continue to supplier
    qualification or ask the user for missing requirements.

    Routing:

        requirements_complete = True
                    |
                    v
        constraint_checker

        requirements_complete = False
                    |
                    v
                ask_user
    """

    requirements_complete = state.get(
        "requirements_complete",
        False,
    )

    if requirements_complete:
        return "constraint_checker"

    return "ask_user"


# ============================================================
# CONSTRAINT CHECKER ROUTER
# ============================================================

def route_after_constraint_checker(
    state: ManufacturingState,
) -> str:
    """
    Decide whether the graph should perform retrieval.

    If at least one supplier satisfies all deterministic
    business constraints:

        constraint_checker
                |
                v
        hybrid_retrieval
                |
                v
             reranker
                |
                v
        answer_generation

    If no supplier satisfies the requirements:

        constraint_checker
                |
                v
        answer_generation

    The second path intentionally skips retrieval and
    reranking because there are no eligible suppliers
    whose PDF evidence should be retrieved.

    The answer-generation stage can still use:

        - parsed requirements
        - rejected suppliers
        - rejection reasons

    to produce a grounded explanation that no supplier
    satisfies the requirements.
    """

    eligible_supplier_ids = state.get(
        "eligible_supplier_ids",
        [],
    )

    if eligible_supplier_ids:
        return "hybrid_retrieval"

    return "answer_generation"


# ============================================================
# BUILD MANUFACTURING GRAPH
# ============================================================

def build_manufacturing_graph():
    """
    Build and compile the complete AI Manufacturing
    Decision Copilot LangGraph.

    Pipeline:

        START
          |
          v
        Requirement Parser
          |
          v
        Requirement Validator
          |
          +-----------------------------+
          |                             |
          | complete                    | incomplete
          v                             v
        Constraint                   Ask User
        Checker                         |
          |                             |
          +----------------------+      |
          |                      |      |
          | eligible             | none |
          v                      v      v
        Hybrid              Answer Generation
        Retrieval                 |
          |                      |
          v                      |
        Reranker                 |
          |                      |
          +----------+-----------+
                     |
                     v
              Answer Generation
                     |
                     v
                    END
    """

    # ========================================================
    # 1. CREATE STATE GRAPH
    # ========================================================

    workflow = StateGraph(
        ManufacturingState
    )

    # ========================================================
    # 2. REGISTER NODES
    # ========================================================

    workflow.add_node(
        "requirement_parser",
        requirement_parser_node,
    )

    workflow.add_node(
        "requirement_validator",
        requirement_validator_node,
    )

    workflow.add_node(
        "ask_user",
        ask_user_node,
    )

    workflow.add_node(
        "constraint_checker",
        constraint_checker_node,
    )

    workflow.add_node(
        "hybrid_retrieval",
        hybrid_retrieval_node,
    )

    workflow.add_node(
        "reranker",
        reranker_node,
    )

    workflow.add_node(
        "answer_generation",
        answer_generation_node,
    )

    # ========================================================
    # 3. START → REQUIREMENT PARSER
    # ========================================================

    workflow.add_edge(
        START,
        "requirement_parser",
    )

    # ========================================================
    # 4. REQUIREMENT PARSER
    #    →
    #    REQUIREMENT VALIDATOR
    # ========================================================

    workflow.add_edge(
        "requirement_parser",
        "requirement_validator",
    )

    # ========================================================
    # 5. REQUIREMENT VALIDATOR
    #    →
    #    CONDITIONAL ROUTING
    # ========================================================

    workflow.add_conditional_edges(
        "requirement_validator",
        route_after_requirement_validation,
        {
            "constraint_checker":
                "constraint_checker",

            "ask_user":
                "ask_user",
        },
    )

    # ========================================================
    # 6. INCOMPLETE REQUIREMENTS
    #    ASK USER → END
    # ========================================================

    workflow.add_edge(
        "ask_user",
        END,
    )

    # ========================================================
    # 7. CONSTRAINT CHECKER
    #    →
    #    CONDITIONAL ROUTING
    # ========================================================

    workflow.add_conditional_edges(
        "constraint_checker",
        route_after_constraint_checker,
        {
            "hybrid_retrieval":
                "hybrid_retrieval",

            "answer_generation":
                "answer_generation",
        },
    )

    # ========================================================
    # 8. HYBRID RETRIEVAL
    #    →
    #    RERANKER
    # ========================================================

    workflow.add_edge(
        "hybrid_retrieval",
        "reranker",
    )

    # ========================================================
    # 9. RERANKER
    #    →
    #    ANSWER GENERATION
    # ========================================================

    workflow.add_edge(
        "reranker",
        "answer_generation",
    )

    # ========================================================
    # 10. ANSWER GENERATION → END
    # ========================================================

    workflow.add_edge(
        "answer_generation",
        END,
    )

    # ========================================================
    # 11. COMPILE GRAPH
    # ========================================================

    graph = workflow.compile()

    return graph


# ============================================================
# COMPILED GRAPH
# ============================================================

manufacturing_graph = build_manufacturing_graph()


