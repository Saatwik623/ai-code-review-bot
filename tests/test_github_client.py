import pytest
from unittest.mock import MagicMock, patch, PropertyMock
from github import GithubException
from src.github_client import GitHubClient


def _make_file(filename, patch_text):
    f = MagicMock()
    f.filename = filename
    f.patch = patch_text
    return f


def _make_pr(title="Test PR", body="Description", sha="abc123"):
    pr = MagicMock()
    pr.title = title
    pr.body = body
    pr.user.login = "test-user"
    pr.base.ref = "main"
    pr.head.ref = "feature/test"
    pr.head.sha = sha
    return pr


@pytest.fixture
def gh_client():
    with patch("src.github_client.Github") as mock_gh_cls:
        mock_gh = MagicMock()
        mock_gh_cls.return_value = mock_gh
        client = GitHubClient(token="fake-token", repo_name="owner/repo")
        client._gh = mock_gh
        client._repo = mock_gh.get_repo.return_value
        return client


class TestGitHubClient:
    def test_get_pr_diff_combines_file_patches(self, gh_client):
        pr = _make_pr()
        pr.get_files.return_value = [
            _make_file("app.py", "@@ -1,3 +1,4 @@\n+new line"),
            _make_file("utils.py", "@@ -5,6 +5,7 @@\n+another line"),
        ]
        gh_client._repo.get_pull.return_value = pr

        diff = gh_client.get_pr_diff(1)

        assert "app.py" in diff
        assert "utils.py" in diff
        assert "+new line" in diff

    def test_get_pr_diff_skips_files_without_patch(self, gh_client):
        pr = _make_pr()
        pr.get_files.return_value = [
            _make_file("binary.png", None),
            _make_file("app.py", "@@ -1 +1 @@\n+change"),
        ]
        gh_client._repo.get_pull.return_value = pr

        diff = gh_client.get_pr_diff(1)
        assert "app.py" in diff
        assert "binary.png" in diff  # header still included

    def test_get_pr_metadata_returns_correct_fields(self, gh_client):
        gh_client._repo.get_pull.return_value = _make_pr("Fix bug", "Fixes #42")

        meta = gh_client.get_pr_metadata(1)

        assert meta["title"] == "Fix bug"
        assert meta["description"] == "Fixes #42"
        assert meta["author"] == "test-user"
        assert meta["base_branch"] == "main"

    def test_get_pr_metadata_handles_none_body(self, gh_client):
        gh_client._repo.get_pull.return_value = _make_pr(body=None)

        meta = gh_client.get_pr_metadata(1)
        assert meta["description"] == ""

    def test_post_review_comment_calls_create_issue_comment(self, gh_client):
        pr = _make_pr()
        gh_client._repo.get_pull.return_value = pr

        gh_client.post_review_comment(1, "Nice work!")

        pr.create_issue_comment.assert_called_once_with("Nice work!")

    def test_post_full_review_falls_back_on_github_exception(self, gh_client):
        pr = _make_pr()
        gh_client._repo.get_pull.return_value = pr
        gh_client._repo.get_commit.return_value = MagicMock()
        pr.create_review.side_effect = GithubException(422, "Unprocessable", {})

        review = {
            "summary": "Looks good",
            "verdict": "APPROVE",
            "issues": [],
            "positives": [],
            "suggestions": [],
        }
        gh_client.post_full_review(1, review)

        pr.create_issue_comment.assert_called_once()

    def test_post_full_review_maps_verdict_to_github_event(self, gh_client):
        pr = _make_pr()
        gh_client._repo.get_pull.return_value = pr
        gh_client._repo.get_commit.return_value = MagicMock()

        for verdict, expected_event in [
            ("APPROVE", "APPROVE"),
            ("REQUEST_CHANGES", "REQUEST_CHANGES"),
            ("COMMENT", "COMMENT"),
        ]:
            pr.create_review.reset_mock()
            gh_client.post_full_review(1, {"summary": "", "verdict": verdict, "issues": [], "positives": [], "suggestions": []})
            call_kwargs = pr.create_review.call_args[1]
            assert call_kwargs["event"] == expected_event
