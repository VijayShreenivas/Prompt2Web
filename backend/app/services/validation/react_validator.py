import re
from typing import List, Tuple, Set
from app.models.project import ProjectObject
from app.services.validation.base import BaseValidator
from app.services.validation.models import ValidationError

class ReactValidator(BaseValidator):
    @property
    def name(self) -> str:
        return "react_validator"

    def validate(self, project: ProjectObject) -> Tuple[List[ValidationError], List[ValidationError]]:
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []

        # Hook list
        react_hooks = {
            "useState", "useEffect", "useContext", "useRef", "useReducer",
            "useCallback", "useMemo", "useLayoutEffect", "useTransition", "useDeferredValue"
        }

        for file in project.files:
            if not file.path.endswith((".jsx", ".tsx")):
                continue

            content = file.content
            lines = content.splitlines()

            # ── Check 1: Duplicate Imports ────────────────────────────────
            imported_sources = {}
            for line_idx, line in enumerate(lines, start=1):
                import_match = re.match(r"^import\s+.*?\s+from\s+['\"]([^'\"]+)['\"]", line.strip())
                if import_match:
                    source = import_match.group(1).strip()
                    if source in imported_sources:
                        warnings.append(ValidationError(
                            code="ERR_REACT_DUP_IMPORT",
                            category="syntax",
                            file=file.path,
                            message=f"Duplicate import of package '{source}' (already imported on line {imported_sources[source]}).",
                            severity="warning",
                            line=line_idx,
                            repairable=True,
                            suggested_fix="Consolidate duplicate imports into a single import statement."
                        ))
                    else:
                        imported_sources[source] = line_idx

            # ── Check 2: Conditional Hooks ────────────────────────────────
            # Look for hooks inside if-statements or ternary conditions
            # Match pattern: if (cond) { ... hook(...) ... }
            conditional_rx = re.compile(r"\b(if|for|while|switch)\b[^{]*?\{[^{}]*?\b(use[A-Z]\w*)\b", re.DOTALL)
            for match in conditional_rx.finditer(content):
                keyword = match.group(1)
                hook_name = match.group(2)
                # Find line number of match
                start_idx = match.start()
                line_no = content[:start_idx].count("\n") + 1
                errors.append(ValidationError(
                    code="ERR_REACT_CONDITIONAL_HOOK",
                    category="react",
                    file=file.path,
                    message=f"React Hook '{hook_name}' is called conditionally inside a '{keyword}' block. Hooks must be called at the top level.",
                    severity="error",
                    line=line_no,
                    repairable=False,
                    suggested_fix="Move the hook call to the top level of the component function, outside any loops or conditions."
                ))

            # Ternary hooks (e.g. cond ? useState(...) : null)
            ternary_hook_rx = re.compile(r"\?\s*\b(use[A-Z]\w*)\b")
            for match in ternary_hook_rx.finditer(content):
                hook_name = match.group(1)
                start_idx = match.start()
                line_no = content[:start_idx].count("\n") + 1
                errors.append(ValidationError(
                    code="ERR_REACT_CONDITIONAL_HOOK",
                    category="react",
                    file=file.path,
                    message=f"React Hook '{hook_name}' is called inside a ternary expression. Hooks must be called unconditionally.",
                    severity="error",
                    line=line_no,
                    repairable=False,
                    suggested_fix="Move the hook call to the top level of the component function."
                ))

            # ── Check 3: JSX Tag Balancing ────────────────────────────────
            # Basic validation of opening and closing tags in JSX/TSX
            # Strip comments first
            clean_content = re.sub(r"\{\/\*.*?\*\/\s*\}|<!--.*?-->", "", content, flags=re.DOTALL)
            
            # Match JSX tags (open, close, self-closing)
            # e.g., <div className="..."> or </div> or <img src="..." /> or <> or </>
            tag_pattern = re.compile(r"<(/?[A-Za-z0-9_:\.\-]+)(?:\s+[^>]*?)?(/?)>")
            tag_stack = []
            
            for match in tag_pattern.finditer(clean_content):
                tag_name = match.group(1)
                is_closing = tag_name.startswith("/")
                is_self_closing = match.group(2) == "/" or tag_name.lower() in {"img", "br", "hr", "input", "meta", "link"}
                
                if is_self_closing:
                    continue

                if is_closing:
                    tag_name = tag_name[1:]
                    if not tag_stack:
                        start_idx = match.start()
                        line_no = clean_content[:start_idx].count("\n") + 1
                        errors.append(ValidationError(
                            code="ERR_REACT_JSX_SYNTAX",
                            category="syntax",
                            file=file.path,
                            message=f"JSX Syntax Error: Unmatched closing tag '</{tag_name}>'.",
                            severity="error",
                            line=line_no,
                            repairable=False,
                            suggested_fix="Remove the extra closing tag or verify tag nesting."
                        ))
                    else:
                        opened_tag, opened_line = tag_stack.pop()
                        if opened_tag != tag_name:
                            start_idx = match.start()
                            line_no = clean_content[:start_idx].count("\n") + 1
                            errors.append(ValidationError(
                                code="ERR_REACT_JSX_SYNTAX",
                                category="syntax",
                                file=file.path,
                                message=f"JSX Syntax Error: Mismatched tag. Closed '</{tag_name}>' but expected '</{opened_tag}>' (opened on line {opened_line}).",
                                severity="error",
                                line=line_no,
                                repairable=False,
                                suggested_fix=f"Close '</{opened_tag}>' properly before closing '</{tag_name}>'."
                            ))
                else:
                    # Opening tag
                    start_idx = match.start()
                    line_no = clean_content[:start_idx].count("\n") + 1
                    tag_stack.append((tag_name, line_no))

            # Any unclosed tags remaining?
            for tag_name, opened_line in tag_stack:
                errors.append(ValidationError(
                    code="ERR_REACT_JSX_SYNTAX",
                    category="syntax",
                    file=file.path,
                    message=f"JSX Syntax Error: Unclosed opening tag '<{tag_name}>' from line {opened_line}.",
                    severity="error",
                    line=opened_line,
                    repairable=False,
                    suggested_fix=f"Add a matching closing tag '</{tag_name}>' or make it self-closing."
                ))

            # ── Check 4: Missing Component Imports ────────────────────────
            # Scan for components used in JSX (tags starting with uppercase, like <TaskInput />)
            # Find all used component names in JSX tags
            used_components: Set[Tuple[str, int]] = set()
            for match in tag_pattern.finditer(clean_content):
                tag_name = match.group(1)
                if tag_name.startswith("/"):
                    tag_name = tag_name[1:]
                
                # Component names start with uppercase letter
                if tag_name and tag_name[0].isupper() and tag_name != "React.Fragment":
                    # Get base name if it has dot (e.g. React.useState -> React)
                    base_name = tag_name.split(".")[0]
                    start_idx = match.start()
                    line_no = clean_content[:start_idx].count("\n") + 1
                    used_components.add((base_name, line_no))

            # Gather all defined or imported symbols in the file
            defined_symbols = set()
            
            # Find imports
            # e.g., import TaskInput from './TaskInput';
            # import { TaskInput, TaskList } from './Task';
            # import * as React from 'react';
            import_def_pattern = re.compile(
                r"import\s+(?:([A-Za-z0-9_]+)|(?:\{\s*([^{}]+?)\s*\})|(?:\*\s+as\s+([A-Za-z0-9_]+)))\s+from",
                re.MULTILINE
            )
            for imp_match in import_def_pattern.finditer(content):
                default_imp, curly_imps, namespace_imp = imp_match.groups()
                if default_imp:
                    defined_symbols.add(default_imp)
                if namespace_imp:
                    defined_symbols.add(namespace_imp)
                if curly_imps:
                    # Split comma-separated imports
                    for name in curly_imps.split(","):
                        # Handle 'alias as name'
                        name = name.strip()
                        if " as " in name:
                            defined_symbols.add(name.split(" as ")[1].strip())
                        else:
                            defined_symbols.add(name)

            # Find locally defined functions or constants
            # e.g. function TaskInput()
            # const TaskInput = () =>
            local_func_rx = re.compile(r"\b(?:function|const|class)\s+([A-Za-z0-9_]+)\b")
            for local_match in local_func_rx.finditer(content):
                defined_symbols.add(local_match.group(1))

            # Include standard React global namespace
            defined_symbols.add("React")

            # Check if any used component is not defined or imported
            for comp_name, line_no in used_components:
                if comp_name not in defined_symbols:
                    errors.append(ValidationError(
                        code="ERR_REACT_MISSING_IMPORT",
                        category="react",
                        file=file.path,
                        message=f"Component '{comp_name}' is used in JSX but is not imported or defined in the file.",
                        severity="error",
                        line=line_no,
                        repairable=True,
                        suggested_fix=f"Import component '{comp_name}' at the top of the file."
                    ))

        return errors, warnings
