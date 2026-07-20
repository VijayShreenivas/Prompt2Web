"""React + Vite prompt builder."""
from app.prompts.base import PromptBuilder


class ReactPromptBuilder(PromptBuilder):
    def build(self, user_prompt: str, **context) -> str:
        return f"""{self._base_instructions()}

PROJECT TYPE: React + Vite + TypeScript application.

OUTPUT FORMAT:
Return a JSON object with this exact structure:
{{
  "project_type": "react",
  "framework": "React + Vite + TypeScript",
  "files": [
    {{ "path": "package.json",      "content": "...", "language": "json"       }},
    {{ "path": "vite.config.ts",    "content": "...", "language": "typescript" }},
    {{ "path": "index.html",        "content": "...", "language": "html"       }},
    {{ "path": "src/main.tsx",      "content": "...", "language": "tsx"        }},
    {{ "path": "src/App.tsx",       "content": "...", "language": "tsx"        }},
    {{ "path": "src/index.css",     "content": "...", "language": "css"        }},
    {{ "path": "src/components/...", "content": "...", "language": "tsx"       }}
  ]
}}

REQUIREMENTS:
- React 18 with TypeScript strict mode
- Functional components and hooks only
- CSS Modules or Tailwind for styling
- Responsive, accessible components
- Proper file structure with components folder

USER REQUEST:
{user_prompt}
"""
