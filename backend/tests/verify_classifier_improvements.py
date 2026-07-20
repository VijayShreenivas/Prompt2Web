"""
Test and verify FileClassifier scoring improvements for Prompt2Web.
Mock a React Todo app file tree and verify that:
- "Make Add Task functional" selects Task-related components and App.tsx.
- "Change navbar color" selects Navbar.tsx and App.tsx.
- "Add dark mode" selects ThemeProvider.tsx and App.tsx.
"""
import sys
import pathlib

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from app.models.project import ProjectFile
from app.services.edit_pipeline import FileClassifier

def run_test():
    classifier = FileClassifier()

    # Define a mock React project file list
    files = [
        ProjectFile(path="package.json", content="{}", language="json"),
        ProjectFile(path="vite.config.ts", content="export default {}", language="typescript"),
        ProjectFile(path="index.html", content="<html><body><div id='root'></div></body></html>", language="html"),
        ProjectFile(path="src/main.tsx", content="import './index.css'; import App from './App';", language="typescript"),
        ProjectFile(path="src/index.css", content="@tailwind base; @tailwind components;", language="css"),
        ProjectFile(path="src/App.tsx", content="import Navbar from './components/Navbar'; import TaskInput from './components/TaskInput';", language="typescript"),
        ProjectFile(path="src/components/Navbar.tsx", content="export default function Navbar() { return <nav>Navbar</nav>; }", language="typescript"),
        ProjectFile(path="src/components/Footer.tsx", content="export default function Footer() { return <footer>Footer</footer>; }", language="typescript"),
        ProjectFile(path="src/components/TaskInput.tsx", content="export default function TaskInput() { return <input type='text' />; }", language="typescript"),
        ProjectFile(path="src/components/TaskList.tsx", content="export default function TaskList() { return <ul>Tasks</ul>; }", language="typescript"),
        ProjectFile(path="src/components/ThemeProvider.tsx", content="export default function ThemeProvider() { return <div>Theme</div>; }", language="typescript"),
    ]

    scenarios = [
        ("Make Add Task functional", ["src/App.tsx", "src/components/TaskInput.tsx", "src/components/TaskList.tsx"]),
        ("Change navbar color", ["src/App.tsx", "src/components/Navbar.tsx"]),
        ("Add dark mode", ["src/App.tsx", "src/components/ThemeProvider.tsx", "src/index.css"]),
    ]

    print("======================================================================")
    print("Testing FileClassifier Relevance Scoring System")
    print("======================================================================")

    all_passed = True

    for instruction, expected_keywords in scenarios:
        print(f"\nScenario: '{instruction}'")
        print("-" * 50)
        
        # We classify using the detected project type (which will auto-detect as 'react')
        selected, excluded = classifier.classify(files, instruction, project_type="react")
        
        selected_paths = [f.path for f in selected]
        print("Selected files:")
        for f in selected:
            print(f"  - {f.path}")

        print("Excluded files:")
        print(f"  - {', '.join(excluded[:6])} ... (+ {max(0, len(excluded) - 6)} more)")

        # Verify key expected files are present in selection
        missing = [exp for exp in expected_keywords if exp not in selected_paths]
        if missing:
            print(f"[FAIL] Missing expected files in selection: {missing}")
            all_passed = False
        else:
            print("[PASS] All expected files selected successfully.")

    if all_passed:
        print("\n[SUCCESS] All FileClassifier scenarios verified successfully!")
    else:
        print("\n[FAIL] Some scenarios failed verification.")
        sys.exit(1)

if __name__ == "__main__":
    run_test()
