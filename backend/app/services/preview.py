"""
Preview Manager — handles executing background processes for React previews.
Runs npm install, launches npm run dev, detects port, and shuts down safely.
"""
from __future__ import annotations

import logging
import os
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger("prompt2web.services.preview")


class PreviewInstance:
    """Manages the process lifecycle of a single React project's preview server."""

    def __init__(self, project_id: str, project_dir: Path):
        self.project_id = project_id
        self.project_dir = project_dir
        self.status = "idle"  # idle | installing | compiling | running | error
        self.port: Optional[int] = None
        self.logs: List[str] = []
        self.process: Optional[subprocess.Popen] = None
        self.thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.error: Optional[str] = None

    def add_log(self, msg: str):
        cleaned = msg.strip()
        if cleaned:
            # Strip ANSI escape sequences
            ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
            cleaned_no_ansi = ansi_escape.sub('', cleaned)
            if cleaned_no_ansi:
                self.logs.append(cleaned_no_ansi)
                logger.info(f"[Preview {self.project_id}] {cleaned_no_ansi}")

    def start(self):
        """Spawns a background thread to launch npm and Vite."""
        if self.status in ("installing", "compiling", "running"):
            logger.info(f"Preview already active for {self.project_id} in state: {self.status}")
            return

        self._stop_event.clear()
        self.logs = []
        self.port = None
        self.error = None
        self.status = "installing"
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        try:
            # 1. Check if package.json exists
            pkg_json = self.project_dir / "package.json"
            if not pkg_json.exists():
                self.status = "error"
                self.error = "package.json missing in project folder."
                self.add_log("Error: package.json missing in project folder.")
                return

            # 1.5. Ensure standard React/Vite boilerplate files exist
            self._ensure_boilerplate()
            self._ensure_package_json_dependencies()

            # 2. Run npm install if node_modules is missing or required packages are absent
            node_modules = self.project_dir / "node_modules"
            plugin_react_dir = node_modules / "@vitejs" / "plugin-react"
            tailwindcss_dir = node_modules / "tailwindcss"

            needs_install = False
            if not node_modules.exists():
                self.add_log("node_modules folder not found. Running 'npm install'...")
                needs_install = True
            elif not plugin_react_dir.exists():
                self.add_log("Required package @vitejs/plugin-react is missing. Running 'npm install' to repair...")
                needs_install = True
            elif not tailwindcss_dir.exists():
                self.add_log("Required package tailwindcss is missing. Running 'npm install' to repair...")
                needs_install = True

            if needs_install:
                # Run npm install
                p = subprocess.Popen(
                    ["npm", "install"],
                    cwd=str(self.project_dir),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    shell=True
                )
                
                while p.poll() is None:
                    if self._stop_event.is_set():
                        p.terminate()
                        return
                    line = p.stdout.readline()
                    if line:
                        self.add_log(line)
                
                if p.returncode != 0:
                    self.status = "error"
                    self.error = f"npm install failed with return code {p.returncode}"
                    self.add_log(self.error)
                    return
                self.add_log("npm install completed.")

            # 2.5 Verify node_modules/@vitejs/plugin-react exists
            if not plugin_react_dir.exists():
                self.status = "error"
                self.error = "Missing required package: '@vitejs/plugin-react' in node_modules."
                self.add_log(f"Error: {self.error}")
                return

            # 3. Launch Vite server
            self.status = "compiling"
            self.add_log("Starting Vite development server...")

            # Run npm run dev with random port assignment (port 0)
            self.process = subprocess.Popen(
                ["npm", "run", "dev", "--", "--port", "0", "--strictPort", "false", "--host", "localhost"],
                cwd=str(self.project_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                shell=True
            )

            # Define port matching regex pattern
            # Vite typically logs: "  ➜  Local:   http://localhost:5174/" or "http://127.0.0.1:5173/"
            port_pattern = re.compile(r"Local:\s+http://(?:localhost|127\.0\.0\.1):(\d+)")
            ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

            # Continuously monitor stdout for port detection and status update
            while True:
                if self._stop_event.is_set():
                    self._terminate_process()
                    self.status = "idle"
                    return

                p = self.process
                if not p:
                    break

                if p.poll() is not None:
                    break

                line = p.stdout.readline()
                if line:
                    cleaned_line = ansi_escape.sub('', line)
                    self.add_log(cleaned_line)
                    match = port_pattern.search(cleaned_line)
                    if match:
                        self.port = int(match.group(1))
                        self.status = "running"
                        self.add_log(f"Vite dev server is ready! Port detected: {self.port}")
                else:
                    time.sleep(0.1)

            if self._stop_event.is_set():
                self.status = "idle"
                return

            if self.process and self.process.returncode is not None and self.process.returncode != 0:
                self.status = "error"
                self.error = f"Vite server exited unexpectedly with return code {self.process.returncode}"
                self.add_log(self.error)

        except Exception as e:
            if self._stop_event.is_set():
                self.status = "idle"
                return
            self.status = "error"
            self.error = str(e)
            self.add_log(f"Internal Preview error: {str(e)}")
            logger.exception("Preview failure occurred.")

    def _terminate_process(self):
        """Safely kills the subprocess and all descendant child processes."""
        if not self.process:
            return

        self.add_log("Terminating Vite dev server process...")
        try:
            if os.name == "nt":
                # On Windows: Terminate the entire process tree using taskkill
                subprocess.run(
                    f"taskkill /F /T /PID {self.process.pid}",
                    shell=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
            else:
                # On Unix: Terminate process
                self.process.terminate()
        except Exception as e:
            logger.error(f"Failed to kill process PID {self.process.pid}: {e}")
        finally:
            self.process = None

    def _ensure_boilerplate(self):
        """Ensures index.html, vite.config.ts, and main.tsx exist to prevent Vite 404s."""
        src_dir = self.project_dir / "src"
        src_dir.mkdir(parents=True, exist_ok=True)

        # 1. index.html
        index_html = self.project_dir / "index.html"
        if not index_html.exists():
            self.add_log("index.html missing. Writing fallback index.html...")
            index_html.write_text("""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Generated React App</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>""", encoding="utf-8")

        # 2. vite.config.ts
        vite_config = self.project_dir / "vite.config.ts"
        if not vite_config.exists():
            self.add_log("vite.config.ts missing. Writing fallback vite.config.ts...")
            vite_config.write_text("""import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig({
  plugins: [react()]
});""", encoding="utf-8")

        # 3. src/main.tsx
        main_tsx = src_dir / "main.tsx"
        if not main_tsx.exists():
            self.add_log("src/main.tsx missing. Writing fallback src/main.tsx...")
            main_tsx.write_text("""import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);""", encoding="utf-8")
        else:
            # Check if main.tsx imports index.css
            content = main_tsx.read_text(encoding="utf-8")
            if "index.css" not in content:
                self.add_log("src/main.tsx is missing index.css import. Injecting import...")
                main_tsx.write_text("import './index.css';\n" + content, encoding="utf-8")

        # 4. src/index.css
        index_css = src_dir / "index.css"
        if not index_css.exists():
            self.add_log("src/index.css missing. Writing fallback src/index.css with Tailwind...")
            index_css.write_text("""@tailwind base;
@tailwind components;
@tailwind utilities;

body { margin: 0; background: #0f0f1a; color: #e2e8f0; }""", encoding="utf-8")
        else:
            # Check if it has Tailwind directives
            content = index_css.read_text(encoding="utf-8")
            if "@tailwind" not in content:
                self.add_log("Tailwind directives missing in src/index.css. Prepending...")
                index_css.write_text("""@tailwind base;
@tailwind components;
@tailwind utilities;

""" + content, encoding="utf-8")

        # 5. src/App.tsx
        app_tsx = src_dir / "App.tsx"
        if not app_tsx.exists():
            self.add_log("src/App.tsx missing. Writing fallback src/App.tsx...")
            app_tsx.write_text("""import React from 'react';
export default function App() {
  return <div>React Application</div>;
}""", encoding="utf-8")

        # 6. tailwind.config.js
        tailwind_config = self.project_dir / "tailwind.config.js"
        if not tailwind_config.exists():
            self.add_log("tailwind.config.js missing. Writing fallback tailwind.config.js...")
            tailwind_config.write_text("""/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}""", encoding="utf-8")

        # 7. postcss.config.js
        postcss_config = self.project_dir / "postcss.config.js"
        if not postcss_config.exists():
            self.add_log("postcss.config.js missing. Writing fallback postcss.config.js...")
            postcss_config.write_text("""export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
}""", encoding="utf-8")

    def _ensure_package_json_dependencies(self):
        """Injects core packages (react, react-dom, vite, @vitejs/plugin-react, typescript) if missing."""
        pkg_json_path = self.project_dir / "package.json"
        if not pkg_json_path.exists():
            return
            
        import json
        try:
            with open(pkg_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            self.add_log(f"Warning: Failed to parse package.json: {e}")
            return

        modified = False

        if "dependencies" not in data or not isinstance(data["dependencies"], dict):
            data["dependencies"] = {}
            modified = True
            
        if "devDependencies" not in data or not isinstance(data["devDependencies"], dict):
            data["devDependencies"] = {}
            modified = True

        deps = data["dependencies"]
        dev_deps = data["devDependencies"]

        # Ensure react & react-dom are declared
        if "react" not in deps and "react" not in dev_deps:
            deps["react"] = "^18.3.0"
            modified = True
        if "react-dom" not in deps and "react-dom" not in dev_deps:
            deps["react-dom"] = "^18.3.0"
            modified = True

        # Ensure vite & @vitejs/plugin-react are declared
        if "vite" not in deps and "vite" not in dev_deps:
            dev_deps["vite"] = "^5.3.0"
            modified = True
        if "@vitejs/plugin-react" not in deps and "@vitejs/plugin-react" not in dev_deps:
            dev_deps["@vitejs/plugin-react"] = "^4.3.0"
            modified = True

        # Ensure tailwind, postcss, autoprefixer are declared
        if "tailwindcss" not in deps and "tailwindcss" not in dev_deps:
            dev_deps["tailwindcss"] = "^3.4.1"
            modified = True
        if "postcss" not in deps and "postcss" not in dev_deps:
            dev_deps["postcss"] = "^8.4.35"
            modified = True
        if "autoprefixer" not in deps and "autoprefixer" not in dev_deps:
            dev_deps["autoprefixer"] = "^10.4.18"
            modified = True

        # Ensure typescript is declared if there are typescript files in the directory
        has_ts = False
        for file in self.project_dir.rglob("*.ts"):
            has_ts = True
            break
        for file in self.project_dir.rglob("*.tsx"):
            has_ts = True
            break
            
        if has_ts:
            if "typescript" not in deps and "typescript" not in dev_deps:
                dev_deps["typescript"] = "^5.5.0"
                modified = True

        if modified:
            self.add_log("package.json was incomplete. Injecting missing dependencies...")
            try:
                with open(pkg_json_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
            except Exception as e:
                self.add_log(f"Warning: Failed to write package.json: {e}")

    def stop(self):
        """Triggers clean shutdown of compile / running process."""
        self._stop_event.set()
        self._terminate_process()
        self.status = "idle"
        self.port = None
        self.error = None


class PreviewManager:
    """Singleton coordinator managing previews for all projects."""

    def __init__(self):
        self.instances: Dict[str, PreviewInstance] = {}

    def get_instance(self, project_id: str) -> PreviewInstance:
        """Retrieves or creates a PreviewInstance for a project."""
        if project_id not in self.instances:
            from app.core.config import settings
            project_dir = Path(settings.GENERATED_DIR) / project_id
            self.instances[project_id] = PreviewInstance(project_id, project_dir)
        return self.instances[project_id]

    def start_preview(self, project_id: str) -> PreviewInstance:
        """Starts a preview server and stops all other preview instances."""
        # 1. Stop all other servers
        self.stop_all_except(project_id)

        # 2. Get and start the target instance
        instance = self.get_instance(project_id)
        instance.start()
        return instance

    def stop_preview(self, project_id: str):
        """Stops the preview server for a project."""
        if project_id in self.instances:
            self.instances[project_id].stop()

    def stop_all_except(self, keep_id: str):
        """Shuts down all other preview servers."""
        for pid, inst in list(self.instances.items()):
            if pid != keep_id:
                try:
                    inst.stop()
                except Exception as e:
                    logger.error(f"Failed to stop instance {pid}: {e}")

    def cleanup(self):
        """Stops all preview instances (used during shutdown)."""
        for pid, inst in list(self.instances.items()):
            try:
                inst.stop()
            except Exception as e:
                pass
        self.instances.clear()


# Global Singleton Preview Manager
preview_manager = PreviewManager()
