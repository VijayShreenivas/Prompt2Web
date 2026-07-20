import json
import re
import logging
from pathlib import Path
from typing import Dict, Callable, List
from app.models.project import ProjectObject, ProjectFile
from app.services.repair.repair_models import RepairStep

logger = logging.getLogger("prompt2web.repair.registry")

class RepairRegistry:
    """Registry mapping repair actions to deterministic code modification strategies."""

    def __init__(self) -> None:
        self._strategies: Dict[str, Callable[[ProjectObject, RepairStep], None]] = {}

    def register(self, action: str, strategy: Callable[[ProjectObject, RepairStep], None]) -> None:
        self._strategies[action] = strategy

    def get_strategy(self, action: str) -> Callable[[ProjectObject, RepairStep], None]:
        return self._strategies.get(action)

repair_registry = RepairRegistry()

# ── 1. Strategy: install_dependency ───────────────────────────────────────────
def install_dependency_strategy(project: ProjectObject, step: RepairStep) -> None:
    pkg_name = step.affected_symbol
    pkg_file = next((f for f in project.files if f.path == "package.json"), None)
    if not pkg_file:
        # Create standard package.json if missing
        pkg_file = ProjectFile(path="package.json", content='{"dependencies": {}}')
        project.files.append(pkg_file)

    try:
        data = json.loads(pkg_file.content)
    except Exception:
        data = {"dependencies": {}}

    if "dependencies" not in data or not isinstance(data["dependencies"], dict):
        data["dependencies"] = {}

    # Standardize default package versions for mock framework requirements
    default_version = "^18.2.0" if pkg_name in ("react", "react-dom") else "^1.0.0"
    if pkg_name == "react-router-dom":
        default_version = "^6.14.0"
    elif pkg_name == "lucide-react":
        default_version = "^0.263.0"
        
    data["dependencies"][pkg_name] = default_version
    pkg_file.content = json.dumps(data, indent=2)
    logger.info(f"Deterministic Autofix: Installed package '{pkg_name}' into package.json")

repair_registry.register("install_dependency", install_dependency_strategy)

# ── 2. Strategy: remove_dependency ────────────────────────────────────────────
def remove_dependency_strategy(project: ProjectObject, step: RepairStep) -> None:
    pkg_name = step.affected_symbol
    pkg_file = next((f for f in project.files if f.path == "package.json"), None)
    if not pkg_file:
        return

    try:
        data = json.loads(pkg_file.content)
        modified = False
        for key in ["dependencies", "devDependencies"]:
            if key in data and pkg_name in data[key]:
                data[key].pop(pkg_name)
                modified = True
        if modified:
            pkg_file.content = json.dumps(data, indent=2)
            logger.info(f"Deterministic Autofix: Removed unused package '{pkg_name}' from package.json")
    except Exception as e:
        logger.error(f"Failed to remove dependency: {str(e)}")

repair_registry.register("remove_dependency", remove_dependency_strategy)

# ── 3. Strategy: repair_tailwind_directives ──────────────────────────────────
def repair_tailwind_strategy(project: ProjectObject, step: RepairStep) -> None:
    css_file = project.get_file(step.target_file)
    if not css_file:
        return

    directives = [
        "@tailwind base;",
        "@tailwind components;",
        "@tailwind utilities;"
    ]
    
    content = css_file.content
    # Filter out existing directives to avoid duplicates
    missing = [d for d in directives if d not in content]
    
    if missing:
        prefix = "\n".join(directives) + "\n\n"
        css_file.content = prefix + content
        logger.info(f"Deterministic Autofix: Prepended Tailwind directives into '{css_file.path}'")

repair_registry.register("repair_tailwind_directives", repair_tailwind_strategy)

# ── 4. Strategy: create_placeholder_asset ─────────────────────────────────────
def create_placeholder_strategy(project: ProjectObject, step: RepairStep) -> None:
    asset_path = step.affected_symbol.lstrip("./").lstrip("/")
    # Check if file already exists
    if project.get_file(asset_path):
        return

    # Create dummy placeholder file for HTML validation
    # Use empty content for text assets, binary text for logo/image assets
    new_file = ProjectFile(
        path=asset_path,
        content="placeholder image mock text",
        language="image" if asset_path.lower().endswith((".png", ".jpg", ".jpeg", ".svg", ".gif")) else "text"
    )
    project.files.append(new_file)
    logger.info(f"Deterministic Autofix: Created placeholder asset file at '{asset_path}'")

repair_registry.register("create_placeholder_asset", create_placeholder_strategy)

# ── 5. Strategy: auto_import_component ────────────────────────────────────────
def auto_import_strategy(project: ProjectObject, step: RepairStep) -> None:
    comp_name = step.affected_symbol
    target_file = project.get_file(step.target_file)
    if not target_file:
        return

    # Find where comp_name is defined/located in the project
    # We scan project files for filename matches first (e.g. Navbar.tsx defines Navbar)
    comp_file_path = None
    for file in project.files:
        basename = Path(file.path).stem
        if basename == comp_name:
            comp_file_path = file.path
            break
            
    if not comp_file_path:
        # Default component directory guess
        comp_file_path = f"src/components/{comp_name}.tsx"

    # Compute relative path from target_file's directory to the component file
    try:
        target_dir = Path(target_file.path).parent
        comp_path = Path(comp_file_path)
        
        # Strip suffix for JS/TS imports
        import_target = str(comp_path.with_suffix("")).replace("\\", "/")
        
        # Calculate relative path
        # In Python: os.path.relpath or Path.relative_to if subdirectory.
        # Let's use relpath logic for reliability across folders:
        import os
        rel_raw = os.path.relpath(import_target, str(target_dir)).replace("\\", "/")
        if not rel_raw.startswith((".", "..")):
            rel_path = f"./{rel_raw}"
        else:
            rel_path = rel_raw
    except Exception:
        rel_path = f"./components/{comp_name}"

    # Build and insert import statement
    import_stmt = f"import {comp_name} from '{rel_path}';\n"
    target_file.content = import_stmt + target_file.content
    logger.info(f"Deterministic Autofix: Auto-imported component '{comp_name}' from '{rel_path}' at top of '{target_file.path}'")

repair_registry.register("auto_import_component", auto_import_strategy)

# ── 6. Strategy: fix_ts_import_path ───────────────────────────────────────────
def fix_ts_import_strategy(project: ProjectObject, step: RepairStep) -> None:
    wrong_path = step.affected_symbol
    target_file = project.get_file(step.target_file)
    if not target_file:
        return

    # Extract component name from import path (last segment)
    comp_name = wrong_path.split("/")[-1]

    # Find the actual file in the project
    actual_file_path = None
    for file in project.files:
        basename = Path(file.path).stem
        if basename == comp_name:
            actual_file_path = file.path
            break

    if not actual_file_path:
        return

    # Compute corrected relative path
    try:
        import os
        target_dir = Path(target_file.path).parent
        import_target = str(Path(actual_file_path).with_suffix("")).replace("\\", "/")
        rel_raw = os.path.relpath(import_target, str(target_dir)).replace("\\", "/")
        if not rel_raw.startswith((".", "..")):
            corrected_path = f"./{rel_raw}"
        else:
            corrected_path = rel_raw
    except Exception:
        return

    # Replace the wrong import path in the target file content
    content = target_file.content
    # Escape path characters for regex
    escaped_wrong = re.escape(wrong_path)
    new_content = re.sub(
        rf"(['\"]){escaped_wrong}(['\"])",
        rf"\1{corrected_path}\2",
        content
    )
    if new_content != content:
        target_file.content = new_content
        logger.info(f"Deterministic Autofix: Replaced unresolved import '{wrong_path}' with '{corrected_path}' inside '{target_file.path}'")

repair_registry.register("fix_ts_import_path", fix_ts_import_strategy)
