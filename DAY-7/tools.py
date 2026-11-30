import csv
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()  # Reads GROQ_API_KEY from your local .env file

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0.2,
    max_retries=3,
)

# Prices in rupees per kilogram
MENU = {
    "tomatoes": 40,
    "onions": 35,
    "potatoes": 30,
    "carrots": 60,
    "cucumbers": 45,
    "green beans": 80,
}

ORDER_FILE = Path(__file__).resolve().parent / "data" / "fresh_basket_orders.csv"
ORDER_FIELDS = ["name", "item", "quantity_kg", "date", "total"]


def save_order(order: dict, path: str | Path = ORDER_FILE) -> None:
    """Append one approved vegetable pickup order to the CSV file."""
    csv_path = Path(path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    needs_header = not csv_path.exists() or csv_path.stat().st_size == 0

    with csv_path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=ORDER_FIELDS)
        if needs_header:
            writer.writeheader()
        writer.writerow(order)
