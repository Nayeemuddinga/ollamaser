# main.py
import os, json, time, logging
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from dotenv import load_dotenv
import requests

# ─── Logging ────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# ─── Config ─────────────────────────────────────────
load_dotenv()
API_KEYS = [k.strip() for k in os.getenv("API_KEYS", "").split(",") if k.strip()]
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "phi3")
MODEL_FAST = os.getenv("MODEL_FAST", "phi3")
MODEL_SMART = os.getenv("MODEL_SMART", "llama3.1:8b")
RATE_LIMIT = int(os.getenv("RATE_LIMIT", "30"))

# ─── Rate Limiter ───────────────────────────────────
limiter = Limiter(key_func=get_remote_address, default_limits=[f"{RATE_LIMIT}/minute"])
app = FastAPI(title="Private OpenAI API", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ─── CORS (for web UIs later) ───────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Helpers ────────────────────────────────────────
def verify_api_key(auth_header: Optional[str]) -> str:
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Bearer token")
    key = auth_header.split(" ", 1)[1]
    if key not in API_KEYS:
        logger.warning(f"❌ Invalid API key attempt: {key[:8]}...")
        raise HTTPException(status_code=401, detail="Invalid API key")
    return key

def choose_model(requested: str, prompt: str) -> str:
    if requested == "fast": return MODEL_FAST
    if requested == "smart": return MODEL_SMART
    if requested: return requested  # allow direct model name
    # Auto-select by prompt length (simple heuristic)
    return MODEL_SMART if len(prompt) > 200 else MODEL_FAST

def format_ollama_prompt(messages: List[Dict[str, str]]) -> str:
    """Convert OpenAI-style messages to single prompt for Ollama"""
    parts = []
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if role == "system":
            parts.append(f"<<SYS>>\n{content}\n<</SYS>>")
        elif role == "user":
            parts.append(f"USER: {content}")
        elif role == "assistant":
            parts.append(f"ASSISTANT: {content}")
    parts.append("ASSISTANT:")
    return "\n".join(parts)

# ─── Routes ─────────────────────────────────────────
@app.get("/")
@limiter.limit("60/minute")
async def root(request: Request):
    return {
        "service": "Private OpenAI API",
        "status": "online",
        "models": [MODEL_FAST, MODEL_SMART],
        "docs": "/docs"
    }

@app.get("/health")
async def health():
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        return {"status": "ok", "ollama": "connected", "models": r.json().get("models", [])}
    except Exception as e:
        return {"status": "degraded", "error": str(e)}

@app.post("/v1/chat/completions")
@limiter.limit("30/minute")
async def chat_completions(
    request: Request,
    data: dict,
    authorization: Optional[str] = Header(None)
):
    start = time.time()
    api_key = verify_api_key(authorization)
    
    messages = data.get("messages", [])
    if not messages:
        raise HTTPException(400, "Missing 'messages' field")
    
    stream = data.get("stream", False)
    requested_model = data.get("model", "")
    prompt = format_ollama_prompt(messages)
    model = choose_model(requested_model, prompt)
    
    logger.info(f"🔑 {api_key[:8]}... | 🤖 {model} | 📝 prompt_len={len(prompt)} | 🌊 stream={stream}")

    # ─── Streaming Mode ─────────────────────────────
    if stream:
        async def generate():
            try:
                with requests.post(
                    f"{OLLAMA_URL}/api/generate",
                    json={"model": model, "prompt": prompt, "stream": True},
                    stream=True,
                    timeout=120
                ) as r:
                    r.raise_for_status()
                    for line in r.iter_lines(decode_unicode=True):
                        if line:
                            try:
                                chunk = json.loads(line)
                                content = chunk.get("response", "")
                                # OpenAI-compatible SSE format
                                yield f"data: {json.dumps({'choices': [{'delta': {'content': content}}]})}\n\n"
                            except json.JSONDecodeError:
                                continue
                    yield "data: [DONE]\n\n"
            except Exception as e:
                logger.error(f"Stream error: {e}")
                yield f"data: {json.dumps({'error': {'message': str(e)}})}\n\n"
        
        return StreamingResponse(generate(), media_type="text/event-stream")

    # ─── Non-Streaming Mode ─────────────────────────
    try:
        res = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=120
        )
        res.raise_for_status()
        result = res.json()
        latency = time.time() - start
        
        logger.info(f"✅ Completed in {latency:.2f}s | tokens≈{result.get('eval_count', '?')}")
        
        return {
            "id": f"chatcmpl-{int(time.time())}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": result.get("response", "")
                },
                "finish_reason": "stop"
            }],
            "usage": {
                "prompt_tokens": result.get("prompt_eval_count", 0),
                "completion_tokens": result.get("eval_count", 0),
                "total_tokens": result.get("prompt_eval_count", 0) + result.get("eval_count", 0)
            }
        }
    except requests.exceptions.RequestException as e:
        logger.error(f"Ollama error: {e}")
        raise HTTPException(502, f"Ollama unavailable: {e}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(500, f"Internal error: {e}")

# ─── Run ────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False, log_level="info")