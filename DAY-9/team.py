from typing import Literal, Optional, TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from tools import llm
from agents import sales, marketing, owner_approval, operations, decline

class TeamState(TypedDict, total=False):
    message: str
    route: str
    reply: str
    order: Optional[dict]
    approved: bool
    post: str
    invoice: str
    done: list

class Route(BaseModel):
    route: Literal["sales", "marketing"] = Field(
        description="marketing = owner asking to write a post/promo; sales = customer question or vegetable order"
    )

router = llm.with_structured_output(Route)

def supervisor(state: TeamState) -> dict:
    msg = state["message"]
    if msg.startswith("Owner:"):
        res = router.invoke(msg)
        return {"route": res.route}
    return {"route": "sales"}

def after_sales(state: TeamState) -> str:
    return "owner_approval" if state.get("order") else END

def after_approval(state: TeamState) -> str:
    return "operations" if state.get("approved") else "decline"

builder = StateGraph(TeamState)
builder.add_node("supervisor", supervisor)
builder.add_node("sales", sales)
builder.add_node("marketing", marketing)
builder.add_node("owner_approval", owner_approval)
builder.add_node("operations", operations)
builder.add_node("decline", decline)

builder.add_edge(START, "supervisor")
builder.add_conditional_edges("supervisor", lambda s: s["route"], {"sales": "sales", "marketing": "marketing"})
builder.add_edge("marketing", END)
builder.add_conditional_edges("sales", after_sales, {"owner_approval": "owner_approval", END: END})
builder.add_conditional_edges("owner_approval", after_approval, {"operations": "operations", "decline": "decline"})
builder.add_edge("operations", END)
builder.add_edge("decline", END)

graph = builder.compile(checkpointer=InMemorySaver())
