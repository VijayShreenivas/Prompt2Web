"""
Verification test suite for Validation Engine.
Covers:
- React project (valid)
- Dashboard project (valid)
- Landing page project (valid)
- Portfolio project (valid)
- Broken React project (JSX syntax tag imbalance, conditional hook usages)
- Broken imports (duplicate imports)
- Broken routing (missing page elements in routes)
- Missing dependencies (imports not present in package.json)
- TypeScript errors (unresolved relative imports)
- Missing assets (images src not existing in local project files)
"""
import sys
import pathlib
import asyncio
from typing import List

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from app.models.project import ProjectObject, ProjectFile
from app.services.validation import validation_service

def print_result_summary(title: str, result):
    print("=" * 60)
    print(f"Scenario: {title}")
    print("=" * 60)
    print(f"Success         : {result.success}")
    print(f"Errors Found    : {result.error_count}")
    print(f"Warnings Found  : {result.warning_count}")
    print(f"Validation Time : {result.duration_ms}ms")
    print(f"Summary         : {result.summary}")
    print(f"Validators Run  : {', '.join(result.validators_run)}")
    
    if result.errors:
        print("\nErrors Details:")
        for err in result.errors:
            print(f"  [ERROR] Code: {err.code} | File: {err.file} | Line: {err.line}")
            print(f"          Msg: {err.message}")
            print(f"          Repairable: {err.repairable} | Suggestion: {err.suggested_fix}")
            
    if result.warnings:
        print("\nWarnings Details:")
        for warn in result.warnings:
            print(f"  [WARN] Code: {warn.code} | File: {warn.file} | Line: {warn.line}")
            print(f"         Msg: {warn.message}")
            print(f"         Repairable: {warn.repairable} | Suggestion: {warn.suggested_fix}")
    print("\n")

def run_tests():
    # ── 1. Valid React project ────────────────────────────────────────────────
    valid_react = ProjectObject(
        id="valid_react",
        project_type="react",
        framework="React + Vite + TypeScript",
        prompt="Build counter",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0", "react-dom": "^18.0.0"}, "devDependencies": {"@vitejs/plugin-react": "^4.0.0"}}'),
            ProjectFile(path="vite.config.ts", content="import react from '@vitejs/plugin-react';"),
            ProjectFile(path="src/index.css", content="@tailwind base;\n@tailwind components;\n@tailwind utilities;"),
            ProjectFile(path="src/App.tsx", content="import React, { useState } from 'react';\nexport default function App() { return <div>App</div>; }"),
            ProjectFile(path="src/main.tsx", content="import App from './App';"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
        ]
    )

    # ── 2. Valid Dashboard project ────────────────────────────────────────────
    valid_dashboard = ProjectObject(
        id="valid_dashboard",
        project_type="dashboard",
        framework="React + Vite + TypeScript",
        prompt="Build dashboard",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0", "lucide-react": "^0.200.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;\n@tailwind components;\n@tailwind utilities;"),
            ProjectFile(path="src/App.tsx", content="import React from 'react';\nimport { BarChart } from 'lucide-react';\nexport default function App() { return <div><BarChart /> Dashboard</div>; }"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
        ]
    )

    # ── 3. Valid Landing Page project ─────────────────────────────────────────
    valid_landing = ProjectObject(
        id="valid_landing",
        project_type="landing",
        framework="HTML / CSS / JavaScript",
        prompt="Build landing page",
        files=[
            ProjectFile(path="index.html", content='<!DOCTYPE html><html><body><h1 id="top">Hello</h1><a href="#top">Top</a></body></html>'),
            ProjectFile(path="styles.css", content="body { background: white; }"),
        ]
    )

    # ── 4. Valid Portfolio project ────────────────────────────────────────────
    valid_portfolio = ProjectObject(
        id="valid_portfolio",
        project_type="portfolio",
        framework="HTML / CSS / JavaScript",
        prompt="Build portfolio page",
        files=[
            ProjectFile(path="index.html", content='<!DOCTYPE html><html><body><h1>Portfolio</h1><img src="logo.png" /></body></html>'),
            ProjectFile(path="logo.png", content="binary image content"),
            ProjectFile(path="styles.css", content="body { color: black; }"),
        ]
    )

    # ── 5. Broken React project (JSX syntax, conditional hooks) ───────────────
    broken_react = ProjectObject(
        id="broken_react",
        project_type="react",
        framework="React + Vite + TypeScript",
        prompt="Build counter",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/App.tsx", content="""
import React, { useState } from 'react';
export default function App() {
    if (true) {
        const [state, setState] = useState(0); // Conditional hook error
    }
    return (
        <div>
            <span>unclosed tags error
        </div>
    );
}
"""),
        ]
    )

    # ── 6. Broken Imports (duplicate imports) ─────────────────────────────────
    broken_imports = ProjectObject(
        id="broken_imports",
        project_type="react",
        framework="React + Vite + TypeScript",
        prompt="Build page",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/App.tsx", content="""
import React from 'react';
import { useState } from 'react';
import React from 'react'; // Duplicate import
export default function App() { return <div>App</div>; }
"""),
        ]
    )

    # ── 7. Broken Routing (missing referenced component) ─────────────────────
    broken_routing = ProjectObject(
        id="broken_routing",
        project_type="react",
        framework="React + Vite + TypeScript",
        prompt="Build router",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0", "react-router-dom": "^6.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/App.tsx", content="""
import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Home from './Home'; // home page exists
export default function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route path="/" element={<Home />} />
                <Route path="/about" element={<AboutPage />} /> // AboutPage is NOT imported/defined!
            </Routes>
        </BrowserRouter>
    );
}
"""),
            ProjectFile(path="src/Home.tsx", content="export default function Home() { return <div>Home</div>; }"),
        ]
    )

    # ── 8. Missing Dependencies (imported but not in package.json) ────────────
    missing_deps = ProjectObject(
        id="missing_deps",
        project_type="react",
        framework="React + Vite + TypeScript",
        prompt="Build chart",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/App.tsx", content="""
import React from 'react';
import { BarChart } from 'recharts'; // recharts is NOT in package.json dependencies!
export default function App() { return <div><BarChart /></div>; }
"""),
        ]
    )

    # ── 9. TypeScript Errors (unresolved imports) ─────────────────────────────
    ts_errors = ProjectObject(
        id="ts_errors",
        project_type="react",
        framework="React + Vite + TypeScript",
        prompt="Build components",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/App.tsx", content="""
import React from 'react';
import Sidebar from './components/Sidebar'; // Sidebar.tsx does NOT exist!
export default function App() { return <div><Sidebar /></div>; }
"""),
        ]
    )

    # ── 10. Missing Assets (image src not existing) ───────────────────────────
    missing_assets = ProjectObject(
        id="missing_assets",
        project_type="react",
        framework="React + Vite + TypeScript",
        prompt="Build gallery",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/App.tsx", content="""
import React from 'react';
export default function App() {
    return (
        <div>
            <img src="./assets/banner.png" /> // banner.png is NOT in project files!
            <img src="http://example.com/logo.jpg" /> // Web absolute URL - should be ignored
        </div>
    );
}
"""),
        ]
    )

    # Run and print results for each
    r1 = validation_service.validate(valid_react)
    print_result_summary("Valid React Project", r1)
    assert r1.success, "Valid React Project should pass"

    r2 = validation_service.validate(valid_dashboard)
    print_result_summary("Valid Dashboard Project", r2)
    assert r2.success, "Valid Dashboard Project should pass"

    r3 = validation_service.validate(valid_landing)
    print_result_summary("Valid Landing Page Project", r3)
    assert r3.success, "Valid Landing Page Project should pass"

    r4 = validation_service.validate(valid_portfolio)
    print_result_summary("Valid Portfolio Project", r4)
    assert r4.success, "Valid Portfolio Project should pass"

    r5 = validation_service.validate(broken_react)
    print_result_summary("Broken React Project (syntax + hooks)", r5)
    assert not r5.success, "Broken React Project should fail"
    assert any(e.code == "ERR_REACT_CONDITIONAL_HOOK" for e in r5.errors)
    assert any(e.code == "ERR_REACT_JSX_SYNTAX" for e in r5.errors)

    r6 = validation_service.validate(broken_imports)
    print_result_summary("Broken Imports (duplicate)", r6)
    # Duplicate imports are warning severity, so project validation success could be True/False depending on how we handle warnings.
    # Our ValidationResult defines success based on errors (len(errors) == 0). Duplicate imports are warnings, so success should be True.
    assert r6.success, "Warnings should not fail validation"
    assert any(w.code == "ERR_REACT_DUP_IMPORT" for w in r6.warnings)

    r7 = validation_service.validate(broken_routing)
    print_result_summary("Broken Routing (missing element)", r7)
    assert not r7.success, "Broken Routing should fail"
    assert any(e.code == "ERR_ROUTE_MISSING_ELEMENT" for e in r7.errors)

    r8 = validation_service.validate(missing_deps)
    print_result_summary("Missing Dependencies", r8)
    assert not r8.success, "Missing dependencies should fail"
    assert any(e.code == "ERR_DEP_MISSING" for e in r8.errors)

    r9 = validation_service.validate(ts_errors)
    print_result_summary("TypeScript Errors (unresolved relative import)", r9)
    assert not r9.success, "Unresolved TS import should fail"
    assert any(e.code == "ERR_TS_UNRESOLVED_IMPORT" for e in r9.errors)

    r10 = validation_service.validate(missing_assets)
    print_result_summary("Missing Assets", r10)
    assert not r10.success, "Missing assets should fail"
    assert any(e.code == "ERR_HTML_MISSING_ASSET" for e in r10.errors)

    print("[SUCCESS] All Validation Engine verification scenarios tested and passed successfully!")

if __name__ == "__main__":
    run_tests()
