import csv
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
import chromadb
from langchain.tools import tool

load_dotenv()  # reads GROQ_API_KEY from .env
llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0.2, max_retries=3)

# Vegetable prices per kilogram (Rs)
MENU = {
    "tomatoes": 40,
    "carrots": 60,
    "potatoes": 30,
    "onions": 40,
}

# Singular/plural aliases for smoother lookup
ITEM_ALIASES = {
    "tomato": "tomatoes",
    "carrot": "carrots",
    "potato": "potatoes",
    "onion": "onions",
}

HOURS = {
    "monday": "8 am to 8 pm",
    "tuesday": "8 am to 8 pm",
    "wednesday": "8 am to 8 pm",
    "thursday": "8 am to 8 pm",
    "friday": "8 am to 8 pm",
    "saturday": "8 am to 8 pm",
    "sunday": "9 am to 6 pm",
}

FAQS = {
    "pickup": "Customers can request in-store pickup. The shop confirms stock and pickup details.",
    "delivery": "Delivery availability must be checked with the shop.",
    "payment": "We accept UPI and cash at in-store pickup.",
    "stock": "Stock availability is confirmed by the shop after you submit a pickup request.",
    "weight": "Vegetables are priced per kilogram. You can order in grams or kilograms (e.g., 500 g = 0.5 kg).",
    "hours": "In-store pickup is available during shop opening hours.",
}


def save_order(order: dict, path: str = "data/orders.csv") -> None:
    """Append one approved pickup order to the orders file."""
    os.makedirs("data", exist_ok=True)
    is_new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "item", "qty_kg", "date", "total"])
        if is_new:
            writer.writeheader()
        writer.writerow(order)


client = chromadb.PersistentClient(path="data/chroma")
faq = client.get_or_create_collection(name="fresh_basket_faq")
faq.upsert(ids=list(FAQS.keys()), documents=list(FAQS.values()))


@tool
def get_price(item: str, qty_kg: float = 1.0) -> str:
    """Get the total price in rupees for a weight in kilograms of one vegetable.

    Args:
        item: Vegetable name, e.g. "tomatoes", "carrots", "potatoes", or "onions"
        qty_kg: Weight in kilograms (convert grams to kg first, e.g. 500 g = 0.5)
    """
    key = item.lower().strip()
    key = ITEM_ALIASES.get(key, key)
    price = MENU.get(key)
    if price is None:
        return f"'{item}' is not in our current list. We have: {', '.join(MENU)}."
    total = round(price * qty_kg, 2)
    if total.is_integer():
        total = int(total)
    return f"{qty_kg} kg x {key} = Rs {total}"


@tool
def is_open(day: str) -> str:
    """Check Fresh Basket Vegetable Shop's opening hours for a day of the week, e.g. 'sunday'."""
    hours = HOURS.get(day.lower().strip())
    return f"Open {hours} on {day}." if hours else f"'{day}' is not a day of the week."


@tool
def search_faq(question: str) -> str:
    """Search Fresh Basket Vegetable Shop's policies and FAQs: in-store pickup,
    delivery availability, stock confirmation, payment, and weight units.
    Use for any question about rules or policies, not for prices or opening hours."""
    results = faq.query(query_texts=[question], n_results=3)
    return "\n".join(results["documents"][0])
