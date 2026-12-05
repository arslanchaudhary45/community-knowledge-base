#!/usr/bin/env python3
"""Community Knowledge Base — a searchable platform for
community-written guides and FAQs.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules (``load_articles`` / ``save_articles`` plus
``add_article``, ``list_articles``, ``vote_helpful``,
``delete_article`` and ``kb_stats``). They raise :class:`KBError` on
bad input or a missing article instead of printing or exiting, so the
command-line app and the Flask web app (``app.py``) can both use them.

The ``cmd_*`` functions at the bottom are the thin command-line
wrappers: they turn parsed arguments into service calls and print the
results. ``app.py`` does the same for HTTP requests.

Articles are stored in ``kb.json`` next to this file. Standard
library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb.json")

SEED_ARTICLES = [
    {
        "id": 1,
        "title": "How do I deploy a Flask app on Vercel?",
        "author": "Ayesha Khan",
        "category": "Deployment",
        "tags": ["flask", "vercel", "deployment"],
        "body": "Put your Flask app in api/index.py, add a vercel.json "
                "with a Python runtime, and deploy with `vercel deploy`. "
                "Keep secrets in environment variables, not in code.",
        "helpful": 24,
        "created": "2026-11-02",
    },
    {
        "id": 2,
        "title": "Git basics: branching without breaking things",
        "author": "Bilal Ahmed",
        "category": "Git & GitHub",
        "tags": ["git", "branching"],
        "body": "Create a branch per feature with `git checkout -b "
                "feature/name`. Commit small and often, push the branch, "
                "and open a pull request — never commit straight to main.",
        "helpful": 31,
        "created": "2026-11-05",
    },
    {
        "id": 3,
        "title": "What is a virtual environment and why use one?",
        "author": "Sara Malik",
        "category": "Python",
        "tags": ["python", "venv", "beginner"],
        "body": "A virtual environment is an isolated folder of Python "
                "packages for one project. Create one with "
                "`python -m venv .venv`, activate it, then install with "
                "pip — your system Python stays clean.",
        "helpful": 18,
        "created": "2026-11-09",
    },
    {
        "id": 4,
        "title": "FAQ: How do I reset a forgotten password?",
        "author": "Usman Tariq",
        "category": "FAQ",
        "tags": ["faq", "account"],
        "body": "Use the 'Forgot password' link on the sign-in page. "
                "You will get a reset link by email — it expires after "
                "one hour. If it never arrives, check spam, then ask an "
                "admin to resend it.",
        "helpful": 12,
        "created": "2026-11-12",
    },
]


class KBError(ValueError):
    """Raised when a knowledge-base operation is invalid (bad input, missing article)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_articles() -> list[dict]:
    """Load all articles from :data:`DATA_FILE`.

    Returns the seed demo data when the file does not exist yet, and an
    empty list when it is corrupted (a warning is printed to stderr).
    """
    if not os.path.exists(DATA_FILE):
        return [dict(a) for a in SEED_ARTICLES]
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting with an "
                  "empty list.", file=sys.stderr)
            return []
    return data if isinstance(data, list) else []


def save_articles(articles: list[dict]) -> None:
    """Persist ``articles`` to :data:`DATA_FILE` as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Pure helpers (no I/O)
# ---------------------------------------------------------------------------

def next_id(articles: list[dict]) -> int:
    """Return the next free article id for ``articles``."""
    return max((a["id"] for a in articles), default=0) + 1


def find_article(articles: list[dict], article_id: int) -> dict | None:
    """Return the article with ``article_id``, or ``None``."""
    for article in articles:
        if article["id"] == article_id:
            return article
    return None


def parse_tags(value: str) -> list[str]:
    """Split a comma-separated tag string into a clean list."""
    return [tag.strip().lower() for tag in value.split(",") if tag.strip()]


def format_article(article: dict) -> str:
    """Render one article as a multi-line string for the command line."""
    tags = ", ".join(article["tags"]) if article["tags"] else "-"
    return (
        f"[{article['id']}] {article['title']}\n"
        f"    by {article['author']} | {article['category']} | "
        f"tags: {tags} | helpful: {article['helpful']} | "
        f"{article['created']}\n"
        f"    {article['body']}"
    )


# ---------------------------------------------------------------------------
# Service operations
# ---------------------------------------------------------------------------

def add_article(title: str, author: str, category: str, body: str,
                tags: str = "") -> dict:
    """Create an article, persist it and return it.

    Raises :class:`KBError` when the title, author, category or body
    is blank.
    """
    title = title.strip()
    author = author.strip()
    category = category.strip()
    body = body.strip()
    if not title:
        raise KBError("Title is required.")
    if not author:
        raise KBError("Author is required.")
    if not category:
        raise KBError("Category is required.")
    if not body:
        raise KBError("Body is required.")
    articles = load_articles()
    article = {
        "id": next_id(articles),
        "title": title,
        "author": author,
        "category": category,
        "tags": parse_tags(tags),
        "body": body,
        "helpful": 0,
        "created": date.today().isoformat(),
    }
    articles.append(article)
    save_articles(articles)
    return article


def list_articles(category: str = "all", tag: str = "all",
                  search: str = "") -> list[dict]:
    """Return articles filtered by category/tag and search text.

    Search matches the title, body, author and tags. Results are
    sorted by helpful votes, highest first.
    """
    articles = load_articles()
    if category != "all":
        articles = [a for a in articles
                    if a["category"].lower() == category.lower()]
    if tag != "all":
        articles = [a for a in articles
                    if tag.strip().lower() in a["tags"]]
    query = search.strip().lower()
    if query:
        articles = [a for a in articles
                    if query in a["title"].lower()
                    or query in a["body"].lower()
                    or query in a["author"].lower()
                    or any(query in t for t in a["tags"])]
    articles.sort(key=lambda a: (-a["helpful"], a["title"].lower()))
    return articles


def categories() -> list[str]:
    """Return the sorted list of categories used by stored articles."""
    return sorted({a["category"] for a in load_articles()})


def tags() -> list[str]:
    """Return the sorted list of tags used by stored articles."""
    return sorted({t for a in load_articles() for t in a["tags"]})


def get_article(article_id: int) -> dict:
    """Return one article.

    Raises :class:`KBError` when the article is missing.
    """
    article = find_article(load_articles(), article_id)
    if article is None:
        raise KBError(f"No article with id {article_id}.")
    return article


def vote_helpful(article_id: int) -> dict:
    """Add one helpful vote to an article and return it.

    Raises :class:`KBError` when the article is missing.
    """
    articles = load_articles()
    article = find_article(articles, article_id)
    if article is None:
        raise KBError(f"No article with id {article_id}.")
    article["helpful"] += 1
    save_articles(articles)
    return article


def delete_article(article_id: int) -> dict:
    """Delete an article and return it.

    Raises :class:`KBError` when the article is missing.
    """
    articles = load_articles()
    article = find_article(articles, article_id)
    if article is None:
        raise KBError(f"No article with id {article_id}.")
    articles.remove(article)
    save_articles(articles)
    return article


def kb_stats() -> dict[str, int]:
    """Return ``{"total", "categories", "tags", "helpful"}``."""
    articles = load_articles()
    return {
        "total": len(articles),
        "categories": len({a["category"] for a in articles}),
        "tags": len({t for a in articles for t in a["tags"]}),
        "helpful": sum(a["helpful"] for a in articles),
    }


# ---------------------------------------------------------------------------
# Command-line wrappers (thin: arguments -> service -> printed output)
# ---------------------------------------------------------------------------

def cmd_add(args: argparse.Namespace) -> int:
    """Add an article from parsed CLI arguments."""
    try:
        article = add_article(args.title, args.author, args.category,
                              args.body, args.tags)
    except KBError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added article [{article['id']}] {article['title']!r}.")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """List articles from parsed CLI arguments."""
    articles = list_articles(args.category, args.tag, args.search)
    if not articles:
        print("No articles found.")
        return 0
    for article in articles:
        print(format_article(article))
    return 0


def cmd_view(args: argparse.Namespace) -> int:
    """Show one article from parsed CLI arguments."""
    try:
        article = get_article(args.id)
    except KBError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(format_article(article))
    return 0


def cmd_vote(args: argparse.Namespace) -> int:
    """Vote an article helpful from parsed CLI arguments."""
    try:
        article = vote_helpful(args.id)
    except KBError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Marked [{article['id']}] {article['title']!r} helpful — "
          f"now {article['helpful']} vote(s).")
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    """Delete an article from parsed CLI arguments."""
    try:
        article = delete_article(args.id)
    except KBError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted article [{article['id']}] {article['title']!r}.")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    """Show knowledge-base stats from parsed CLI arguments."""
    stats = kb_stats()
    print(f"Total articles: {stats['total']}")
    print(f"Categories: {stats['categories']} | Tags: {stats['tags']} | "
          f"Helpful votes: {stats['helpful']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="knowledge_base.py",
        description="Community Knowledge Base — searchable guides and FAQs.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Write a new article.")
    p_add.add_argument("title", help="Article title.")
    p_add.add_argument("author", help="Author name.")
    p_add.add_argument("--category", required=True, help="Category.")
    p_add.add_argument("--body", required=True, help="Article text.")
    p_add.add_argument("--tags", default="",
                       help="Comma-separated tags, e.g. git,branching.")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="List articles.")
    p_list.add_argument("--category", default="all", help="Filter by category.")
    p_list.add_argument("--tag", default="all", help="Filter by tag.")
    p_list.add_argument("--search", default="", help="Search title/body/author/tags.")
    p_list.set_defaults(func=cmd_list)

    p_view = sub.add_parser("view", help="Show one article.")
    p_view.add_argument("id", type=int, help="Article id.")
    p_view.set_defaults(func=cmd_view)

    p_vote = sub.add_parser("vote", help="Mark an article helpful.")
    p_vote.add_argument("id", type=int, help="Article id.")
    p_vote.set_defaults(func=cmd_vote)

    p_delete = sub.add_parser("delete", help="Delete an article.")
    p_delete.add_argument("id", type=int, help="Article id.")
    p_delete.set_defaults(func=cmd_delete)

    p_stats = sub.add_parser("stats", help="Show knowledge-base statistics.")
    p_stats.set_defaults(func=cmd_stats)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
