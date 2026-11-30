from typing import Literal

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from tools import MENU, llm, save_order


class Order(BaseModel):
    """A vegetable pickup request extracted from a customer's message."""

    name: str = Field(min_length=1, description="Customer's first name")
    item: Literal[
        "tomatoes", "onions", "potatoes", "carrots", "cucumbers", "green beans"
    ] = Field(description="Vegetable name as listed in the menu")
    quantity_kg: float = Field(
        gt=0,
        allow_inf_nan=False,
        description="Weight in kilograms. Convert grams to kilograms, e.g. 500 g = 0.5 kg.",
    )
    date: str = Field(min_length=1, description="Requested pickup date")


class FreshBasketState(TypedDict, total=False):
    message: str
    order: dict
    approved: bool
    reply: str


extractor = llm.with_structured_output(Order)


def sales(state: FreshBasketState) -> dict:
    order = extractor.invoke([
        (
            "system",
            "Extract one vegetable pickup request for Fresh Basket. "
            "Use the menu names exactly and convert grams to kilograms. "
            "Use only details supplied by the customer.",
        ),
        ("human", state["message"]),
    ])
    total = round(MENU[order.item] * order.quantity_kg, 2)
    return {"order": {**order.model_dump(), "total": total}}


def owner_approval(state: FreshBasketState) -> dict:
    decision = interrupt({
        "question": "Approve this pickup request?",
        "order": state["order"],
    })
    return {"approved": str(decision).strip().lower() in {"yes", "y"}}


def operations(state: FreshBasketState) -> dict:
    order = state["order"]
    save_order(order)

    return {
        "reply": (
            f"Confirmed, {order['name']}! Your pickup is for "
            f"{order['quantity_kg']:g} kg of {order['item']} on {order['date']}. "
            f"Total: ₹{order['total']:.2f}."
        )
    }


def decline(state: FreshBasketState) -> dict:
    return {"reply": "Sorry, the shop couldn't approve this pickup request."}


def after_approval(state: FreshBasketState) -> str:
    return "operations" if state["approved"] else "decline"


builder = StateGraph(FreshBasketState)
builder.add_node("sales", sales)
builder.add_node("owner_approval", owner_approval)
builder.add_node("operations", operations)
builder.add_node("decline", decline)

builder.add_edge(START, "sales")
builder.add_edge("sales", "owner_approval")
builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {"operations": "operations", "decline": "decline"},
)
builder.add_edge("operations", END)
builder.add_edge("decline", END)

graph = builder.compile(checkpointer=InMemorySaver())
