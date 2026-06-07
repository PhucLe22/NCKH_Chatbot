import os
# pyrefly: ignore [missing-import]
import jwt
from dotenv import load_dotenv

load_dotenv()

SECRET = os.getenv("JWT_ACCESS_SECRET")

class AuthService:
    def decode_token(self, token: str) -> dict:
        """Decode a JWT access token and return its payload."""
        try:
            payload = jwt.decode(token, SECRET, algorithms=["HS256"])
            return {"success": True, "data": payload}
        except jwt.ExpiredSignatureError:
            return {"success": False, "message": "Token has expired"}
        except jwt.InvalidTokenError as e:
            return {"success": False, "message": f"Invalid token: {str(e)}"}

    def get_user_from_request(self, request) -> dict:
        """Extract and decode token from request body or Authorization header."""
        token = None

        # Try request body first
        body = request.get_json(silent=True) or {}
        token = body.get("token")

        # Fallback to Authorization header
        if not token:
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:]

        if not token:
            return {"success": False, "message": "No token provided"}

        return self.decode_token(token)
