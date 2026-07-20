"""Dashboard prompt builder."""
from app.prompts.base import PromptBuilder


class DashboardPromptBuilder(PromptBuilder):
    def build(self, user_prompt: str, **context) -> str:
        return f"""{self._base_instructions()}

PROJECT TYPE: Admin / Analytics Dashboard (React + Vite + TypeScript).

REQUIRED COMPONENTS:
1. Sidebar navigation with icons and collapsible sections
2. Top header bar with search, notifications, user avatar
3. KPI stat cards (4 minimum) with trend indicators
4. Line / bar chart area (use placeholder SVG or chart-ready div)
5. Data table with sortable columns and pagination
6. Recent activity / notifications panel
7. Dark mode optimized

OUTPUT FORMAT:
Return a JSON object with React component files:
{{
  "project_type": "dashboard",
  "framework": "React + Vite + TypeScript",
  "files": [
    {{ "path": "package.json",             "content": "...", "language": "json" }},
    {{ "path": "src/App.tsx",              "content": "...", "language": "tsx"  }},
    {{ "path": "src/components/Sidebar.tsx","content": "...", "language": "tsx"  }},
    {{ "path": "src/components/Header.tsx", "content": "...", "language": "tsx"  }},
    {{ "path": "src/components/StatCard.tsx","content": "...", "language": "tsx"  }},
    {{ "path": "src/styles/dashboard.css", "content": "...", "language": "css"  }}
  ]
}}

USER REQUEST:
{user_prompt}
"""
