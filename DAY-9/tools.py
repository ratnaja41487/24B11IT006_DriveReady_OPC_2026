import csv, logging, os, smtplib
from email.message import EmailMessage
import chromadb
import gspread
from dotenv import load_dotenv
from langchain.tools import tool
from langchain_groq import ChatGroq

load_dotenv()
log = logging.getLogger("team")

llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0.2, max_retries=3)

# Fresh Basket prices per kg (in Rs)
MENU = {
    "tomatoes": 40,
    "carrots": 60,
    "potatoes": 35,
    "onions": 45,
}

HOURS = {
    "monday": "8 am to 8 pm",
    "tuesday": "8 am to 8 pm",
    "wednesday": "8 am to 8 pm",
    "thursday": "8 am to 8 pm",
    "friday": "8 am to 8 pm",
    "saturday": "8 am to 8 pm",
    "sunday": "9 am to 2 pm",
}

FAQS = {
    "pickup": "Customers can request in-store pickup. We confirm stock and pickup timing with you.",
    "delivery": "Delivery availability depends on your area and must be checked with the shop.",
    "payment": "We accept UPI and cash at pickup.",
    "freshness": "All vegetables are sourced fresh every morning.",
    "discounts": "Bulk-order discounts need the owner's approval.",
}

client = chromadb.PersistentClient(path="data/chroma")
faq = client.get_or_create_collection(name="fresh_basket_faq")
faq.upsert(ids=list(FAQS.keys()), documents=list(FAQS.values()))

@tool
def get_price(vegetable: str, weight_kg: float = 1.0) -> str:
    """Get the total price in rupees for a weight in kilograms of one vegetable.
    Convert grams to kilograms before calling (e.g. 500 g = 0.5 kg).
    """
    price = MENU.get(vegetable.lower().strip())
    if price is None:
        return f"'{vegetable}' is not in our list. We have: {', '.join(MENU)}."
    total = round(price * weight_kg, 2)
    return f"{weight_kg} kg of {vegetable} = Rs {total}"

@tool
def is_open(day: str) -> str:
    """Check Fresh Basket's opening hours for a day of the week, e.g. 'sunday'."""
    hours = HOURS.get(day.lower().strip())
    return f"Open {hours} on {day}." if hours else f"'{day}' is not a day of the week."

@tool
def search_faq(question: str) -> str:
    """Search Fresh Basket policies and FAQs: pickup, delivery, payment, freshness, and discounts."""
    results = faq.query(query_texts=[question], n_results=3)
    return "\n".join(results["documents"][0])

def save_order_csv(order: dict, path: str = "data/orders.csv") -> None:
    os.makedirs("data", exist_ok=True)
    is_new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "vegetable", "weight_kg", "date", "total"])
        if is_new:
            writer.writeheader()
        writer.writerow(order)

gc = gspread.service_account(filename="credentials.json")
sheet = gc.open_by_key(os.environ["SHEET_ID"]).sheet1

def save_order(order: dict) -> None:
    row = [order["name"], order["vegetable"], order["weight_kg"], order["date"], order["total"]]
    try:
        sheet.append_row(row)
        log.info("sheets: row added for %s", order["name"])
    except Exception:
        log.exception("Sheets failed; saved to CSV instead")
        save_order_csv(order)

def send_email(to: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = os.environ["GMAIL_ADDRESS"], to, subject
    msg.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(os.environ["GMAIL_ADDRESS"], os.environ["GMAIL_APP_PASSWORD"])
            server.send_message(msg)
        log.info("gmail: sent '%s'", subject)
    except Exception:
        log.exception("Email failed")
