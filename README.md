# Chatbot Service

## Run the System

Start the chatbot service with:

```bash
uv run python chatbot/main.py
```

---

## Configuration

Set the backend API URL in your `.env` file:

```env
BASE_URL_BE_LOCAL=http://localhost:3000
```

---

## API Endpoint

Send a POST request to:

```
${BASE_URL_BE_LOCAL}/chatbot/ask
```

### Request Body

```json
{
  "query": "Do you have vouchers?"
}
```

### Sample Response

```json
{
  "success": true,
  "message": "Query processed successfully.",
  "data": {
    "type": "SEARCH_CATEGORY",
    "category": "Vouchers",
    "user_query": "Do you have vouchers?",
    "product_results": [],
    "filters": {}
  }
}
```

---

## Supported Topics

The chatbot currently supports queries related to:

* Products
* Orders
* Stores
* Categories
* Vouchers

---

## Example Queries

### Products

* "Show me your coffee menu."
* "Do you have milk tea?"
* "What drinks are available?"
* "Find products under 50,000 VND."

### Orders

* "I want to place an order."
* "Order 2 iced coffees."
* "How can I track my order?"
* "Cancel my current order."

### Stores

* "Where is your nearest store?"
* "Show me stores in District 1."
* "What time does the store open?"
* "Which stores are available?"

### Categories

* "Show me all drink categories."
* "What categories are available?"
* "List your dessert options."

### Vouchers

* "Do you have any vouchers?"
* "Show available promotions."
* "Any discount codes today?"
* "What coupons can I use?"
