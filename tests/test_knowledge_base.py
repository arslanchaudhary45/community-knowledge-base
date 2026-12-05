"""Unit tests for the Community Knowledge Base service layer.

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest

Tests use a temporary data file (``knowledge_base.DATA_FILE`` is
pointed at ``tmp_path``), so they never touch the real ``kb.json``.
"""

from __future__ import annotations

import json
from datetime import date

import pytest

import knowledge_base


@pytest.fixture(autouse=True)
def isolated_data_file(tmp_path, monkeypatch):
    """Point the service at a fresh empty temporary data file per test."""
    data_file = tmp_path / "kb.json"
    data_file.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(knowledge_base, "DATA_FILE", str(data_file))


def test_seed_articles_present_when_no_file(tmp_path, monkeypatch):
    """The knowledge base ships with four demo articles."""
    monkeypatch.setattr(knowledge_base, "DATA_FILE", str(tmp_path / "missing.json"))
    articles = knowledge_base.load_articles()
    assert len(articles) == 4
    assert articles[0]["title"].startswith("How do I deploy")


def test_add_article_defaults():
    """A new article gets an id, zero votes and today's date."""
    article = knowledge_base.add_article("Title", "Ayesha", "Python",
                                         "Body text.", tags="python, venv")
    assert article["id"] == 1
    assert article["tags"] == ["python", "venv"]
    assert article["helpful"] == 0
    assert article["created"] == date.today().isoformat()


def test_add_article_rejects_blank_fields():
    """Blank title, author, category or body is refused."""
    with pytest.raises(knowledge_base.KBError, match="Title is required"):
        knowledge_base.add_article("  ", "A", "C", "B")
    with pytest.raises(knowledge_base.KBError, match="Author is required"):
        knowledge_base.add_article("T", "  ", "C", "B")
    with pytest.raises(knowledge_base.KBError, match="Category is required"):
        knowledge_base.add_article("T", "A", "  ", "B")
    with pytest.raises(knowledge_base.KBError, match="Body is required"):
        knowledge_base.add_article("T", "A", "C", "  ")


def test_parse_tags_cleans_input():
    """Tags are lowercased, stripped and empties dropped."""
    assert knowledge_base.parse_tags(" Git,  Python ,, venv ") == ["git", "python", "venv"]
    assert knowledge_base.parse_tags("") == []


def test_list_articles_filters_and_search():
    """Category, tag and search filters all work."""
    knowledge_base.add_article("Git guide", "A", "Git", "Branching tips.",
                               tags="git, branching")
    knowledge_base.add_article("Flask guide", "B", "Python", "Flask tips.",
                               tags="flask")
    assert [a["title"] for a in knowledge_base.list_articles(category="git")] == ["Git guide"]
    assert [a["title"] for a in knowledge_base.list_articles(tag="flask")] == ["Flask guide"]
    assert [a["title"] for a in knowledge_base.list_articles(search="branching")] == ["Git guide"]
    assert [a["title"] for a in knowledge_base.list_articles(search="flask")] == ["Flask guide"]


def test_list_articles_sorted_by_helpful():
    """Most-voted articles come first."""
    knowledge_base.add_article("Unvoted", "A", "C", "Body.")
    voted = knowledge_base.add_article("Voted", "B", "C", "Body.")
    knowledge_base.vote_helpful(voted["id"])
    assert knowledge_base.list_articles()[0]["title"] == "Voted"


def test_get_article_and_missing_raises():
    """Getting an article works; a missing id is an error."""
    article = knowledge_base.add_article("Title", "A", "C", "Body.")
    assert knowledge_base.get_article(article["id"])["title"] == "Title"
    with pytest.raises(knowledge_base.KBError, match="No article with id 9"):
        knowledge_base.get_article(9)


def test_vote_helpful_increments():
    """Voting adds one helpful vote at a time."""
    article = knowledge_base.add_article("Title", "A", "C", "Body.")
    assert knowledge_base.vote_helpful(article["id"])["helpful"] == 1
    assert knowledge_base.vote_helpful(article["id"])["helpful"] == 2


def test_vote_missing_raises():
    """Voting on a missing article is an error."""
    with pytest.raises(knowledge_base.KBError, match="No article with id 9"):
        knowledge_base.vote_helpful(9)


def test_delete_article_removes_and_missing_raises():
    """Deleting removes the article; a missing id is an error."""
    article = knowledge_base.add_article("Gone", "A", "C", "Body.")
    deleted = knowledge_base.delete_article(article["id"])
    assert deleted["title"] == "Gone"
    assert knowledge_base.load_articles() == []
    with pytest.raises(knowledge_base.KBError, match="No article with id 1"):
        knowledge_base.delete_article(1)


def test_categories_and_tags():
    """Categories and tags are the sorted sets of stored values."""
    knowledge_base.add_article("A", "X", "Zebra", "Body.", tags="beta, alpha")
    knowledge_base.add_article("B", "X", "Apple", "Body.", tags="alpha, gamma")
    assert knowledge_base.categories() == ["Apple", "Zebra"]
    assert knowledge_base.tags() == ["alpha", "beta", "gamma"]


def test_kb_stats_counts():
    """Stats count articles, categories, tags and votes."""
    stats = knowledge_base.kb_stats()
    assert stats == {"total": 0, "categories": 0, "tags": 0, "helpful": 0}
    article = knowledge_base.add_article("A", "X", "C", "Body.", tags="t1, t2")
    knowledge_base.vote_helpful(article["id"])
    stats = knowledge_base.kb_stats()
    assert stats == {"total": 1, "categories": 1, "tags": 2, "helpful": 1}


def test_load_articles_survives_corrupted_file(tmp_path, monkeypatch):
    """A corrupted kb.json starts empty instead of crashing."""
    bad_file = tmp_path / "kb.json"
    bad_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(knowledge_base, "DATA_FILE", str(bad_file))
    assert knowledge_base.load_articles() == []


def test_save_and_load_round_trip():
    """Saved articles load back exactly."""
    knowledge_base.add_article("Round trip", "A", "C", "Body.")
    stored = json.loads(open(knowledge_base.DATA_FILE, encoding="utf-8").read())
    assert stored[0]["title"] == "Round trip"
    assert knowledge_base.load_articles()[0]["title"] == "Round trip"
