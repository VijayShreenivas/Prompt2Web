"""
Verification test suite for Repair Planner and AutoFix Engine.
"""
import sys
import pathlib
import asyncio
import json

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from app.models.project import ProjectObject, ProjectFile
from app.services.validation import validation_service
from app.services.repair import autofix_engine, RepairPlanner
from app.providers.mock import MockProvider

def print_repair_summary(title: str, result):
    print("=" * 60)
    print(f"Repair Test Case: {title}")
    print("=" * 60)
    print(f"Success         : {result.success}")
    print(f"Iterations      : {result.iterations}")
    print(f"Fixed Errors    : {', '.join(result.fixed_errors) if result.fixed_errors else 'None'}")
    print(f"Remaining       : {', '.join(result.remaining_errors) if result.remaining_errors else 'None'}")
    print(f"Duration        : {result.repair_duration_ms}ms")
    print(f"Strategies Used : {', '.join(result.strategies_used)}")
    print(f"Summary         : {result.summary}")
    print("\n")

async def test_all_repair_scenarios():
    planner = RepairPlanner()
    
    # ── 1. Scenario: Missing dependency ───────────────────────────────────────
    print("1. Testing: Missing dependency repair...")
    proj_dep = ProjectObject(
        id="repair_dep",
        project_type="react",
        framework="React",
        prompt="Build page",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;\n@tailwind components;\n@tailwind utilities;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/App.tsx", content="import React from 'react';\nimport { BarChart } from 'recharts';\nexport default function App() { return <div><BarChart /></div>; }")
        ]
    )
    
    # Check initial validation fails
    val_init = validation_service.validate(proj_dep)
    assert not val_init.success, "Initial validation should fail due to missing recharts"
    
    # Fix
    fixed_proj, rep_res = await autofix_engine.fix(proj_dep)
    print_repair_summary("Missing Dependency", rep_res)
    assert rep_res.success, "Should successfully repair missing dependency"
    assert "recharts" in json.loads(fixed_proj.get_file("package.json").content)["dependencies"]

    # ── 2. Scenario: Missing import ───────────────────────────────────────────
    print("2. Testing: Missing component import repair...")
    proj_imp = ProjectObject(
        id="repair_imp",
        project_type="react",
        framework="React",
        prompt="Build page",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;\n@tailwind components;\n@tailwind utilities;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/components/Navbar.tsx", content="export default function Navbar() { return <div>Nav</div>; }"),
            ProjectFile(path="src/App.tsx", content="import React from 'react';\nexport default function App() { return <div><Navbar /></div>; }")
        ]
    )
    
    val_init = validation_service.validate(proj_imp)
    assert not val_init.success, "Initial validation should fail due to missing Navbar import"
    
    fixed_proj, rep_res = await autofix_engine.fix(proj_imp)
    print_repair_summary("Missing Import", rep_res)
    assert rep_res.success, "Should successfully repair missing import"
    assert "import Navbar from './components/Navbar';" in fixed_proj.get_file("src/App.tsx").content

    # ── 3. Scenario: Broken routing ───────────────────────────────────────────
    print("3. Testing: Broken routing auto-import...")
    proj_route = ProjectObject(
        id="repair_route",
        project_type="react",
        framework="React",
        prompt="Build page",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0", "react-router-dom": "^6.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;\n@tailwind components;\n@tailwind utilities;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/components/AboutPage.tsx", content="export default function AboutPage() { return <div>About</div>; }"),
            ProjectFile(path="src/App.tsx", content="""
import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
export default function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route path="/about" element={<AboutPage />} />
            </Routes>
        </BrowserRouter>
    );
}""")
        ]
    )
    
    val_init = validation_service.validate(proj_route)
    assert not val_init.success
    
    fixed_proj, rep_res = await autofix_engine.fix(proj_route)
    print_repair_summary("Broken Routing", rep_res)
    assert rep_res.success
    assert "import AboutPage from './components/AboutPage';" in fixed_proj.get_file("src/App.tsx").content

    # ── 4. Scenario: Broken Tailwind directives ───────────────────────────────
    print("4. Testing: CSS Tailwind directives repair...")
    proj_css = ProjectObject(
        id="repair_css",
        project_type="react",
        framework="React",
        prompt="Build page",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="body { background: red; }"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/App.tsx", content="import React from 'react';\nexport default function App() { return <div>App</div>; }")
        ]
    )
    
    val_init = validation_service.validate(proj_css)
    assert len(val_init.warnings) > 0, "Should have tailwind warning"
    
    fixed_proj, rep_res = await autofix_engine.fix(proj_css)
    print_repair_summary("Broken Tailwind CSS", rep_res)
    assert rep_res.success
    assert "@tailwind utilities;" in fixed_proj.get_file("src/index.css").content

    # ── 5. Scenario: Broken JSX (AI Fallback) ─────────────────────────────────
    print("5. Testing: Broken JSX syntax with AI Provider fallback...")
    
    proj_jsx = ProjectObject(
        id="repair_jsx",
        project_type="react",
        framework="React",
        prompt="Build page",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;\n@tailwind components;\n@tailwind utilities;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/App.tsx", content="""
import React from 'react';
export default function App() {
    return (
        <div>
            <span>unclosed tags error
        </div>
    );
}""")
        ]
    )
    
    val_init = validation_service.validate(proj_jsx)
    assert not val_init.success, "Should fail due to unclosed JSX span tag"
    
    # Mock AI Provider output specifically for this fix
    mock_provider = MockProvider()
    async def mock_generate_raw(prompt: str) -> str:
        if "JSX Syntax" in prompt or "unclosed" in prompt:
            return """import React from 'react';
export default function App() {
    return (
        <div>
            <span>fixed tags</span>
        </div>
    );
}"""
        return "mock"
    mock_provider.generate_raw = mock_generate_raw
    
    # Temporarily monkeypatch get_provider to return our mock
    import sys
    afe_module = sys.modules['app.services.repair.autofix_engine']
    original_get_provider = afe_module.get_provider
    afe_module.get_provider = lambda *args: mock_provider
    
    try:
        fixed_proj, rep_res = await autofix_engine.fix(proj_jsx, provider_name="mock")
        print_repair_summary("Broken JSX (AI Fallback)", rep_res)
        assert rep_res.success, "Should successfully fix JSX tag issues using mock AI response"
        assert "<span>fixed tags</span>" in fixed_proj.get_file("src/App.tsx").content
    finally:
        afe_module.get_provider = original_get_provider

    # ── 6. Scenario: Broken HTML asset ────────────────────────────────────────
    print("6. Testing: HTML missing asset placeholder auto-generation...")
    proj_asset = ProjectObject(
        id="repair_asset",
        project_type="html",
        framework="HTML",
        prompt="Build page",
        files=[
            ProjectFile(path="index.html", content='<!DOCTYPE html><html><body><img src="assets/banner.png" /></body></html>')
        ]
    )
    
    val_init = validation_service.validate(proj_asset)
    assert not val_init.success
    
    fixed_proj, rep_res = await autofix_engine.fix(proj_asset)
    print_repair_summary("Broken HTML Asset", rep_res)
    assert rep_res.success
    assert fixed_proj.get_file("assets/banner.png") is not None

    # ── 7. Scenario: Multiple simultaneous errors ─────────────────────────────
    print("7. Testing: Simultaneous errors convergence...")
    proj_multi = ProjectObject(
        id="repair_multi",
        project_type="react",
        framework="React",
        prompt="Build page",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="body { background: black; }"), # Missing directives
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/components/Header.tsx", content="export default function Header() { return <h1>Header</h1>; }"),
            ProjectFile(path="src/App.tsx", content="""
import React from 'react';
import { Sparkles } from 'lucide-react'; // Missing dependency
export default function App() {
    return (
        <div>
            <Header /> // Missing import
            <Sparkles />
            <img src="./logo.png" /> // Missing asset
        </div>
    );
}""")
        ]
    )
    
    val_init = validation_service.validate(proj_multi)
    assert not val_init.success
    
    fixed_proj, rep_res = await autofix_engine.fix(proj_multi)
    print_repair_summary("Multiple Simultaneous Errors", rep_res)
    assert rep_res.success, "Should resolve dependency, import, css, and asset issues concurrently"
    
    # Assertions
    assert "lucide-react" in json.loads(fixed_proj.get_file("package.json").content)["dependencies"]
    assert "import Header from './components/Header';" in fixed_proj.get_file("src/App.tsx").content
    assert "@tailwind utilities;" in fixed_proj.get_file("src/index.css").content
    assert fixed_proj.get_file("logo.png") is not None

    # ── 8. Scenario: Iteration limit enforcement ──────────────────────────────
    print("8. Testing: AutoFix iteration limit (max 3)...")
    proj_infinite = ProjectObject(
        id="repair_infinite",
        project_type="react",
        framework="React",
        prompt="Build page",
        files=[
            ProjectFile(path="package.json", content='{"dependencies": {"react": "^18.0.0"}}'),
            ProjectFile(path="src/index.css", content="@tailwind base;\n@tailwind components;\n@tailwind utilities;"),
            ProjectFile(path="tailwind.config.js", content="module.exports = {}"),
            ProjectFile(path="src/App.tsx", content="""
import React from 'react';
import UnfixableComponent from './NonExistent'; // Missing relative import path
export default function App() { return <div><UnfixableComponent /></div>; }
""")
        ]
    )
    
    # Unfixable because there is no actual target file 'NonExistent' in the project to resolve to,
    # so the deterministic repair for TS unresolved import cannot match.
    # It will repeatedly fail validation.
    fixed_proj, rep_res = await autofix_engine.fix(proj_infinite)
    print_repair_summary("Iteration Limit", rep_res)
    assert not rep_res.success, "Should fail repair"
    assert rep_res.iterations == 3, f"Should iterate exactly 3 times, got {rep_res.iterations}"

    print("[SUCCESS] All RepairPlanner and AutoFixEngine verification scenarios tested and passed successfully!")

if __name__ == "__main__":
    asyncio.run(test_all_repair_scenarios())
