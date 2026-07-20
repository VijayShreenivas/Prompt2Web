import httpx
import time
import sys

def debug_react_preview():
    base_url = "http://localhost:8000/api/v1"
    
    print("1. Generating React project using Mock provider...")
    payload = {
        "prompt": "Build a React dashboard.",
        "project_type": "react",
        "provider": "mock"
    }
    
    response = httpx.post(f"{base_url}/generate", json=payload, timeout=20.0)
    if response.status_code != 200:
        print(f"❌ Generation failed: {response.text}")
        sys.exit(1)
        
    project = response.json()["project"]
    project_id = project["id"]
    print(f"✅ React project generated! ID: {project_id}")

    print(f"\n2. Starting Vite preview server...")
    start_resp = httpx.post(f"{base_url}/project/{project_id}/preview/start")
    if start_resp.status_code != 200:
        print(f"❌ Start preview failed: {start_resp.text}")
        sys.exit(1)
        
    print(f"Server starting response: {start_resp.json()}")

    print("\n3. Polling preview status...")
    port = None
    for attempt in range(15):
        status_resp = httpx.get(f"{base_url}/project/{project_id}/preview/status")
        data = status_resp.json()
        print(f"  Attempt {attempt + 1}: status = '{data['status']}', port = {data['port']}")
        if data["logs"]:
            print(f"  Logs (last 3): {data['logs'][-3:]}")
            
        if data["status"] == "running":
            port = data["port"]
            print(f"🎉 Vite dev server is running on port {port}!")
            break
            
        if data["status"] == "error":
            print(f"❌ Preview entered ERROR state: {data['error']} / {data['logs']}")
            sys.exit(1)
            
        time.sleep(2.0)
        
    if not port:
        print("❌ Timeout waiting for Vite server to start.")
        sys.exit(1)

    print(f"\n4. Fetching page content directly from http://localhost:{port}/ ...")
    try:
        page_resp = httpx.get(f"http://localhost:{port}/", timeout=5.0)
        print(f"✅ Response code: {page_resp.status_code}")
        print("--- Response HTML Snippet ---")
        print(page_resp.text[:500])
        print("-----------------------------")
    except Exception as e:
        print(f"❌ Connection failed: {e}")

if __name__ == "__main__":
    debug_react_preview()
