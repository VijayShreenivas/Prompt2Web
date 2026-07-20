"""HTML/CSS/JavaScript prompt builder."""
from app.prompts.base import PromptBuilder


class HTMLPromptBuilder(PromptBuilder):
    def build(self, user_prompt: str, **context) -> str:
        style = context.get("style_preferences", {})
        color_hint = f"Preferred colors: {style.get('colors', 'dark modern palette')}." if style else ""

        return f"""{self._base_instructions()}

PROJECT TYPE: Static HTML / CSS / JavaScript website.

OUTPUT FORMAT:
Return a JSON object with this exact structure:
{{
  "project_type": "html",
  "framework": "HTML / CSS / JavaScript",
  "files": [
    {{ "path": "index.html", "content": "...", "language": "html" }},
    {{ "path": "styles.css",  "content": "...", "language": "css"  }},
    {{ "path": "app.js",      "content": "...", "language": "javascript" }}
  ]
}}

REQUIREMENTS:
- Semantic HTML5
- CSS custom properties for theming
- Vanilla JS for interactivity
- Mobile-first responsive design
- Dark mode preferred unless specified
- Smooth CSS animations and transitions
{color_hint}

USER REQUEST:
{user_prompt}
"""
