import os
import requests
from dotenv import load_dotenv

load_dotenv()

class VoucherService:
    def __init__(self):
        base_url = os.getenv("BASE_URL_BE_LOCAL", "http://localhost:5001/api/v1")
        self.stores_api_url = f"{base_url}/stores"
        self.promotions_api_url = f"{base_url}/promotions/available"

    def get_vouchers(self) -> dict:
        try:
            # Step 1: get all stores
            res = requests.get(self.stores_api_url, timeout=5)
            if res.status_code != 200:
                return {"success": False, "message": f"Failed to fetch stores: {res.status_code}"}
            raw = res.json().get("data", [])
            stores = raw.get("items", []) if isinstance(raw, dict) else raw
            if not stores:
                return {"success": True, "vouchers": []}

            # Step 2: fetch promotions for each store
            vouchers = []
            for store in stores:
                store_id = store.get("id")
                r = requests.get(self.promotions_api_url, params={"storeId": store_id}, timeout=5)
                if r.status_code == 200:
                    data = r.json().get("data", [])
                    items = data.get("items", []) if isinstance(data, dict) else data
                    for v in items:
                        v["storeName"] = store.get("name")
                    vouchers.extend(items)

            return {"success": True, "vouchers": vouchers}
        except Exception as e:
            return {"success": False, "message": str(e)}
