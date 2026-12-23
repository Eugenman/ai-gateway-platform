from fastapi import FastAPI
from pydantic import BaseModel
from typing import Literal

import asyncio

app = FastAPI(
    title="AI Gateway & RAG Platform",
    version="0.1.0",
)

class HealthResponse(BaseModel):
    status: str
    service: str

class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str

class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    model: str | None = None

class ChatResponse(BaseModel):
    id: str
    content: str

@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service="ai-gateway")


async def fake_completion(req: ChatRequest) -> ChatResponse:
    await asyncio.sleep(0.05)
    return ChatResponse(id="stub-1", content=req.messages[-1].content)

@app.post("/v1/chat/completions", response_model=ChatResponse)
async def chat_completions(req: ChatRequest) -> ChatResponse:
    return await fake_completion(req)

if __name__ == "__main__":
    req = ChatRequest(messages=[
        ChatMessage(role="user", content="Привет"),
        ChatMessage(role="assistant", content="Здравствуйте"),
    ])
    print(req.model_dump())
    print(req.model_dump_json())

    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.post("/v1/chat/completions", json=req.model_dump())
    print(response.status_code)
    print(response.json())