import requests

for url in ["http://localhost:8001", "http://localhost:8002", "http://localhost:8003"]:
    r = requests.post(f"{url}/reset-db", timeout=10)
    print(f"{url}: {r.json().get('status')}")
r = requests.post("http://localhost:9000/reset", timeout=5)
print(f"Coordinator: {r.json().get('status')}")
