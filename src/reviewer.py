import json
import anthropic
from .prompt import CODE_REVIEW_SYSTEM_PROMPT, build_review_prompt

MAX_DIFF_CHARS = 80_000


class CodeReviewer:
    def __init__(self, api_key: str):
        self._client = anthropic.Anthropic(api_key=api_key)

    def review(self, diff: str, pr_title: str, pr_description: str) -> dict:
        if len(diff) > MAX_DIFF_CHARS:
            diff = diff[:MAX_DIFF_CHARS] + "\n\n[... diff truncated due to size ...]"

        prompt = build_review_prompt(diff, pr_title, pr_description)

        full_text = ""
        with self._client.messages.stream(
            model="claude-opus-4-8",
            max_tokens=4096,
            thinking={"type": "adaptive"},
            system=CODE_REVIEW_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            for text in stream.text_stream:
                full_text += text

        return self._parse_response(full_text)

    def _parse_response(self, raw: str) -> dict:
        raw = raw.strip()
        # Strip accidental markdown fences
        if raw.startswith("```"):
            raw = raw.split("```", 2)[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.rsplit("```", 1)[0].strip()

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # Return a safe fallback so the bot never crashes silently
            return {
                "summary": raw[:500] if raw else "Review could not be parsed.",
                "verdict": "COMMENT",
                "issues": [],
                "positives": [],
                "suggestions": [],
            }
