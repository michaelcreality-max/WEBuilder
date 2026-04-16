from __future__ import annotations

from collections.abc import AsyncGenerator

import torch
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from app.config import get_settings
from app.schemas import GenerateRequest
from app.services.generator import LocalGenerationEngine
from app.training.profiles import list_mode_profiles

settings = get_settings()
app = FastAPI(title="WEBuilder AI Engine", version="1.0.0")
engine = LocalGenerationEngine()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "role": settings.instance_role,
        "device": str(engine.device),
        "gpu_available": torch.cuda.is_available(),
    }


@app.post("/api/v1/generate")
async def generate(request: GenerateRequest):
    response = await engine.generate(request)
    return JSONResponse(response.model_dump())


@app.post("/api/v1/evaluate")
async def evaluate(request: GenerateRequest):
    evaluation = await engine.evaluate_request(request)
    return JSONResponse(evaluation)


@app.post("/api/v1/generate/stream")
async def generate_stream(request: GenerateRequest):
    async def iter_events() -> AsyncGenerator[str, None]:
        async for event in engine.stream_generate(request):
            yield event + "\n"

    return StreamingResponse(iter_events(), media_type="application/x-ndjson")


@app.websocket("/ws/generate")
async def generate_socket(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        payload = await websocket.receive_json()
        request = GenerateRequest(**payload)
        async for event in engine.stream_generate(request):
            await websocket.send_text(event)
    except WebSocketDisconnect:
        return


@app.get("/training/metrics")
async def training_metrics():
    return {"metrics": engine.latest_training_metrics()}


@app.get("/training/profiles")
async def training_profiles():
    return {"profiles": list_mode_profiles()}
