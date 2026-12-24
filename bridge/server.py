"""
Local FastAPI server so other programs (or NEO later) can talk to the bridge
"""

from __future__ import annotations
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uvicorn


class ChatRequest(BaseModel):
    text: str
    context: Optional[str] = None
    speak: bool = True


class ChatResponse(BaseModel):
    user_text: str
    nomi_reply: str
    spoken: bool


def create_app(bridge) -> FastAPI:
    app = FastAPI(
        title="Nomi Voice Bridge",
        description="Local API that connects voice / text to Nomi.ai",
        version="1.0.0",
    )

    if bridge.config.get("server", {}).get("enable_cors", True):
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.get("/health")
    def health():
        ok = bridge.nomi.health()
        return {"status": "ok" if ok else "nomi_unreachable", "nomi": ok}

    @app.get("/nomis")
    def list_nomis():
        try:
            return {"nomis": bridge.nomi.list_nomis()}
        except Exception as e:
            raise HTTPException(status_code=502, detail=str(e))

    @app.post("/chat", response_model=ChatResponse)
    def chat(req: ChatRequest):
        try:
            reply = bridge.send_to_nomi(req.text, context=req.context)
            spoken = False
            if req.speak:
                bridge.speak(reply)
                spoken = True
            return ChatResponse(
                user_text=req.text,
                nomi_reply=reply,
                spoken=spoken,
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/speak")
    def speak_text(payload: dict):
        text = payload.get("text", "")
        if not text:
            raise HTTPException(status_code=400, detail="text is required")
        bridge.speak(text)
        return {"spoken": True}

    return app


def run_server(bridge, host: str = "0.0.0.0", port: int = 8765):
    app = create_app(bridge)
    print(f"[Server] Starting on http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")
