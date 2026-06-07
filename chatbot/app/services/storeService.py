import os
import requests
from dotenv import load_dotenv

load_dotenv()

class StoreService:
    def __init__(self):
        base_url = os.getenv("BASE_URL_BE_LOCAL", "http://localhost:5001/api/v1")
        self.stores_api_url = f"{base_url}/stores"

    def get_stores(self) -> dict:
        try:
            response = requests.get(self.stores_api_url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                raw = data.get("data", [])
                stores = raw.get("items", []) if isinstance(raw, dict) else raw
                return {"success": True, "stores": stores}
            return {"success": False, "message": f"API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": str(e)}
