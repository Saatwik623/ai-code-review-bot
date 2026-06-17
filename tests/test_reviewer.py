import json
import pytest
from unittest.mock import MagicMock, patch
from src.reviewer import CodeReviewer


MOCK_REVIEW = {
    "summary": "Good PR overall with one critical security issue.",
    "verdict": "REQUEST_CHANGES",
    "issues": [
        {
            "severity": "critical",
            "file": "app.py",
            "line": 10,
            "title": "SQL Injection vulnerability",
            "description": "User input is concatenated directly into the SQL query.",
        }
    ],
    "positives": ["Clean function structure"],
    "suggestions": ["Add input validation at the controller layer"],
}


@pytest.fixture
def reviewer():
    return CodeReviewer(api_key="test-key")


def _make_stream_mock(text: str):
    mock_stream = MagicMock()
    mock_stream.__enter__ = MagicMock(return_value=mock_stream)
    mock_stream.__exit__ = MagicMock(return_value=False)
    mock_stream.text_stream = iter([text])
    return mock_stream


class TestCodeReviewer:
    def test_review_returns_parsed_dict(self, reviewer):
        with patch.object(
            reviewer._client.messages,
            "stream",
            return_value=_make_stream_mock(json.dumps(MOCK_REVIEW)),
        ):
            result = reviewer.review("diff content", "Fix SQL injection", "")
        assert result["verdict"] == "REQUEST_CHANGES"
        assert len(result["issues"]) == 1
        assert result["issues"][0]["severity"] == "critical"

    def test_review_strips_markdown_fences(self, reviewer):
        fenced = f"```json\n{json.dumps(MOCK_REVIEW)}\n```"
        with patch.object(
            reviewer._client.messages,
            "stream",
            return_value=_make_stream_mock(fenced),
        ):
            result = reviewer.review("diff", "title", "desc")
        assert result["verdict"] == "REQUEST_CHANGES"

    def test_review_handles_invalid_json_gracefully(self, reviewer):
        with patch.object(
            reviewer._client.messages,
            "stream",
            return_value=_make_stream_mock("not valid json at all"),
        ):
            result = reviewer.review("diff", "title", "desc")
        assert result["verdict"] == "COMMENT"
        assert result["issues"] == []

    def test_review_truncates_large_diff(self, reviewer):
        large_diff = "x" * 100_000
        captured_prompts = []

        def capturing_stream(**kwargs):
            captured_prompts.append(kwargs["messages"][0]["content"])
            return _make_stream_mock(json.dumps(MOCK_REVIEW))

        with patch.object(reviewer._client.messages, "stream", side_effect=capturing_stream):
            reviewer.review(large_diff, "title", "desc")

        assert "truncated" in captured_prompts[0]

    def test_review_passes_pr_metadata_to_prompt(self, reviewer):
        captured = {}

        def capturing_stream(**kwargs):
            captured["messages"] = kwargs["messages"]
            return _make_stream_mock(json.dumps(MOCK_REVIEW))

        with patch.object(reviewer._client.messages, "stream", side_effect=capturing_stream):
            reviewer.review("diff", "My PR Title", "My PR description")

        content = captured["messages"][0]["content"]
        assert "My PR Title" in content
        assert "My PR description" in content

    def test_parse_empty_response(self, reviewer):
        with patch.object(
            reviewer._client.messages,
            "stream",
            return_value=_make_stream_mock(""),
        ):
            result = reviewer.review("diff", "title", "")
        assert isinstance(result, dict)
        assert "verdict" in result
