import os
import sys
from dotenv import load_dotenv
from src.reviewer import CodeReviewer
from src.github_client import GitHubClient

load_dotenv()


def main() -> None:
    anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY")
    github_token = os.environ.get("GITHUB_TOKEN")
    repo_name = os.environ.get("GITHUB_REPOSITORY")
    pr_number_str = os.environ.get("PR_NUMBER")

    missing = [
        name
        for name, val in {
            "ANTHROPIC_API_KEY": anthropic_api_key,
            "GITHUB_TOKEN": github_token,
            "GITHUB_REPOSITORY": repo_name,
            "PR_NUMBER": pr_number_str,
        }.items()
        if not val
    ]
    if missing:
        print(f"[ERROR] Missing required environment variables: {', '.join(missing)}")
        sys.exit(1)

    pr_number = int(pr_number_str)

    print(f"[INFO] Starting review for PR #{pr_number} in {repo_name}")

    gh_client = GitHubClient(token=github_token, repo_name=repo_name)
    reviewer = CodeReviewer(api_key=anthropic_api_key)

    metadata = gh_client.get_pr_metadata(pr_number)
    print(f"[INFO] PR title: {metadata['title']}")

    diff = gh_client.get_pr_diff(pr_number)
    if not diff.strip():
        print("[INFO] No diff found. Skipping review.")
        sys.exit(0)

    print("[INFO] Sending diff to Claude for review...")
    result = reviewer.review(
        diff=diff,
        pr_title=metadata["title"],
        pr_description=metadata["description"],
    )

    print(f"[INFO] Review complete. Verdict: {result.get('verdict')}")
    print(f"[INFO] Issues found: {len(result.get('issues', []))}")

    gh_client.post_full_review(pr_number=pr_number, review_result=result)
    print("[INFO] Review posted to PR successfully.")


if __name__ == "__main__":
    main()
