import os
import requests
# pyrefly: ignore [missing-import]
from groq import Groq
from dotenv import load_dotenv
from .orderService import OrderService
from .storeService import StoreService
from .voucherService import VoucherService
from ..config.prompts import INTENT_CLASSIFIER_PROMPT, ANSWER_SYSTEM_PROMPT

load_dotenv()

class ChatbotService:
    """Business‑logic layer for the chatbot.

    Handles LLM processing using Groq and fetches product data from an external API.
    """

    def __init__(self):
        groq_key = os.getenv("GROQ_KEY")
        if groq_key:
            self.client = Groq(api_key=groq_key)
        else:
            self.client = None

        # Use the same model for both intent and answers for accuracy
        self.intent_model = os.getenv("GROQ_INTENT_MODEL", "llama-3.3-70b-versatile")
        self.answer_model = os.getenv("GROQ_ANSWER_MODEL", "llama-3.3-70b-versatile")

        # Simple in-memory cache: {query -> answer}
        self._cache: dict = {}
        self._cache_max = int(os.getenv("CHATBOT_CACHE_MAX", 100))
        
        # External API endpoint for products
        # Using BASE_URL_BE_LOCAL from .env if available
        base_url = os.getenv("BASE_URL_BE_LOCAL", "http://localhost:5001/api/v1")
        self.products_api_url = f"{base_url}/products"
        self.me_api_url = f"{base_url}/auth/profile"
        self.categories_api_url = f"{base_url}/categories"
        self.order_service = OrderService()
        self.store_service = StoreService()
        self.voucher_service = VoucherService()

    def get_user_profile(self, token: str) -> dict:
        """Fetch current user profile from /api/v1/me using Bearer token."""
        try:
            response = requests.get(
                self.me_api_url,
                headers={"Authorization": f"Bearer {token}"},
                timeout=5
            )
            if response.status_code == 200:
                return {"success": True, "profile": response.json().get("data", response.json())}
            return {"success": False, "message": f"API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def get_categories(self) -> dict:
        try:
            response = requests.get(self.categories_api_url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                raw = data.get("data", [])
                categories = raw.get("items", []) if isinstance(raw, dict) else raw
                return {"success": True, "categories": categories}
            return {"success": False, "message": f"API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def get_response(self, message: str) -> dict:
        """Return a simple echo response."""
        return {"answer": f"Echo: {message}"}

    def get_product_info(self, user_query: str) -> dict:
        """Return product information by calling the external products API."""
        try:
            print(f"Calling API: {self.products_api_url} with query: '{user_query}'")
            params = {"limit": 100}
            if user_query:
                params["query"] = user_query
            response = requests.get(self.products_api_url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                
                # Handle the specific structure: {"data": {"items": [...]}}
                products = []
                if isinstance(data, dict):
                    inner_data = data.get('data', {})
                    if isinstance(inner_data, dict):
                        products = inner_data.get('items', [])
                    elif isinstance(inner_data, list):
                        products = inner_data
                    else:
                        products = data.get('products', [])
                elif isinstance(data, list):
                    products = data
                
                return {
                    "products": products[:20],
                    "query": user_query,
                    "count": len(products)
                }
            else:
                return {"error": f"API error: {response.status_code}", "message": f"Failed to fetch products: {response.text[:100]}"}
                
        except Exception as e:
            print(f"Connection Error: {e}")
            return {"error": str(e), "message": "Failed to connect to external product API."}

    # Vietnamese keyword shortcuts to avoid LLM misclassification
    _FOOD_KW  = ["đồ ăn", "món ăn", "thức ăn", "ăn gì", "có ăn", "muốn ăn"]
    _DRINK_KW = ["đồ uống", "nước uống", "uống gì", "có uống", "muốn uống", "thức uống"]
    _ORDER_KW = ["đơn hàng", "kiểm tra đơn", "đơn của tôi", "bao giờ giao", "khi nào tới", "theo dõi đơn"]

    def _extract_filters(self, user_query: str) -> dict:
        """Use LLM to extract filter params from the user query."""
        resp = self.client.chat.completions.create(
            messages=[
                {"role": "system", "content": (
                    "Extract filter criteria from the user query as JSON. "
                    "Return ONLY a JSON object with these optional keys:\n"
                    "- status: one of NEW, PREPARING, DELIVERING, COMPLETED, CANCELLED\n"
                    "- type: one of DINE_IN, DELIVERY, TAKEAWAY\n"
                    "- category: product category name (e.g. Food, Drink, Dessert, Combo)\n"
                    "- max_price: maximum price as integer\n"
                    "- min_price: minimum price as integer\n"
                    "Return {} if no filters found."
                )},
                {"role": "user", "content": user_query},
            ],
            model=self.intent_model,
            max_tokens=60,
        ).choices[0].message.content.strip()
        try:
            import json, re
            match = re.search(r'\{.*\}', resp, re.DOTALL)
            return json.loads(match.group()) if match else {}
        except Exception:
            return {}

    def _keyword_intent(self, query: str):
        q = query.lower()
        if any(k in q for k in self._ORDER_KW):
            return "GET_ORDERS"
        if any(k in q for k in self._FOOD_KW):
            return "SEARCH_CATEGORY Food"
        if any(k in q for k in self._DRINK_KW):
            return "SEARCH_CATEGORY Drink"
        return None

    def process_user_query(self, user_query: str, token: str = None) -> dict:
        if not self.client:
            return {"answer": "Error: GROQ_KEY is not configured in .env"}

        # Cache hit (only for non-authenticated queries)
        cache_key = user_query.strip().lower()
        if not token and cache_key in self._cache:
            print(f"Cache hit: {cache_key}")
            return self._cache[cache_key]

        try:
            llm_text = self._keyword_intent(user_query) or self.client.chat.completions.create(
                messages=[
                    {"role": "system", "content": INTENT_CLASSIFIER_PROMPT},
                    {"role": "user", "content": user_query},
                ],
                model=self.intent_model,
                max_tokens=20,
            ).choices[0].message.content.strip()
            print(f"LLM intent: {llm_text}")

            if "GET_PROFILE" in llm_text:
                if not token:
                    return {"answer": "Please provide your token so I can fetch your profile."}
                result = self.get_user_profile(token)
                if not result["success"]:
                    return {"answer": "I couldn't fetch your profile. Please make sure you're logged in."}
                profile = result["profile"]
                answer = self.client.chat.completions.create(
                    messages=[{"role": "system", "content": ANSWER_SYSTEM_PROMPT}, {"role": "user", "content": f'User asked: "{user_query}"\nData: {profile}'}],
                    model=self.answer_model,
                    max_tokens=300,
                ).choices[0].message.content.strip()
                return {"answer": answer, "profile": profile}

            if "GET_ORDERS" in llm_text:
                if not token:
                    return {"answer": "Please provide your token so I can fetch your orders.", "orders": []}
                result = self.order_service.get_orders(token)
                if not result["success"]:
                    return {"answer": "I couldn't fetch your orders. Please make sure you're logged in.", "orders": []}
                orders = result["orders"]

                # Apply filters
                filters = self._extract_filters(user_query)
                if filters.get("status"):
                    orders = [o for o in orders if o.get("status") == filters["status"]]
                if filters.get("type"):
                    orders = [o for o in orders if o.get("type") == filters["type"]]
                orders_url = f"{os.getenv('BASE_URL_BE_LOCAL', 'http://localhost:5001')}/orders"
                products_url = f"{os.getenv('BASE_URL_BE_LOCAL', 'http://localhost:5001')}/products"
                if orders:
                    status_msg = {
                        "NEW": "is being prepared",
                        "PREPARING": "is being prepared and on its way",
                        "COMPLETED": "has been completed and delivered",
                        "CANCELLED": "was cancelled",
                        "DELIVERING": "is on the way to you",
                    }
                    order_lines = []
                    for o in orders:
                        status = o.get("status", "")
                        desc = status_msg.get(status, status)
                        total = o.get("total", 0)
                        order_type = o.get("type", "")
                        table = f" at table {o['tableNumber']}" if o.get("tableNumber") else ""
                        order_lines.append(f"- Order {desc} ({order_type}{table}), total: {total} VND")
                    context = (
                        f"Found {len(orders)} order(s):\n" +
                        "\n".join(order_lines) +
                        f"\nFor more details: {orders_url}"
                    )
                else:
                    context = f"No orders found. Suggest browsing the menu at {products_url}"
                answer = self.client.chat.completions.create(
                    messages=[{"role": "system", "content": ANSWER_SYSTEM_PROMPT}, {"role": "user", "content": f'User asked: "{user_query}"\nData: {context}'}],
                    model=self.answer_model,
                    max_tokens=300,
                ).choices[0].message.content.strip()
                return {"answer": answer, "orders": orders, "total_amount": sum(o.get("total", 0) for o in orders), "total_items": len(orders)}

            if "GET_CATEGORIES" in llm_text:
                result = self.get_categories()
                if not result["success"]:
                    return {"answer": "I couldn't fetch the categories right now. Please try again later."}
                categories = result["categories"]
                context = "Categories: " + ", ".join([c.get("name", "") for c in categories]) if categories else "No categories found."
                answer = self.client.chat.completions.create(
                    messages=[{"role": "system", "content": ANSWER_SYSTEM_PROMPT}, {"role": "user", "content": f'User asked: "{user_query}"\nData: {context}'}],
                    model=self.answer_model,
                    max_tokens=200,
                ).choices[0].message.content.strip()
                return {"answer": answer, "categories": categories}

            if "GET_STORES" in llm_text:
                result = self.store_service.get_stores()
                if not result["success"]:
                    return {"answer": "I couldn't fetch store information right now. Please try again later."}
                stores = result["stores"]
                context = (
                    f"Found {len(stores)} store(s):\n" +
                    "\n".join([f"- {s.get('name')}: {s.get('address', 'No address')}" for s in stores])
                ) if stores else "No stores found."
                answer = self.client.chat.completions.create(
                    messages=[{"role": "system", "content": ANSWER_SYSTEM_PROMPT}, {"role": "user", "content": f'User asked: "{user_query}"\nData: {context}'}],
                    model=self.answer_model,
                    max_tokens=200,
                ).choices[0].message.content.strip()
                return {"answer": answer, "stores": stores, "total_items": len(stores)}

            if "GET_VOUCHERS" in llm_text:
                result = self.voucher_service.get_vouchers()
                if not result["success"]:
                    return {"answer": "I couldn't fetch vouchers right now. Please try again later."}
                vouchers = result["vouchers"]
                if vouchers:
                    context = f"Found {len(vouchers)} voucher(s):\n" + "\n".join([
                        f"- {v.get('code', 'N/A')}: {v.get('description', '')} (Store: {v.get('storeName', '')})"
                        for v in vouchers
                    ])
                else:
                    context = "No vouchers available at the moment."
                answer = self.client.chat.completions.create(
                    messages=[{"role": "system", "content": ANSWER_SYSTEM_PROMPT}, {"role": "user", "content": f'User asked: "{user_query}"\nData: {context}'}],
                    model=self.answer_model,
                    max_tokens=200,
                ).choices[0].message.content.strip()
                return {"answer": answer, "vouchers": vouchers, "total_items": len(vouchers)}

            category_filter = None
            if llm_text.startswith("SEARCH_CATEGORY"):
                category_filter = llm_text.replace("SEARCH_CATEGORY", "").strip()
                search_term = ""
            elif "SEARCH" in llm_text:
                search_term = llm_text.replace("SEARCH", "").strip()
            elif "PLACE_ORDER" in llm_text:
                products_url = f"{os.getenv('BASE_URL_BE_LOCAL', 'http://localhost:5001')}/products"
                return {"answer": f"To place an order, browse our menu and pick your items here: {products_url}\n\nYou'll need: store, order type (DINE_IN/TAKE_AWAY), table number, and items with quantity."}
            elif "UNCLEAR" in llm_text:
                return {"answer": "Sorry, I didn't quite understand that. Could you please say again or give me more details?"}
            else:
                products_url = f"{os.getenv('BASE_URL_BE_LOCAL', 'http://localhost:5001')}/products"
                answer = self.client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": ANSWER_SYSTEM_PROMPT},
                        {"role": "user", "content": f'{user_query}\n(Products link: {products_url})'},
                    ],
                    model=self.answer_model,
                    max_tokens=150,
                ).choices[0].message.content.strip()
                result = {"answer": answer}
                if len(self._cache) < self._cache_max:
                    self._cache[cache_key] = result
                return result

            api_results = self.get_product_info(search_term)
            if "error" in api_results:
                return {"answer": "I'm sorry, I'm having trouble checking our menu right now."}

            products = api_results.get('products', [])
            if category_filter:
                products = [p for p in products if p.get('category', {}).get('name', '').lower() == category_filter.lower()]

            # Apply additional filters from query
            filters = self._extract_filters(user_query)
            if filters.get("category") and not category_filter:
                products = [p for p in products if p.get('category', {}).get('name', '').lower() == filters["category"].lower()]
            if filters.get("max_price"):
                products = [p for p in products if p.get("basePrice", 0) <= filters["max_price"]]
            if filters.get("min_price"):
                products = [p for p in products if p.get("basePrice", 0) >= filters["min_price"]]

            if products:
                context = f"Found {len(products)} product(s):\n" + "\n".join([
                    f"- {p.get('name')}: {p.get('basePrice')} VND"
                    for p in products
                ])
            elif category_filter:
                products_url = f"{os.getenv('BASE_URL_BE_LOCAL', 'http://localhost:5001')}/products"
                context = f"The store does not currently have any '{category_filter}' items available. You can browse all products at {products_url}"
            else:
                products_url = f"{os.getenv('BASE_URL_BE_LOCAL', 'http://localhost:5001')}/products"
                context = f"No matching products were found. You can browse all products at {products_url}"

            answer = self.client.chat.completions.create(
                messages=[{"role": "system", "content": ANSWER_SYSTEM_PROMPT}, {"role": "user", "content": f'User asked: "{user_query}"\nData: {context}'}],
                model=self.answer_model,
                max_tokens=300,
            ).choices[0].message.content.strip()

            result = {"answer": answer, "products": products, "total_items": len(products)}
            # Only cache if no products involved (pure chat), to avoid stale product data
            return result

        except Exception as e:
            print(f"Processing Error: {e}")
            return {"answer": "I encountered an error while processing your request."}
