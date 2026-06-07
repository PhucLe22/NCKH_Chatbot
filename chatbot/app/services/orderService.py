import os
import requests
from dotenv import load_dotenv

load_dotenv()

class OrderService:
    def __init__(self):
        base_url = os.getenv("BASE_URL_BE_LOCAL", "http://localhost:5001/api/v1")
        self.orders_api_url = f"{base_url}/orders"

    def get_orders(self, token: str) -> dict:
        """Fetch orders for the authenticated user."""
        try:
            response = requests.get(
                self.orders_api_url,
                headers={"Authorization": f"Bearer {token}"},
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                raw = data.get("data", [])
                orders = raw.get("items", []) if isinstance(raw, dict) else raw
                return {"success": True, "orders": orders}
            return {"success": False, "message": f"API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": str(e)}
