# pyrefly: ignore [missing-import]
from fastapi import FastAPI
from app.routes.chatbotRouter import router as chatbot_router
from app.routes.healthRouter import router as health_router
from app.config.settings import Settings
import os

app = FastAPI(
    title="Chatbot API",
    version="1.0.0",
    swagger_ui_parameters={"persistAuthorization": True},
)

app.include_router(chatbot_router)
app.include_router(health_router)

if __name__ == "__main__":
    # pyrefly: ignore [missing-import]
    import uvicorn
    port = int(os.getenv("PORT", 3000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=Settings.DEBUG)
