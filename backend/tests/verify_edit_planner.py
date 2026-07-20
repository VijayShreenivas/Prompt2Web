"""
Verification test suite for EditPlanner component.
Verifies:
1. Scenario plans:
   - Make Add Task button functional
   - Add dark mode
   - Change navbar color
   - Add search functionality
   - Add authentication
2. Missing target file warning handling (new_files_required = false)
3. Missing target file creation handling (new_files_required = true)
4. Empty targets abort validation
"""
import sys
import pathlib
import asyncio
import pytest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from app.models.project import ProjectFile, ProjectObject
from app.providers.mock import MockProvider
from app.services.edit_planner import EditPlanner
from app.services.edit_pipeline import EditPipeline

async def run_scenario_tests():
    planner = EditPlanner()
    provider = MockProvider()
    
    metadata = {
        "project_type": "react",
        "framework": "React + Vite + TypeScript"
    }
    
    candidate_files = [
        ProjectFile(path="src/App.tsx", content="import React from 'react';"),
        ProjectFile(path="src/components/Navbar.tsx", content="export default function Navbar() {}"),
        ProjectFile(path="src/components/TaskInput.tsx", content="export default function TaskInput() {}"),
        ProjectFile(path="src/components/TaskList.tsx", content="export default function TaskList() {}"),
        ProjectFile(path="src/components/ThemeProvider.tsx", content="export default function ThemeProvider() {}"),
        ProjectFile(path="src/components/SearchBar.tsx", content="export default function SearchBar() {}"),
        ProjectFile(path="src/components/Auth.tsx", content="export default function Auth() {}"),
        ProjectFile(path="src/index.css", content="@tailwind base;"),
    ]
    
    scenarios = [
        ("Make Add Task button functional", "src/components/TaskInput.tsx", "src/components/Navbar.tsx"),
        ("Add dark mode", "src/components/ThemeProvider.tsx", "src/components/SearchBar.tsx"),
        ("Change navbar color", "src/components/Navbar.tsx", "src/components/TaskInput.tsx"),
        ("Add search functionality", "src/components/SearchBar.tsx", "src/components/Auth.tsx"),
        ("Add authentication", "src/components/Auth.tsx", "src/components/Navbar.tsx"),
    ]

    print("======================================================================")
    print("Testing EditPlanner Scenario Target Selection")
    print("======================================================================")
    
    for instruction, expected_target, expected_ignored in scenarios:
        print(f"\nScenario: '{instruction}'")
        plan = await planner.plan(instruction, metadata, candidate_files, provider)
        
        print(f"  Intent: {plan.intent}")
        print(f"  Complexity: {plan.complexity}")
        print(f"  Target files: {plan.target_files}")
        print(f"  Ignored files: {plan.ignored_files[:3]} ...")
        
        # Verify targeted files logic is sound
        assert expected_target in plan.target_files, f"Expected {expected_target} in targets"
        assert expected_ignored in plan.ignored_files, f"Expected {expected_ignored} in ignored"
        print(f"  [PASS] Scenarios constraints satisfied")

async def test_pipeline_warnings_and_errors():
    print("\n======================================================================")
    print("Testing Warnings, Auto-creation, and Abort Mechanisms")
    print("======================================================================")
    
    pipeline = EditPipeline()
    provider = MockProvider()
    
    # Mock project loader load logic
    original_project = ProjectObject(
        id="test_plan_warn",
        project_type="react",
        framework="React + Vite + TypeScript",
        prompt="Build simple page",
        files=[
            ProjectFile(path="src/App.tsx", content="import React from 'react';"),
            ProjectFile(path="src/index.css", content=""),
            ProjectFile(path="package.json", content="{}"),
            ProjectFile(path="vite.config.ts", content=""),
        ],
        status="complete",
    )
    
    # Helper to mock load
    pipeline._loader.load = lambda pid: original_project
    
    # ── Test Case 1: Missing target file when new_files_required is false ────
    print("\nTest Case 1: Target file does not exist, new_files_required = false")
    # Mock the planner's plan method directly to return a custom plan
    from app.services.edit_planner import EditPlan
    
    mock_plan = EditPlan(
        intent="Add custom footer page",
        actions=["Create footer"],
        target_files=["src/components/Footer.tsx"],  # does not exist in original_project files
        ignored_files=["src/App.tsx"],
        priority_order=["src/components/Footer.tsx"],
        dependencies={},
        complexity="Low",
        new_files_required=False,
        existing_only=True
    )
    async def mock_plan_fn_1(*args, **kwargs):
        return mock_plan
    pipeline._planner.plan = mock_plan_fn_1
    
    # This should raise ValueError because filtered_targets is empty (Footer.tsx doesn't exist and new_files_required=false)
    try:
        await pipeline.run("test_plan_warn", "Create footer", provider_name="mock")
        print("  [FAIL] Expected ValueError to be raised, but got success.")
        sys.exit(1)
    except ValueError as e:
        print(f"  [PASS] Successfully raised expected error on empty targets: '{e}'")
        
    # ── Test Case 2: Missing target file when new_files_required is true ─────
    print("\nTest Case 2: Target file does not exist, new_files_required = true")
    mock_plan_create = EditPlan(
        intent="Add dynamic sidebar component",
        actions=["Create sidebar"],
        target_files=["src/components/Sidebar.tsx", "src/App.tsx"],  # Sidebar does not exist, App.tsx exists
        ignored_files=[],
        priority_order=["src/components/Sidebar.tsx", "src/App.tsx"],
        dependencies={},
        complexity="Medium",
        new_files_required=True,
        existing_only=False
    )
    async def mock_plan_fn_2(*args, **kwargs):
        return mock_plan_create
    pipeline._planner.plan = mock_plan_fn_2
    
    # This should succeed since new_files_required is True. Sidebar.tsx will be created.
    merged, summary = await pipeline.run("test_plan_warn", "Create sidebar", provider_name="mock")
    print(f"  Summary: {summary}")
    
    created_paths = [f.path for f in merged.files]
    assert "src/components/Sidebar.tsx" in created_paths, "Sidebar.tsx should have been created"
    print("  [PASS] Missing file created successfully and pipeline continued.")

    # ── Test Case 3: Target file doesn't exist, new_files_required=false, but other valid target remains ─
    print("\nTest Case 3: One missing target file skipped with warnings, remaining target modified")
    mock_plan_partial = EditPlan(
        intent="Update navbar and missing component",
        actions=["Update navbar"],
        target_files=["src/components/NonExistent.tsx", "src/App.tsx"],  # NonExistent does not exist, App.tsx exists
        ignored_files=[],
        priority_order=["src/components/NonExistent.tsx", "src/App.tsx"],
        dependencies={},
        complexity="Medium",
        new_files_required=False,
        existing_only=True
    )
    async def mock_plan_fn_3(*args, **kwargs):
        return mock_plan_partial
    pipeline._planner.plan = mock_plan_fn_3
    
    merged, summary = await pipeline.run("test_plan_warn", "Update navbar", provider_name="mock")
    print(f"  Summary: {summary}")
    print(f"  Pipeline warnings collected: {pipeline.warnings}")
    
    assert len(pipeline.warnings) == 1, "Should have exactly 1 warning"
    assert "NonExistent.tsx" in pipeline.warnings[0], "Warning should mention NonExistent.tsx"
    print("  [PASS] Warning captured and pipeline proceeded on remaining valid targets.")

    print("\n[SUCCESS] All EditPlanner verification tests passed successfully!")

async def main():
    await run_scenario_tests()
    await test_pipeline_warnings_and_errors()

if __name__ == "__main__":
    asyncio.run(main())
