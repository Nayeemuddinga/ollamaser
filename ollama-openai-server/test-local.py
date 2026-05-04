# test-local.py
import requests, json

BASE = "http://localhost:8000"
KEY = "sk-local-123"

headers = {
    "Authorization": f"Bearer {KEY}",
    "Content-Type": "application/json"
}

# Health check
print("🏥 Health:", requests.get(f"{BASE}/health").json())

# Non-streaming test
payload = {
    "model": "fast",
    "messages": [{"role": "user", "content": "Reply with only: TEST_OK"}],
    "stream": False
}
resp = requests.post(f"{BASE}/v1/chat/completions", json=payload, headers=headers)
print("✅ Response:", resp.json()["choices"][0]["message"]["content"].strip())

# Streaming test
payload["stream"] = True
print("🌊 Streaming:", end=" ")
with requests.post(f"{BASE}/v1/chat/completions", json=payload, headers=headers, stream=True) as r:
    for line in r.iter_lines():
        if line and line != b"data: [DONE]":
            try:
                data = json.loads(line.decode()[6:])  # skip "data: "
                content = data.get("choices", [{}])[0].get("delta", {}).get("content", "")
                print(content, end="", flush=True)
            except:
                pass
print("\n✨ Done")

python test-local.py