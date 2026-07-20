"""
Edit Pipeline — Intelligent surgical project editor.

Architecture:
    ProjectLoader     → reads real project files from disk
    FileClassifier    → selects only files relevant to the instruction
    EditPromptBuilder → builds a context-preserving surgical prompt
    ProjectMerger     → merges AI patches back into the original project
    EditPipeline      → orchestrates all steps
"""
from __future__ import annotations

import copy
import json
import logging
import re
from pathlib import Path
from typing import Optional

from app.core.config import settings
from app.models.project import ProjectFile, ProjectObject
from app.parser.response_parser import ResponseParser
from app.providers.registry import get_provider
from app.services.edit_planner import EditPlanner

logger = logging.getLogger("prompt2web.services.edit_pipeline")

# ── Files that are NEVER sent to the AI and NEVER overwritten by it ──────────
PROTECTED_FILES = {
    "tailwind.config.js",
    "postcss.config.js",
    "vite.config.ts",
    "vite.config.js",
    ".gitignore",
    "tsconfig.json",
    "tsconfig.node.json",
}

# Only sent to AI when instruction explicitly asks for dependency changes
DEPENDENCY_PROTECTED = {"package.json"}


# ============================================================================
# Helpers
# ============================================================================

def _infer_language(suffix: str) -> str:
    return {
        ".tsx": "tsx", ".ts": "typescript", ".jsx": "jsx",
        ".js": "javascript", ".css": "css", ".html": "html",
        ".json": "json", ".md": "markdown",
    }.get(suffix.lower(), "text")


def _infer_metadata(
    project_dir: Path, files: list[ProjectFile]
) -> tuple[str, str, str]:
    """Infer project_type, framework, and original prompt from package.json."""
    pkg_path = project_dir / "package.json"
    if pkg_path.exists():
        try:
            data = json.loads(pkg_path.read_text(encoding="utf-8"))
            has_react = "react" in {
                **data.get("dependencies", {}),
                **data.get("devDependencies", {}),
            }
            framework = "React + Vite + TypeScript" if has_react else "HTML / CSS / JavaScript"
            project_type = "react" if has_react else "html"
            prompt = data.get("description", "(loaded from storage)")
            return project_type, framework, prompt
        except Exception:
            pass
    return "html", "HTML / CSS / JavaScript", "(loaded from storage)"


# ============================================================================
# 1. ProjectLoader
# ============================================================================

class ProjectLoader:
    """
    Loads an existing project's files from disk into a ProjectObject.
    Replaces the current stub that fabricated fake project data.
    """

    def __init__(self) -> None:
        self.base_dir = Path(settings.GENERATED_DIR)

    def load(self, project_id: str) -> ProjectObject:
        """
        Read all project files from disk and return a ProjectObject.
        Raises FileNotFoundError if the project does not exist.
        """
        project_dir = self.base_dir / project_id
        if not project_dir.exists():
            raise FileNotFoundError(f"Project '{project_id}' not found on disk.")

        files: list[ProjectFile] = []
        skip_dirs = {"node_modules", ".git", "__pycache__", "dist", ".vite"}

        for file_path in sorted(project_dir.rglob("*")):
            if file_path.is_dir():
                continue
            if any(part in skip_dirs for part in file_path.parts):
                continue
            if file_path.suffix in {".zip", ".log", ".lock"}:
                continue

            rel_path = file_path.relative_to(project_dir).as_posix()
            try:
                content = file_path.read_text(encoding="utf-8")
            except Exception:
                continue  # skip binary files

            language = _infer_language(file_path.suffix)
            files.append(ProjectFile(path=rel_path, content=content, language=language))

        project_type, framework, prompt = _infer_metadata(project_dir, files)

        project = ProjectObject(
            id=project_id,
            project_type=project_type,
            framework=framework,
            prompt=prompt,
            files=files,
        )
        logger.info(f"Loaded project {project_id}: {len(files)} files")
        return project


# ============================================================================
# 2. FileClassifier  (scoring-based)
# ============================================================================

# ── Project type detector ────────────────────────────────────────────────────

def _detect_project_type(files: list[ProjectFile]) -> str:
    """
    Detect the project type from the file set.
    Returns one of: 'react', 'html', 'dashboard', 'landing', 'multi_page'
    """
    paths = {f.path for f in files}
    has_tsx = any(p.endswith((".tsx", ".jsx")) for p in paths)
    has_pkg = "package.json" in paths
    has_vite = any("vite.config" in p for p in paths)

    if has_tsx and (has_pkg or has_vite):
        # Detect sub-type by file names
        names = " ".join(p.lower() for p in paths)
        if any(k in names for k in ("dashboard", "chart", "graph", "metric", "analytics")):
            return "dashboard"
        if any(k in names for k in ("landing", "hero", "cta", "pricing")):
            return "landing"
        return "react"

    if has_pkg:
        return "react"  # package.json with no tsx → could be plain JS SPA

    # Multiple HTML files = multi-page
    html_count = sum(1 for p in paths if p.endswith(".html"))
    if html_count > 1:
        return "multi_page"

    return "html"


# ── Intent → signal rules ────────────────────────────────────────────────────
# Each rule: (compiled_pattern, component_fragments, bonus_score)
# component_fragments are substrings matched case-insensitively against file paths

_INTENT_RULES: list[tuple[re.Pattern, list[str], int]] = [
    # Navigation / header
    (re.compile(r"\b(nav(bar)?|header|menu|topbar|breadcrumb)\b", re.I),
     ["nav", "header", "topbar", "menu", "breadcrumb"], 50),
    # Footer
    (re.compile(r"\b(footer|bottom)\b", re.I),
     ["footer", "bottom"], 50),
    # Sidebar
    (re.compile(r"\b(sidebar|drawer|panel)\b", re.I),
     ["sidebar", "drawer", "panel"], 50),
    # Hero / landing section
    (re.compile(r"\b(hero|banner|jumbotron|landing|cta)\b", re.I),
     ["hero", "banner", "landing", "cta"], 50),
    # Cards / features
    (re.compile(r"\b(card|feature|pricing|testimonial)\b", re.I),
     ["card", "feature", "pricing", "testimonial"], 40),
    # Buttons / interactions
    (re.compile(r"\b(button|btn|click|action)\b", re.I),
     ["button", "btn", "action", "cta"], 40),
    # Forms / inputs
    (re.compile(r"\b(form|input|field|validation|submit|signup|login)\b", re.I),
     ["form", "input", "field", "auth", "signup", "login"], 45),
    # Task / todo
    (re.compile(r"\b(task|todo|item|list|add|remove|delete|complete|check)\b", re.I),
     ["task", "todo", "item", "list", "input", "App"], 45),
    # Theme / dark mode / colors
    (re.compile(r"\b(theme|dark.?mode|light.?mode|color|palette|gradient|background)\b", re.I),
     ["theme", "dark", "App", "index.css", "global"], 40),
    # Layout / grid
    (re.compile(r"\b(layout|grid|flex|column|row|spacing|margin|padding)\b", re.I),
     ["layout", "grid", "App"], 35),
    # Modal / dialog
    (re.compile(r"\b(modal|dialog|popup|overlay|drawer)\b", re.I),
     ["modal", "dialog", "popup", "overlay"], 50),
    # Dashboard / charts
    (re.compile(r"\b(dashboard|chart|graph|metric|stat|analytics|widget)\b", re.I),
     ["dashboard", "chart", "graph", "metric", "widget", "stat"], 50),
    # Auth
    (re.compile(r"\b(login|logout|auth|signup|register|password|profile)\b", re.I),
     ["auth", "login", "logout", "profile", "signup", "register"], 50),
    # State / interactivity
    (re.compile(r"\b(state|counter|increment|decrement|toggle|hook|context)\b", re.I),
     ["context", "provider", "hook", "store", "state", "App"], 35),
    # Icons / images
    (re.compile(r"\b(icon|image|avatar|logo|illustration)\b", re.I),
     ["icon", "image", "avatar", "logo"], 30),
    # Animation
    (re.compile(r"\b(animation|transition|motion|animate|fade|slide)\b", re.I),
     ["animation", "motion", "transition", "App"], 30),
    # CSS / styling
    (re.compile(r"\b(style|css|class|tailwind|font|typography)\b", re.I),
     ["index.css", "global", "style", "theme"], 35),
]

# Files that are always included as a baseline (central orchestrators)
_ALWAYS_INCLUDE_REACT = {"src/App.tsx", "src/App.jsx", "src/App.ts", "src/App.js"}
_ALWAYS_INCLUDE_HTML  = {"index.html"}


class FileClassifier:
    """
    Scoring-based intelligent file selector for the EditPipeline.

    For each candidate file, a relevance score is computed from:
      1. Component-name affinity  — does the file name match intent fragments?
      2. Content signal           — does the file content mention the keywords?
      3. File-type priority       — .tsx/.jsx score higher than .html for React projects
      4. Centrality bonus         — App.tsx / main entry always gets a floor score
      5. Protected file penalty   — config/infra files are excluded

    Files are sorted by score descending, then budget-limited.
    """

    MAX_CONTEXT_CHARS = 60_000
    MIN_SCORE_THRESHOLD = 15   # files below this score are excluded
    CONTENT_SCAN_CHARS  = 2_000  # only scan the first N chars of each file for speed

    def classify(
        self,
        files: list[ProjectFile],
        instruction: str,
        explicit_file: Optional[str] = None,
        project_type: Optional[str] = None,
    ) -> tuple[list[ProjectFile], list[str]]:
        """
        Returns:
            (relevant_files sorted by score DESC, excluded_paths)
        """
        # ── Explicit file override ─────────────────────────────────────────
        if explicit_file:
            target = [f for f in files if f.path == explicit_file]
            if target:
                logger.info(f"FileClassifier: explicit file '{explicit_file}' — skipping scoring")
                return target, [f.path for f in files if f not in target]
            logger.warning(f"Explicit file '{explicit_file}' not found — falling back to scoring")

        # ── Detect project type if not provided ───────────────────────────
        ptype = project_type or _detect_project_type(files)
        is_react = ptype in ("react", "dashboard", "landing")

        # ── Determine which intents fired ─────────────────────────────────
        fired_rules: list[tuple[list[str], int]] = []
        for pattern, fragments, bonus in _INTENT_RULES:
            if pattern.search(instruction):
                fired_rules.append((fragments, bonus))

        include_pkg = bool(
            re.search(r"\b(package|install|dependency|dependencies|npm|add package)\b", instruction, re.I)
        )

        # ── Score every file ──────────────────────────────────────────────
        scored: list[tuple[int, ProjectFile]] = []
        excluded: list[str] = []

        for file in files:
            path = file.path
            path_lower = path.lower()
            stem_lower = Path(path).stem.lower()

            # Skip protected / infra files
            if any(path == p for p in PROTECTED_FILES):
                excluded.append(path)
                continue
            if path in DEPENDENCY_PROTECTED:
                if include_pkg:
                    scored.append((60, file))
                else:
                    excluded.append(path)
                continue

            score = 0

            # ── Signal 1: Centrality (always-include entry points) ─────────
            if is_react and path in _ALWAYS_INCLUDE_REACT:
                score += 30
            elif not is_react and path in _ALWAYS_INCLUDE_HTML:
                score += 30

            # ── Signal 2: For React projects, penalise index.html ─────────
            if is_react and path == "index.html":
                score -= 20

            # ── Signal 3: File type priority ──────────────────────────────
            suffix = Path(path).suffix.lower()
            if is_react:
                if suffix in (".tsx", ".jsx"):
                    score += 20
                elif suffix in (".ts", ".js"):
                    score += 10
                elif suffix == ".css":
                    score += 5
            else:
                if suffix == ".html":
                    score += 20
                elif suffix == ".css":
                    score += 15
                elif suffix in (".js",):
                    score += 10

            # ── Signal 4: Component-name affinity (path fragment matching) ─
            for fragments, bonus in fired_rules:
                for frag in fragments:
                    frag_lower = frag.lower()
                    if frag_lower in path_lower or frag_lower in stem_lower:
                        score += bonus
                        break  # count each rule once per file

            # ── Signal 5: Content signal (keyword in file content) ─────────
            snippet = file.content[: self.CONTENT_SCAN_CHARS].lower()
            instr_tokens = re.findall(r"\b\w{4,}\b", instruction.lower())
            for token in instr_tokens:
                if token in snippet:
                    score += 8
                    break  # one bonus per file for content relevance

            scored.append((score, file))

        # ── Sort by score descending ──────────────────────────────────────
        scored.sort(key=lambda x: x[0], reverse=True)

        # ── Apply threshold ───────────────────────────────────────────────
        above = [(s, f) for s, f in scored if s >= self.MIN_SCORE_THRESHOLD]
        below = [(s, f) for s, f in scored if s < self.MIN_SCORE_THRESHOLD]

        # Fallback: if nothing cleared the threshold, take all src/ files
        if not above:
            logger.info("FileClassifier: nothing above threshold — including all src/ files")
            above = [(0, f) for f in files if f.path.startswith("src/")]
            below = [(0, f) for f in files if not f.path.startswith("src/")]

        for _, f in below:
            excluded.append(f.path)

        selected = [f for _, f in above]
        selected = self._apply_budget(selected, [s for s, _ in above])

        # ── Logging ───────────────────────────────────────────────────────
        logger.info(
            f"FileClassifier [{ptype}]: {len(selected)} selected, "
            f"{len(excluded)} excluded | instruction='{instruction[:60]}'"
        )
        for s, f in [(s, f) for s, f in scored if f in selected][:8]:
            logger.debug(f"  score={s:3d}  {f.path}")

        return selected, excluded

    def _apply_budget(
        self, files: list[ProjectFile], scores: list[int]
    ) -> list[ProjectFile]:
        """Drop lowest-scoring files that push total chars over the budget."""
        total = 0
        result = []
        for f in files:          # already sorted high→low
            if total + len(f.content) > self.MAX_CONTEXT_CHARS:
                logger.warning(f"Context budget exceeded — dropping '{f.path}'")
                continue
            result.append(f)
            total += len(f.content)
        return result


# ============================================================================
# 3. EditPromptBuilder
# ============================================================================

_EDIT_PROMPT_TEMPLATE = """\
You are an expert React developer editing an existing project.

Below are the relevant project files. Study them carefully before making any changes.

{file_context}

## Edit Instruction
{instruction}

## Rules — follow these exactly
1. Return ONLY the files you modified. Do NOT return files you did not change.
2. Do NOT modify tailwind.config.js, postcss.config.js, package.json, or vite.config.ts.
3. Preserve ALL existing Tailwind CSS classes, animations, and styling unless the instruction explicitly asks to change them.
4. Preserve ALL existing component structure, imports, and exports that are not related to the instruction.
5. Return valid, complete file contents — not diffs or partial snippets.
6. Return your response as a JSON object in this exact format:
{{
  "files": [
    {{"path": "src/App.tsx", "content": "...complete file content...", "language": "tsx"}},
    {{"path": "src/components/Counter.tsx", "content": "...complete file content...", "language": "tsx"}}
  ]
}}
"""


class EditPromptBuilder:
    """Constructs a surgical edit prompt from the classified file context."""

    def build(self, files: list[ProjectFile], instruction: str) -> str:
        file_context_parts = []
        for f in files:
            sep = "=" * 60
            file_context_parts.append(
                f"{sep}\n"
                f"FILE: {f.path}\n"
                f"{sep}\n"
                f"{f.content}\n"
                f"END_FILE\n"
            )
        file_context = "\n".join(file_context_parts)

        prompt = _EDIT_PROMPT_TEMPLATE.format(
            file_context=file_context,
            instruction=instruction,
        )
        logger.debug(f"EditPromptBuilder: prompt={len(prompt)} chars across {len(files)} files")
        return prompt


# ============================================================================
# 4. ProjectMerger
# ============================================================================

class ProjectMerger:
    """
    Merges AI-returned file patches into the original project.
    Guarantees protected files are never overwritten.
    """

    def merge(
        self,
        original: ProjectObject,
        patches: list[ProjectFile],
    ) -> ProjectObject:
        original_map: dict[str, ProjectFile] = {f.path: f for f in original.files}
        patch_map: dict[str, ProjectFile] = {f.path: f for f in patches}

        merged: list[ProjectFile] = []
        changed_paths: list[str] = []
        skipped_paths: list[str] = []

        for path, orig_file in original_map.items():
            if any(path == p for p in PROTECTED_FILES):
                merged.append(orig_file)
                if path in patch_map:
                    skipped_paths.append(path)
                    logger.warning(
                        f"ProjectMerger: AI tried to modify protected '{path}' — ignored."
                    )
            elif path in patch_map:
                merged.append(patch_map[path])
                changed_paths.append(path)
            else:
                merged.append(orig_file)

        # Add brand-new files from the AI
        for path, patch_file in patch_map.items():
            if path not in original_map and path not in PROTECTED_FILES:
                merged.append(patch_file)
                changed_paths.append(f"{path} (new)")
                logger.info(f"ProjectMerger: AI added new file '{path}'")

        logger.info(
            f"ProjectMerger: changed={changed_paths}, "
            f"protected_skipped={skipped_paths}, total={len(merged)}"
        )

        result = copy.copy(original)
        result.files = merged
        return result


# ============================================================================
# 5. EditPipeline — orchestrator
# ============================================================================

class EditPipeline:
    """
    Coordinates the full intelligent edit workflow:
    Load → Classify → Plan → Prompt → Generate → Parse → Merge
    """

    def __init__(self) -> None:
        self._loader = ProjectLoader()
        self._classifier = FileClassifier()
        self._planner = EditPlanner()
        self._prompt_builder = EditPromptBuilder()
        self._merger = ProjectMerger()
        self._parser = ResponseParser()
        self.warnings: list[str] = []

    async def run(
        self,
        project_id: str,
        instruction: str,
        file_path: Optional[str] = None,
        provider_name: Optional[str] = None,
    ) -> tuple[ProjectObject, str]:
        """
        Execute the full edit pipeline.

        Returns:
            (merged ProjectObject, human-readable changes summary)
        """
        logger.info(
            f"EditPipeline.run | project={project_id} | "
            f"file={file_path!r} | instruction='{instruction[:80]}'"
        )
        self.warnings = []

        # Step 1: Load real project from disk
        original = self._loader.load(project_id)

        # Step 2: Classify relevant files
        relevant_files, excluded = self._classifier.classify(
            original.files, instruction, explicit_file=file_path, project_type=original.project_type
        )

        if not relevant_files:
            logger.warning("EditPipeline: No relevant files — returning original unchanged.")
            return original, "No relevant files found for this instruction."

        # Step 2.5: Generate structured EditPlan
        provider = get_provider(provider_name)
        metadata = {
            "project_type": original.project_type,
            "framework": original.framework
        }
        
        plan = await self._planner.plan(
            instruction=instruction,
            project_metadata=metadata,
            candidate_files=relevant_files,
            provider=provider
        )

        logger.info(f"EditPipeline: Generated EditPlan. Intent: '{plan.intent}' | target_files: {plan.target_files}")

        # Validate and filter target files
        project_files_by_path = {f.path: f for f in original.files}
        filtered_targets: list[ProjectFile] = []

        for path in plan.target_files:
            path = path.strip()
            if path in project_files_by_path:
                filtered_targets.append(project_files_by_path[path])
            else:
                if plan.new_files_required:
                    # Create new file
                    new_file = ProjectFile(path=path, content="", language=self._detect_lang(path))
                    original.files.append(new_file)
                    project_files_by_path[path] = new_file
                    filtered_targets.append(new_file)
                    logger.info(f"EditPipeline: Created new file '{path}' as required by plan")
                else:
                    # Warning and skip
                    warning_msg = f"Target file '{path}' in edit plan does not exist in the project and new_files_required is false."
                    logger.warning(warning_msg)
                    self.warnings.append(warning_msg)

        if not filtered_targets:
            raise ValueError(
                "Planner error: All target files are invalid or missing, and no new files were required. Aborting edit."
            )

        # Step 3: Build surgical edit prompt for only the filtered target files
        edit_prompt = self._prompt_builder.build(filtered_targets, instruction)

        # Step 4: Call AI provider to generate edits
        raw_response = await provider.generate_raw(edit_prompt)

        # Step 5: Parse AI response into file patches
        patches = self._parse_patches(raw_response, original.project_type)

        # Step 6: Merge patches into original (protecting config files)
        merged_project = self._merger.merge(original, patches)

        # Step 6.5: Run validation engine
        from app.services.validation import validation_service
        merged_project.validation = validation_service.validate(merged_project)

        # Step 6.6: Run repair planner & autofix if validation has errors
        if not merged_project.validation.success:
            from app.services.repair import autofix_engine
            merged_project, repair_res = await autofix_engine.fix(merged_project, provider_name=provider_name)
            logger.info(f"EditPipeline AutoFix complete | id={merged_project.id} | {repair_res.summary}")

        changed = [f.path for f in patches]
        summary = (
            f"Applied '{instruction[:80]}' — "
            f"modified {len(changed)} file(s): {', '.join(changed[:5])}"
            + (" ..." if len(changed) > 5 else "")
        )
        if self.warnings:
            summary += f" | Warnings: {'; '.join(self.warnings)}"
            
        logger.info(f"EditPipeline complete: {summary}")
        return merged_project, summary

    def _detect_lang(self, path: str) -> str:
        ext = Path(path).suffix.lower()
        return {
            ".tsx": "tsx",
            ".ts": "typescript",
            ".jsx": "jsx",
            ".js": "javascript",
            ".css": "css",
            ".html": "html",
            ".json": "json"
        }.get(ext, "text")

    def _parse_patches(self, raw_response: str, project_type: str) -> list[ProjectFile]:
        """Extract file patches from the AI's JSON response."""
        json_match = re.search(r'\{.*?"files"\s*:\s*\[.*?\]\s*\}', raw_response, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                patches = []
                for item in data.get("files", []):
                    if "path" in item and "content" in item:
                        patches.append(ProjectFile(
                            path=item["path"],
                            content=item["content"],
                            language=item.get("language") or _infer_language(
                                Path(item["path"]).suffix
                            ),
                        ))
                if patches:
                    return patches
            except json.JSONDecodeError as e:
                logger.warning(f"EditPipeline: JSON parse failed: {e}")

        # Fallback: use the existing ResponseParser
        logger.info("EditPipeline: Falling back to ResponseParser")
        try:
            project = self._parser.parse(raw_response, project_type)
            return project.files
        except Exception as e:
            logger.error(f"EditPipeline: ResponseParser fallback failed: {e}")
            return []


# ── Singleton ─────────────────────────────────────────────────────────────────
edit_pipeline = EditPipeline()
