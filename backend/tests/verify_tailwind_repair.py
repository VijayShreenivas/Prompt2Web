"""
E2E verification: Generates a fresh React project (via mock provider),
starts the preview, waits for Vite to run, then confirms:
  1. tailwindcss is in node_modules
  2. src/index.css has @tailwind directives
  3. postcss.config.js exists
  4. tailwind.config.js exists
  5. HTTP 200 served from the Vite port
"""
import time, requests, sys, pathlib

BASE_URL = "http://localhost:8000/api/v1"
HEALTH_URL = "http://localhost:8000/health"
GEN_DIR = pathlib.Path(__file__).parent.parent / "generated"


def wait_for_backend(timeout=15):
    for _ in range(timeout):
        try:
            r = requests.get(HEALTH_URL, timeout=2)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(1)
    return False


# ── Wait for backend ──────────────────────────────────────────────────────────
print("Waiting for backend...")
if not wait_for_backend():
    print("❌ Backend not reachable on port 8000")
    sys.exit(1)
print("✅ Backend is up")

# ── Generate a fresh React project ───────────────────────────────────────────
print("\n1. Generating fresh React project...")
gen_resp = requests.post(
    f"{BASE_URL}/generate",
    json={
        "prompt": "Build a modern landing page with a hero section and feature cards using Tailwind CSS utility classes like bg-slate-900 text-white flex grid.",
        "project_type": "react",
        "provider": "mock",
    },
    timeout=30,
)
if gen_resp.status_code != 200:
    print(f"❌ Generation failed: {gen_resp.status_code} {gen_resp.text}")
    sys.exit(1)

resp_data = gen_resp.json()
# Response schema: {success, project: {id, ...}, generation_time_ms}
project_id = resp_data.get("project", {}).get("id") or resp_data.get("project_id")
if not project_id:
    print(f"❌ Could not extract project_id from response: {resp_data}")
    sys.exit(1)
print(f"✅ Generated project: {project_id}")
proj_dir = GEN_DIR / project_id

# ── Start preview ─────────────────────────────────────────────────────────────
print("\n2. Starting Vite preview...")
start_resp = requests.post(f"{BASE_URL}/project/{project_id}/preview/start", timeout=10)
if start_resp.status_code != 200:
    print(f"❌ Start preview failed: {start_resp.status_code} {start_resp.text}")
    sys.exit(1)
print(f"   Start response: {start_resp.json()}")

# ── Poll until running ────────────────────────────────────────────────────────
print("\n3. Polling status...")
port = None
for attempt in range(40):
    time.sleep(3)
    st = requests.get(f"{BASE_URL}/project/{project_id}/preview/status", timeout=5).json()
    status = st.get("status")
    logs = st.get("logs", [])[-2:]
    print(f"   [{attempt+1}] status={status!r}  logs={logs}")
    if status == "running":
        port = st.get("port")
        print(f"\n✅ Vite running on port {port}")
        break
    if status == "error":
        print(f"\n❌ Preview error: {st.get('error')}")
        sys.exit(1)

if not port:
    print("\n❌ Timed out waiting for Vite to start.")
    sys.exit(1)

# ── HTTP check ────────────────────────────────────────────────────────────────
time.sleep(1)
page = requests.get(f"http://localhost:{port}/", timeout=10)
print(f"\n4. HTTP check: {page.status_code}")
assert page.status_code == 200, f"Expected 200, got {page.status_code}"
print("✅ Preview serves HTTP 200")

# ── File checks ───────────────────────────────────────────────────────────────
print("\n5. File checks...")
checks = {
    "tailwindcss in node_modules":    (proj_dir / "node_modules" / "tailwindcss").exists(),
    "postcss in node_modules":        (proj_dir / "node_modules" / "postcss").exists(),
    "autoprefixer in node_modules":   (proj_dir / "node_modules" / "autoprefixer").exists(),
    "tailwind.config.js exists":      (proj_dir / "tailwind.config.js").exists(),
    "postcss.config.js exists":       (proj_dir / "postcss.config.js").exists(),
    "src/index.css exists":           (proj_dir / "src" / "index.css").exists(),
    "@tailwind in src/index.css":     "@tailwind" in (proj_dir / "src" / "index.css").read_text(encoding="utf-8")
                                      if (proj_dir / "src" / "index.css").exists() else False,
    "index.css imported in main.tsx": "index.css" in (proj_dir / "src" / "main.tsx").read_text(encoding="utf-8")
                                      if (proj_dir / "src" / "main.tsx").exists() else False,
}

all_ok = True
for label, result in checks.items():
    icon = "✅" if result else "❌"
    print(f"   {icon} {label}")
    if not result:
        all_ok = False

if all_ok:
    print("\n🎉 All Tailwind checks passed! Preview is fully styled.")
else:
    print("\n❌ Some checks failed.")
    sys.exit(1)
