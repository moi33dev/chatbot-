from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

try:
    # Cuando se ejecuta como paquete
    from .chat_db import DEFAULT_CHAT_DB_PATH, add_message, init_chat_db, list_history
    from .intent_classifier import KeywordIntentClassifier
except ImportError:
    # Cuando se ejecuta suelto (ej: `python -m uvicorn app_fastapi:app`)
    from chat_db import DEFAULT_CHAT_DB_PATH, add_message, init_chat_db, list_history
    from intent_classifier import KeywordIntentClassifier



BASE_DIR = Path(__file__).resolve().parent
PANEL_DIR = BASE_DIR / "panel"


app = FastAPI(title="Chatbot Atención al Cliente (spaCy + Reglas)")

# CORS por si abres panel en otro origen.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    user_id: str = Field(default="default")
    message: str


class ChatResponse(BaseModel):
    user_id: str
    intent: str
    response: str
    confidence: float
    matched_keywords: list[str]
    analysis: Dict[str, Any]
    history_id: int


class HistoryResponse(BaseModel):
    user_id: str
    limit: int
    items: list[Dict[str, Any]]


# Inicialización global
classifier = KeywordIntentClassifier()
init_chat_db(os.environ.get("CHAT_DB_PATH", DEFAULT_CHAT_DB_PATH))


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    user_id = (req.user_id or "default").strip() or "default"
    message = req.message

    result = classifier.classify(message)
    db_path = os.environ.get("CHAT_DB_PATH", DEFAULT_CHAT_DB_PATH)

    history_id = add_message(
        user_id=user_id,
        message=message,
        intent=result.intent,
        response=result.response,
        analysis={
            "matched_keywords": result.matched_keywords,
            "analysis": result.analysis,
        },
        db_path=db_path,
    )

    return ChatResponse(
        user_id=user_id,
        intent=result.intent,
        response=result.response,
        confidence=result.confidence,
        matched_keywords=result.matched_keywords,
        analysis=result.analysis,
        history_id=history_id,
    )


@app.get("/history", response_model=HistoryResponse)
def history(user_id: str = "default", limit: int = 30):
    db_path = os.environ.get("CHAT_DB_PATH", DEFAULT_CHAT_DB_PATH)
    items = list_history(user_id=user_id.strip() or "default", limit=limit, db_path=db_path)
    return HistoryResponse(user_id=user_id, limit=limit, items=items)


# --- Panel web independiente (servido por FastAPI) ---

@app.get("/", response_class=HTMLResponse)
def root():
    index_path = PANEL_DIR / "index.html"
    return index_path.read_text(encoding="utf-8")


# Si agregas CSS/JS en el futuro
static_path = PANEL_DIR / "static"
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

