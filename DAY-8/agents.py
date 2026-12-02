import logging
from typing import Literal, Optional
from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langgraph.types import interrupt
from tools import llm, MENU, get_price, is_open, search_faq, save_order

log = logging.getLogger("team")


class Order(BaseModel):
    name: str = Field(description="Customer's first name")
    item: Literal["tomatoes", "carrots", "potatoes", "onions"] = Field(description="Vegetable item")
    qty_kg: float = Field(description="Weight in kilograms (convert grams to kg, e.g. 500 g = 0.5)", gt=0)
    date: str = Field(description="Pickup date as the customer said it")


class OrderCheck(BaseModel):
    complete: bool = Field(
        description="True only if name, vegetable item, weight in kilograms, and pickup date are ALL given"
    )
    order: Optional[Order] = Field(default=None, description="Fill only when complete is true")


SALES_PROMPT = """You are Sales & Support for Fresh Basket Vegetable Shop.
Use get_price, is_open and search_faq; never guess. Convert grams to kilograms before calling tools.
Customers can request in-store pickup. Delivery availability must be checked with the shop.
If the customer wants to place a pickup order, make sure you have their name, vegetable, weight in kilograms, and pickup date; ask for anything missing.
When a pickup request is complete, tell them the total and that the shop will confirm stock and pickup details.
If a detail is missing from policies, say "I'll check with the shop." Under 60 words."""

sales_agent = create_agent(model=llm, tools=[get_price, is_open, search_faq], system_prompt=SALES_PROMPT)
checker = llm.with_structured_output(OrderCheck)


def sales(state: dict) -> dict:
    result = sales_agent.invoke({"messages": [{"role": "user", "content": state["message"]}]})
    update = {"reply": result["messages"][-1].content, "done": state.get("done", []) + ["sales"]}
    check = checker.invoke(state["message"])
    if check.complete and check.order:
        o = check.order.model_dump()
        total = round(MENU[o["item"]] * o["qty_kg"], 2)
        o["total"] = int(total) if total.is_integer() else total
        update["order"] = o
    log.info("sales: order=%s", update.get("order"))
    return update


def marketing(state: dict) -> dict:
    post = llm.invoke([
        (
            "system",
            "You write short, warm Instagram posts for Fresh Basket Vegetable Shop. "
            "Under 40 words. Never invent prices or offers the owner didn't give.",
        ),
        ("human", state["message"]),
    ]).content
    log.info("marketing: draft post written")
    return {
        "post": post,
        "reply": "Draft post for you to review:\n" + post,
        "done": state.get("done", []) + ["marketing"],
    }


def owner_approval(state: dict) -> dict:
    decision = interrupt({"question": "Approve this pickup order?", "order": state["order"]})
    approved = str(decision).strip().lower() in ("yes", "y")
    log.info("owner_approval: approved=%s", approved)
    return {"approved": approved}


def operations(state: dict) -> dict:
    o = state["order"]
    save_order(o)
    invoice = (
        f"INVOICE · Fresh Basket Vegetable Shop\n"
        f"{o['name']} · {o['qty_kg']} kg x {o['item']} · pickup {o['date']}\n"
        f"Total: Rs {o['total']}"
    )
    log.info("operations: saved and invoiced Rs %s", o["total"])
    return {
        "invoice": invoice,
        "reply": f"Confirmed, {o['name']}! Your pickup details are saved and the shop will confirm stock.\n{invoice}",
        "done": state.get("done", []) + ["operations"],
    }


def decline(state: dict) -> dict:
    log.info("decline: owner said no")
    return {"reply": "Sorry, we can't confirm this pickup request right now. The shop will contact you shortly."}
