# Fresh Basket – Vegetable Pickup Agent with Owner Approval

## Objective

Build a command-line assistant that turns a customer's message into a vegetable pickup request, calculates the total, and saves the request after the shop owner approves it.

## How It Works

1. **Extract the order.** The Groq model reads the customer's name, vegetable, weight, and requested pickup date.
2. **Calculate the total.** Python multiplies the weight in kilograms by the vegetable's price per kilogram.
3. **Ask for owner approval.** LangGraph pauses the workflow and displays the order details in the terminal.
4. **Record the decision.** Entering `yes` saves the order to a CSV file. Entering `no` declines the request.

## Project Files

| File | Purpose |
| --- | --- |
| `app.py` | Runs the customer and owner prompts in the terminal. |
| `graph.py` | Defines order extraction, approval, and saving in LangGraph. |
| `tools.py` | Configures the Groq model, defines the menu, and writes approved orders to CSV. |
| `requirements.txt` | Lists the Python dependencies. |
| `.env.example` | Shows how to name the local Groq API key setting. |

## How to Run

Open the folder containing `app.py` and `requirements.txt` in VS Code.

1. Create a `.env` file beside `app.py`. Add your Groq API key using this format:

   ```dotenv
   GROQ_API_KEY=your_groq_api_key
   ```

2. In PowerShell, install the dependencies and start the app:

   ```powershell
   py -3.13 -m pip install -r requirements.txt
   py -3.13 app.py
   ```

3. When you see `Customer (or 'quit'):`, enter a pickup request. Type `quit` to exit.

## Example Run

```text
Customer (or 'quit'): I'm Jenny. I'd like 500 g of carrots for pickup on 24 Dec.
OWNER, approve? Jenny · 0.5 kg of carrots · 24 Dec · Rs 30.00
yes / no: yes
Bot: Confirmed, Jenny! 0.5 kg of carrots for 24 Dec, Rs 30.00.
```

## Saved Orders

Approved requests are written to `data/fresh_basket_orders.csv` with these columns:

```csv
name,item,quantity_kg,date,total
```

The app creates the CSV on the first approved order. Each request contains one vegetable. Prices come from `MENU` in `tools.py`.

## Technologies

Python, LangGraph, Pydantic, LangChain's `ChatGroq` integration, Groq `openai/gpt-oss-120b`, and CSV storage.

Keep your local `.env` and real customer order records out of GitHub.
