from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from ..services.productService import ChatbotService
from ..constants import StatusCode, Message

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])
service = ChatbotService()
bearer_scheme = HTTPBearer(auto_error=False)


class AskRequest(BaseModel):
    query: str


def ok(data=None, message=Message.SUCCESS):
    return JSONResponse({"status": StatusCode.OK, "data": data, "message": message})


@router.post("/ask", summary="Chat with the AI assistant")
def ask(body: AskRequest, credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)):
    token = credentials.credentials if credentials else None
    result = service.process_user_query(body.query, token=token)
    return ok(result, Message.QUERY_PROCESSED)
