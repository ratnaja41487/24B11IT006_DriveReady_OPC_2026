# Fresh Basket Vegetable Shop — Multi-Agent Assistant

A LangGraph-powered multi-agent assistant for **Fresh Basket Vegetable Shop**. It answers customer questions about vegetable prices, shop hours, and pickup policies, takes vegetable pickup orders with **owner approval** before saving, and drafts short Instagram promotional posts for the shop owner.

---

## How the Files Fit Together

| File | Role | What It Does |
| :--- | :--- | :--- |
| `app.py` | **Entry Point (CLI)** | Starts the interactive chat loop, sends messages into the graph, pauses for owner `yes`/`no` approval on orders, and logs activity to `team.log`. |
| `team.py` | **Workflow Graph** | Defines `TeamState` and the `supervisor` router that decides whether a message goes to `sales`, `marketing`, `owner_approval`, or `FINISH`. |
| `agents.py` | **Team Workers** | Implements the `sales` agent, `marketing` post writer, `owner_approval` interrupt, `operations` (saves order + builds invoice), and `decline` handler. |
| `tools.py` | **Tools & Data** | Configures the Groq LLM (`openai/gpt-oss-120b`), vegetable `MENU` prices, `HOURS`, `FAQS` (stored in ChromaDB), `get_price`, `is_open`, `search_faq`, and `save_order`. |

When you run the app, it also creates:
- `data/orders.csv` — stores every owner-approved pickup order (`name`, `item`, `qty_kg`, `date`, `total`).
- `data/chroma/` — persistent local vector database for FAQ search.
- `team.log` — execution logs for debugging and tracking agent decisions.

---

## How a Message Flows Through the Team

```mermaid
flowchart TD
    A["User Message"] --> B["supervisor"]
    B -->|Customer question or order| C["sales"]
    B -->|Starts with Owner:| D["marketing"]
    B -->|Complete order ready| E["owner_approval"]
    E -->|Owner types yes| F["operations (Save CSV + Invoice)"]
    E -->|Owner types no| G["decline"]
    C --> B
    D --> B
    F --> B
    G --> B
    B -->|Done| H["FINISH"]
```

### Step-by-Step Walkthrough

1. **Supervisor (`team.py`)**: Reads the incoming message and checks what has already been done:
   - If the message starts with `Owner:`, it routes to **marketing**.
   - If it's a customer message, it routes to **sales**.
   - Once **sales** extracts a complete order (`name`, `item`, `qty_kg`, `date`), the supervisor routes to **owner_approval**.
2. **Sales (`agents.py`)**:
   - Uses `get_price`, `is_open`, and `search_faq` to answer questions accurately without guessing.
   - Automatically converts grams to kilograms (for example, `500 g` becomes `0.5 kg`).
   - Checks if all four order fields are present. If anything is missing, it asks the customer instead of creating an incomplete order.
3. **Owner Approval (`agents.py` + `app.py`)**:
   - Pauses execution using LangGraph's `interrupt()` and displays the order summary in the terminal (`OWNER, approve? ... yes / no:`).
   - **If `yes`**: **operations** appends the order to `data/orders.csv` and returns a formatted invoice.
   - **If `no`**: **decline** politely informs the customer that the pickup request could not be confirmed.
4. **Marketing (`agents.py`)**:
   - Writes a short Instagram post (under 40 words) using only the details the owner provided.

---

## Setup and Running

### 1. Install Dependencies

```bash
pip install langchain langchain-groq langgraph chromadb pydantic python-dotenv
```

### 2. Add Your Groq API Key

Create a `.env` file in the same folder as the scripts:

```env
GROQ_API_KEY=your_groq_api_key_here
```

### 3. Start the Assistant

```bash
python app.py
```

Type `quit` at any time to exit.

---

## Example Prompts to Try

- **Price check:** `How much does 1 kg of tomatoes cost?`
- **Shop hours:** `Are you open on Sunday?`
- **Policy question:** `Do you deliver to my area?`
- **Complete pickup order (with gram conversion):** `I'm Jenny. I'd like to pick up 500 g of carrots on 24 Dec.`
- **Owner marketing request:** `Owner: Write a post about fresh organic tomatoes arriving this morning.`

---

## Customizing for Your Shop

- **Add or update vegetables and prices:** Edit `MENU` and `ITEM_ALIASES` in `tools.py`, and add the new vegetable names to the `Literal[...]` list in `Order.item` inside `agents.py`.
- **Update opening hours:** Edit the `HOURS` dictionary in `tools.py`.
- **Update shop policies:** Edit `FAQS` in `tools.py` (ChromaDB updates automatically on the next run).
