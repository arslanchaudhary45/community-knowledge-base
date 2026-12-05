#!/usr/bin/env python3
"""Community Knowledge Base — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`knowledge_base`, then renders a
page or redirects. All rules (validation, ids, search, votes) live in
``knowledge_base.py``; nothing about articles is decided here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before:
python3 knowledge_base.py --help
"""

from __future__ import annotations

import os
import sys

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import knowledge_base

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Community Knowledge Base"
APP_TAGLINE = "Community-written guides and FAQs, searchable in one place"


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index() -> str:
    """Dashboard: stat cards, write form and the searchable article list."""
    category = request.args.get("category", "all")
    tag = request.args.get("tag", "all")
    search = request.args.get("search", "")
    articles = knowledge_base.list_articles(category, tag, search)
    stats = knowledge_base.kb_stats()
    return render_template("index.html", articles=articles, stats=stats,
                           categories=knowledge_base.categories(),
                           tags=knowledge_base.tags(),
                           category=category, tag=tag, search=search)


@app.route("/article/<int:article_id>")
def article(article_id: int) -> str:
    """Show one article in full."""
    try:
        item = knowledge_base.get_article(article_id)
    except knowledge_base.KBError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    return render_template("article.html", article=item)


@app.route("/add", methods=["POST"])
def add() -> str:
    """Publish an article, then go back to the list."""
    try:
        article = knowledge_base.add_article(
            request.form.get("title", ""),
            request.form.get("author", ""),
            request.form.get("category", ""),
            request.form.get("body", ""),
            request.form.get("tags", ""))
    except knowledge_base.KBError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Published [{article['id']}] {article['title']!r}.", "success")
    return redirect(url_for("index"))


@app.route("/vote/<int:article_id>", methods=["POST"])
def vote(article_id: int) -> str:
    """Mark an article helpful, then go back to it."""
    try:
        article = knowledge_base.vote_helpful(article_id)
    except knowledge_base.KBError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Marked {article['title']!r} helpful — now "
          f"{article['helpful']} vote(s).", "success")
    return redirect(url_for("article", article_id=article_id))


@app.route("/delete/<int:article_id>", methods=["POST"])
def delete(article_id: int) -> str:
    """Delete an article, then go back to the list."""
    try:
        article = knowledge_base.delete_article(article_id)
    except knowledge_base.KBError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted article [{article['id']}] {article['title']!r}.",
          "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
