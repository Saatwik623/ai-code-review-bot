# AI Code Review Bot

An automated code review bot that triggers on every Pull Request and posts detailed, line-by-line feedback powered by [Claude Opus 4.8](https://www.anthropic.com/claude) (Anthropic's most capable model).

## Features

- Triggers automatically on PR open, update, and reopen via GitHub Actions
- Fetches the full PR diff and sends it to Claude with adaptive thinking enabled
- Posts a batched GitHub review with inline comments at the exact lines that have issues
- Classifies issues by severity: **Critical**, **Major**, **Minor**, **Nit**
- Returns a verdict: `APPROVE`, `REQUEST_CHANGES`, or `COMMENT`
- Gracefully falls back to issue comments if inline placement fails
- ~75% test coverage across core modules

## Demo

```
PR Opened → GitHub Action triggers → Claude reviews diff → Inline comments posted
```

```
🔴 CRITICAL: SQL Injection vulnerability
User input is concatenated directly into the SQL query.
Use parameterized queries instead: cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))

🟠 MAJOR: Missing error handling
This network call can raise ConnectionError but is not wrapped in a try/except.
```

## Project Structure

```
ai-code-review-bot/
├── .github/
│   └── workflows/
│       └── code-review.yml     # GitHub Actions workflow
├── src/
│   ├── __init__.py
│   ├── reviewer.py             # Claude API integration
│   ├── github_client.py        # GitHub API: fetch diff, post comments
│   └── prompt.py               # Prompt templates
├── tests/
│   ├── test_reviewer.py
│   └── test_github_client.py
├── main.py                     # Entry point
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Setup

### 1. Fork / clone this repo

```bash
git clone https://github.com/<your-username>/ai-code-review-bot.git
cd ai-code-review-bot
```

### 2. Add GitHub Secrets

Go to your repo → **Settings → Secrets and variables → Actions** → **New repository secret**:

| Secret | Value |
|---|---|
| `ANTHROPIC_API_KEY` | Your key from [console.anthropic.com](https://console.anthropic.com) |

> `GITHUB_TOKEN` is provided automatically by GitHub Actions — no setup needed.

### 3. The bot is now active

Open any Pull Request in your repository. The **AI Code Review** action will trigger, and within ~30 seconds you'll see inline review comments on the PR.

## Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and fill in environment variables
cp .env.example .env
# Edit .env with your keys and a real PR number

# Run locally against a real PR
python main.py
```

## Running Tests

```bash
# Run all tests
pytest

# With coverage report
pytest --cov=src --cov-report=term-missing
```

## How It Works

1. **GitHub Action** (`code-review.yml`) triggers on `pull_request` events
2. **`main.py`** reads environment variables and wires up the two clients
3. **`GitHubClient`** fetches the PR diff and metadata via PyGithub
4. **`CodeReviewer`** builds a structured prompt and calls Claude Opus 4.8 with:
   - `thinking: {type: "adaptive"}` — lets Claude reason deeply before answering
   - Streaming — avoids timeouts on large diffs
5. Claude returns a JSON review with per-issue severity, file, and line number
6. **`GitHubClient`** submits a batched GitHub review with all inline comments in one API call

## Tech Stack

- **Claude Opus 4.8** (Anthropic) — AI review engine
- **PyGithub** — GitHub REST API client
- **GitHub Actions** — CI/CD trigger
- **pytest** — unit testing
- **Docker** — containerization

## License
MIT

