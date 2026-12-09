import json
import re
from django.conf import settings


def get_gemini_key() -> str:
    import os
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        key = getattr(settings, 'GEMINI_API_KEY', '')
    return key


def analyze_idea(title: str, description: str) -> dict | None:
    api_key = get_gemini_key()
    if not api_key:
        return None

    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.0-flash")

        prompt = f"""Analyze this business idea and return a detailed JSON breakdown.
Consider the Nigerian market context. All monetary values must be in Nigerian Naira (₦).

Title: {title}
Description: {description}

Return valid JSON only (no markdown, no code fences) with exactly this structure:
{{
  "overview": "2-3 sentence overview of the idea and why it works",
  "target_market": "Who the ideal customers are",
  "steps": ["Step 1: ...", "Step 2: ...", "Step 3: ...", "Step 4: ...", "Step 5: ..."],
  "weekly_milestones": [
    {{"week": 1, "task": "..."}},
    {{"week": 2, "task": "..."}},
    {{"week": 3, "task": "..."}},
    {{"week": 4, "task": "..."}}
  ],
  "resources_needed": ["resource 1", "resource 2", "resource 3"],
  "challenges": ["challenge 1", "challenge 2", "challenge 3"],
  "success_metrics": ["metric 1", "metric 2", "metric 3"],
  "revenue_potential": "estimated monthly revenue range in NGN",
  "daily_actions": ["action 1", "action 2", "action 3"],
  "weekly_actions": ["action 1", "action 2", "action 3"],
  "startup_cost_estimate": "₦X,XXX - ₦XX,XXX estimated startup cost range in NGN with brief breakdown",
  "monthly_expenses_estimate": "₦X,XXX estimated monthly operating costs in NGN",
  "breakeven_timeline": "X months - how long before the business breaks even",
  "savings_plan": "Practical advice on how to save up for this business as a Nigerian entrepreneur, including specific amounts and timeline"
}}"""

        response = model.generate_content(prompt)
        return _parse_json(response.text)

    except Exception:
        return None


def _parse_json(text: str) -> dict | None:
    try:
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            return json.loads(match.group())
    except (json.JSONDecodeError, AttributeError):
        pass
    return None
