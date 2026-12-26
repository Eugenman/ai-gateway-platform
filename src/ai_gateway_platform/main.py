from fastapi import FastAPI
from pydantic import BaseModel
from typing import Literal
from fastapi.responses import StreamingResponse

import asyncio
import httpx
import json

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
    stream: bool = False

class ChatResponse(BaseModel):
    id: str
    content: str

def mock_provider(request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Привет из mock-провайдера",
                    }
                }
            ]
        },
    )


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service="ai-gateway")


async def fake_completion(req: ChatRequest) -> ChatResponse:
    await asyncio.sleep(0.05)
    return ChatResponse(id="stub-1", content=req.messages[-1].content)

async def call_llm(req: ChatRequest) -> ChatResponse:
    transport = httpx.MockTransport(mock_provider)
    async with httpx.AsyncClient(transport=transport, base_url="https://mock.llm") as client:
        response = await client.post("/v1/chat/completions", json=req.model_dump())
        response.raise_for_status()
        data = response.json()
    return ChatResponse(id="mock-1", content=data["choices"][0]["message"]["content"])

@app.post("/v1/chat/completions", response_model=ChatResponse)
async def chat_completions(req: ChatRequest) -> ChatResponse | StreamingResponse:
    if req.stream:
        return StreamingResponse(stream_chat(req), media_type="text/event-stream")
    return await call_llm(req)

async def stream_chat(req: ChatRequest):
    for chunk in ["Привет", " из ", "mock-провайдера"]:
        yield f"data: {json.dumps({'choices': [{'delta': {'content': chunk}}]}, ensure_ascii=False)}\n\n"
        await asyncio.sleep(0.1)
    yield "data: [DONE]\n\n"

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

    stream_response = client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user", "content": "Привет"}], "stream": True},
    )
    print(stream_response.status_code)
    print(stream_response.headers["content-type"])
    print(stream_response.text)