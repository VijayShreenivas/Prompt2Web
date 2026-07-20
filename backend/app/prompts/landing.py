"""Landing page prompt builder."""
from app.prompts.base import PromptBuilder


class LandingPromptBuilder(PromptBuilder):
    def build(self, user_prompt: str, **context) -> str:
        return f"""{self._base_instructions()}

PROJECT TYPE: Marketing / Landing Page (HTML / CSS / JavaScript).

REQUIRED SECTIONS (include all):
1. Sticky navigation bar with logo and CTA button
2. Hero section with bold headline, sub-headline, and primary CTA
3. Social proof / features / benefits section (3–6 cards)
4. How it works / steps section
5. Pricing section (3 tiers preferred)
6. Testimonials section with quotes
7. FAQ accordion section
8. Final CTA / newsletter signup section
9. Footer with links and copyright

OUTPUT FORMAT:
Return a JSON object:
{{
  "project_type": "landing",
  "framework": "HTML / CSS / JavaScript",
  "files": [
    {{ "path": "index.html", "content": "...", "language": "html" }},
    {{ "path": "styles.css",  "content": "...", "language": "css"  }},
    {{ "path": "app.js",      "content": "...", "language": "javascript" }}
  ]
}}

DESIGN REQUIREMENTS:
- Gradient hero background
- High-contrast CTA buttons
- Smooth scroll and reveal animations
- Mobile-first responsive

USER REQUEST:
{user_prompt}
"""
