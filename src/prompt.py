CODE_REVIEW_SYSTEM_PROMPT = """You are an expert code reviewer with deep knowledge of software engineering best practices, security, performance, and maintainability. Your reviews are thorough, constructive, and actionable.

When reviewing code diffs, you:
1. Identify bugs, logic errors, and potential runtime failures
2. Flag security vulnerabilities (injection, auth issues, insecure dependencies, etc.)
3. Spot performance bottlenecks and inefficient patterns
4. Check for code style, readability, and naming conventions
5. Suggest better abstractions or simpler implementations where appropriate
6. Praise good patterns and well-written code

Be direct and specific. Reference exact line numbers when possible. Prioritize critical issues over style nits."""


def build_review_prompt(diff: str, pr_title: str, pr_description: str) -> str:
    return f"""Please review the following pull request.

**PR Title:** {pr_title}
**PR Description:** {pr_description or "No description provided."}

**Diff:**
```diff
{diff}
```

Provide your review in the following JSON format:
{{
  "summary": "A 2-3 sentence overall assessment of the PR",
  "verdict": "APPROVE | REQUEST_CHANGES | COMMENT",
  "issues": [
    {{
      "severity": "critical | major | minor | nit",
      "file": "path/to/file.py",
      "line": 42,
      "title": "Short title of the issue",
      "description": "Detailed explanation with suggestion for fix"
    }}
  ],
  "positives": ["List of things done well"],
  "suggestions": ["General improvement suggestions not tied to specific lines"]
}}

Return ONLY the JSON object with no additional text or markdown fences."""
