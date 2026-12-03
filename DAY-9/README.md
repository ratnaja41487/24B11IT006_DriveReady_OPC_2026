# Fresh Basket — Multi-Agent Telegram Assistant

Fresh Basket is an AI-powered multi-agent Telegram bot built with **LangGraph**, **LangChain**, and **Groq**. It automates customer support, vegetable pricing inquiries, pickup order processing with human-in-the-loop (HITL) owner approval, Google Sheets order logging, automated email invoicing, and marketing copy generation.

## Features

- **Intelligent Request Routing:** Automatically distinguishes between customer inquiries/orders and shop owner commands.
- **Sales & Support Agent:** Answers questions about vegetable prices, store hours, and shop policies using tool-calling and a local **ChromaDB** vector store for FAQs.
- **Human-in-the-Loop (HITL) Order Approval:** Pauses graph execution (`langgraph.types.interrupt`) when a complete order is placed and sends interactive **Approve / Decline** inline buttons directly to the shop owner on Telegram.
- **Operations & Invoicing:** Upon owner approval, logs the order to **Google Sheets** (with an automatic fallback to a local `data/orders.csv` file) and emails an invoice to the owner via Gmail SMTP.
- **Marketing Agent:** Generates short, engaging Instagram promotional posts for the owner without inventing unauthorized prices or offers.

## Architecture & Workflow

The application is orchestrated as a stateful graph in `team.py`:

```text
                       ┌──────────────┐
                       │    START     │
                       └──────┬───────┘
                              │
                              ▼
                       ┌──────────────┐
                       │  supervisor  │
                       └──────┬───────┘
                              │
              ┌───────────────┴───────────────┐
              ▼                               ▼
       ┌─────────────┐                 ┌─────────────┐
       │    sales    │                 │  marketing  │
       └──────┬──────┘                 └──────┬──────┘
              │                               │
      (Complete Order?)                       ▼
       ┌──────┴──────┐                 ┌─────────────┐
       │ No          │ Yes             │     END     │
       ▼             ▼                 └─────────────┘
┌─────────────┐ ┌────────────────┐
│     END     │ │ owner_approval │ (Telegram Inline Buttons)
└─────────────┘ └───────┬────────┘
                        │
                ┌───────┴───────┐
                │ Approved      │ Declined
                ▼               ▼
         ┌─────────────┐ ┌─────────────┐
         │ operations  │ │   decline   │
         └──────┬──────┘ └──────┬──────┘
                │               │
                ▼               ▼
         ┌─────────────┐ ┌─────────────┐
         │     END     │ │     END     │
         └─────────────┘ └─────────────┘
```

---

## Project Structure

| File | Description |
| :--- | :--- |
| `bot.py` | Entry point. Handles Telegram polling, user messages, owner inline button callbacks, and async graph execution. |
| `team.py` | Defines `TeamState`, the supervisor router, conditional edges, and compiles the LangGraph workflow with `InMemorySaver`. |
| `agents.py` | Contains the node implementations (`sales`, `marketing`, `owner_approval`, `operations`, `decline`) and Pydantic schemas for order extraction. |
| `tools.py` | Configures the Groq LLM (`openai/gpt-oss-120b`), ChromaDB FAQ collection, pricing/hours tools, Google Sheets integration, CSV fallback, and Gmail SMTP emailer. |
| `requirements.txt` | Lists all Python dependencies required to run the bot. |
| `.gitignore` | Excludes sensitive credentials (`.env`, `credentials.json`), logs (`team.log`), and local data (`data/`) from version control. |

---

## Prerequisites

- **Python 3.10+**
- **Telegram Bot Token** (from [@BotFather](https://t.me/BotFather))
- **Groq API Key** (from [Groq Console](https://console.groq.com/))
- **Google Cloud Service Account** with Google Sheets API enabled (`credentials.json`)
- **Gmail Account** with an [App Password](https://myaccount.google.com/apppasswords) enabled for SMTP invoicing

---

## Installation & Setup

### 1. Clone the Repository & Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Create a `.env` file in the root directory and populate it with your credentials:

```env
GROQ_API_KEY=your_groq_api_key
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
OWNER_CHAT_ID=your_numeric_telegram_chat_id
SHEET_ID=your_google_spreadsheet_id
GMAIL_ADDRESS=your_sender_gmail@gmail.com
GMAIL_APP_PASSWORD=your_16_char_gmail_app_password
OWNER_EMAIL=owner_recipient_email@gmail.com
```

> **Tip:** You can find your `OWNER_CHAT_ID` by starting the bot and sending the `/myid` command on Telegram.

### 3. Google Sheets Setup
1. Place your Google Service Account key file in the root directory and name it `credentials.json`.
2. Share your target Google Sheet (matching `SHEET_ID`) with the `client_email` found inside `credentials.json`, granting it **Editor** access.

---

## Running the Bot

Start the Telegram bot locally:

```bash
python bot.py
```

Logs will be streamed to the console and saved to `team.log`.

---

## Usage Examples

### Customer Interactions
- **Check Prices:** *"How much is 500g of carrots?"*
- **Store Hours & FAQs:** *"Are you open on Sunday? Do you accept UPI?"*
- **Place an Order:** *"Hi, I'm Rahul. I'd like to order 2 kg of tomatoes for pickup tomorrow."*
  - *The bot will calculate the total, notify the owner with Approve/Decline buttons, and confirm once approved.*

### Shop Owner Commands
Messages sent from `OWNER_CHAT_ID` (or prefixed with `Owner:`) are routed by the supervisor:
- **Generate Marketing Copy:** *"Write a post about fresh morning arrivals of organic tomatoes and carrots."*
- **Test Customer Flow:** Send a standard order message to test the sales and approval pipeline.

---

## Security Notice

Never commit `.env` or `credentials.json` to public repositories. Ensure both files remain listed in `.gitignore` and rotate any API keys, bot tokens, or app passwords immediately if they are ever exposed.
