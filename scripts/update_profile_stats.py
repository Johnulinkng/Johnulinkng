#!/usr/bin/env python3
"""Refresh public metrics for the profile. Python 3.9+ and Git are sufficient."""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import sleep
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
GITHUB_API = "https://api.github.com"
LOGIN = "Johnulinkng"
SOURCE_REPOSITORY = "Johnulinkng/-ai-update-"
SOURCE_SUFFIXES = {".cjs", ".css", ".html", ".js", ".jsx", ".mjs", ".py", ".scss", ".ts", ".tsx"}
NON_SOURCE_DIRS = {"build", "coverage", "dist", "node_modules", "vendor"}
STAT_IDS = ("repos", "stars", "commits", "lines")
GRAPHQL = """
query ProfilePublicRepos($login: String!, $after: String) {
  user(login: $login) {
    repositories(first: 100, after: $after, privacy: PUBLIC, ownerAffiliations: [OWNER]) {
      totalCount
      nodes { stargazerCount }
      pageInfo { hasNextPage endCursor }
    }
  }
}
"""


class GitHubError(Exception):
    """GitHub data could not be retrieved completely."""


def request_json(endpoint, *, token=None, payload=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Hans-profile-stats",
    }
    if payload is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(GITHUB_API + endpoint, headers=headers, data=payload)
    for attempt in range(3):
        try:
            with urlopen(request, timeout=20) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code not in {429, 500, 502, 503, 504} or attempt == 2:
                raise GitHubError(f"GitHub returned HTTP {error.code} for {endpoint.split('?')[0]}.") from None
        except (URLError, TimeoutError, ConnectionError) as error:
            if attempt == 2:
                raise GitHubError(f"GitHub connection failed for {endpoint.split('?')[0]}: {type(error).__name__}.") from None
        sleep(2 ** attempt)


def graphql_repo_stats(token):
    cursor = None
    repository_count = 0
    stars = 0
    while True:
        payload = json.dumps({"query": GRAPHQL, "variables": {"login": LOGIN, "after": cursor}}).encode()
        response = request_json("/graphql", token=token, payload=payload)
        if response.get("errors") or not response.get("data", {}).get("user"):
            raise GitHubError("GitHub GraphQL did not return complete user repository data.")
        repositories = response["data"]["user"]["repositories"]
        nodes = repositories["nodes"]
        repository_count += len(nodes)
        stars += sum(repo["stargazerCount"] for repo in nodes)
        page = repositories["pageInfo"]
        if not page["hasNextPage"]:
            break
        if not page["endCursor"] or cursor == page["endCursor"]:
            raise GitHubError("GitHub GraphQL repository pagination stopped advancing.")
        cursor = page["endCursor"]
    if repository_count != repositories["totalCount"]:
        raise GitHubError("Public repository totals differed across GitHub GraphQL pages.")
    return repository_count, stars


def rest_repo_stats():
    repository_count = 0
    stars = 0
    page = 1
    while True:
        params = urlencode({"type": "owner", "sort": "full_name", "per_page": 100, "page": page})
        repositories = request_json(f"/users/{LOGIN}/repos?{params}")
        repository_count += len(repositories)
        stars += sum(repo["stargazers_count"] for repo in repositories)
        if len(repositories) < 100:
            return repository_count, stars
        page += 1


def public_repo_stats(token):
    if token:
        try:
            count, stars = graphql_repo_stats(token)
            public_count = request_json(f"/users/{LOGIN}")["public_repos"]
            if count != public_count:
                raise GitHubError("GraphQL repository visibility appears restricted for this token.")
            return count, stars
        except GitHubError as error:
            print(f"{error} Using the public REST repository listing.", file=sys.stderr)
    return rest_repo_stats()


def indexed_public_commits(today):
    start = today - timedelta(days=364)
    # Commit Search covers default branches and can lag recent commits.
    params = urlencode({"q": f"author:{LOGIN} is:public author-date:{start}..{today}", "per_page": 1})
    for attempt in range(3):
        data = request_json(f"/search/commits?{params}")
        if not data["incomplete_results"]:
            return data["total_count"]
        if attempt < 2:
            sleep(2 ** attempt)
    raise GitHubError("GitHub commit search returned incomplete results.")


def count_source_lines():
    """Count nonblank lines of tracked regular source files on the default branch."""
    with TemporaryDirectory(prefix="hans-profile-loc-") as workdir:
        checkout = Path(workdir) / "source"
        git = ("git", "-c", "core.hooksPath=/dev/null")
        subprocess.run(
            (*git, "clone", "--quiet", "--depth=1", "--no-tags", "--template=",
             f"https://github.com/{SOURCE_REPOSITORY}.git", str(checkout)),
            check=True, timeout=120,
        )
        entries = subprocess.check_output((*git, "ls-files", "--stage", "-z"), cwd=checkout, timeout=15)
        revision = subprocess.check_output((*git, "rev-parse", "--short", "HEAD"), cwd=checkout, text=True, timeout=15).strip()
        lines = 0
        source_files = 0
        for entry in entries.split(b"\0"):
            if not entry.startswith((b"100644 ", b"100755 ")):
                continue
            path = PurePosixPath(os.fsdecode(entry.split(b"\t", 1)[1]))
            if path.suffix.lower() not in SOURCE_SUFFIXES or NON_SOURCE_DIRS.intersection(path.parts[:-1]):
                continue
            source_files += 1
            with (checkout / path).open("rb") as source:
                lines += sum(bool(line.strip()) for line in source)
    if not source_files:
        raise ValueError(f"No recognized source files in {SOURCE_REPOSITORY}@{revision}.")
    return lines, revision


def replace_readme(text, stats):
    marker = re.compile(r"(?m)^<!-- profile-stats:start -->\n.*?^<!-- profile-stats:end -->$", flags=re.DOTALL)
    if len(list(marker.finditer(text))) != 1:
        raise ValueError("Expected exactly one profile-stats marker block in README.md.")
    fields = {
        "Public repos": "repos",
        "Stars earned": "stars",
        "Public commits / 365d": "commits",
        "AI Observatory source lines": "lines",
    }
    row = " · ".join(f"**{label}** {stats[key]:,}" for label, key in fields.items())
    block = f"<!-- profile-stats:start -->\n{row}\n<!-- profile-stats:end -->"
    return marker.sub(lambda _: block, text)


def replace_svg(text, stats):
    for key in STAT_IDS:
        marker = re.compile(rf'(<(?:text|tspan)\b[^>]*\bid="stat-{key}"[^>]*>)[^<]*(</(?:text|tspan)>)')
        if len(list(marker.finditer(text))) != 1:
            raise ValueError(f'Expected exactly one text element with id="stat-{key}" in the SVG.')
        text = marker.sub(lambda match: f"{match[1]}{stats[key]:,}{match[2]}", text)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify both update targets and print metrics without writing.")
    args = parser.parse_args()
    repos, stars = public_repo_stats(os.environ.get("GITHUB_TOKEN"))
    commits = indexed_public_commits(datetime.now(timezone.utc).date())
    lines, revision = count_source_lines()
    stats = dict(repos=repos, stars=stars, commits=commits, lines=lines)
    readme_path = ROOT / "README.md"
    svg_path = ROOT / "assets" / "terminal.svg"
    # Check both markers before writing either document.
    readme = replace_readme(readme_path.read_text(encoding="utf-8"), stats)
    svg = replace_svg(svg_path.read_text(encoding="utf-8"), stats)
    if not args.check:
        readme_path.write_text(readme, encoding="utf-8")
        svg_path.write_text(svg, encoding="utf-8")
    print(json.dumps({**stats, "sourceRepository": SOURCE_REPOSITORY, "sourceRevision": revision}))


if __name__ == "__main__":
    try:
        main()
    except (GitHubError, OSError, subprocess.SubprocessError, KeyError, ValueError) as error:
        sys.exit(str(error))
