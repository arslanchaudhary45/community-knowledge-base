# Community Knowledge Base

Build a searchable platform for community-written guides and FAQs —
write an article with a category and tags, search across titles,
text, authors and tags, open any article in full, and vote the ones
that helped you.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Web app

```bash
python app.py
# open http://127.0.0.1:5000 (or set PORT=5001 python app.py)
```

The dashboard shows stat cards, a form to publish an article, and a
searchable, filterable article list sorted by helpful votes. Each
article has its own page with the full text and a helpful-vote
button. It ships with four demo articles so the page is not empty on
first run.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Architecture

- `knowledge_base.py` — service layer: articles in `kb.json`,
  validation, category/tag/search filtering, helpful votes and
  stats; thin `cmd_*` CLI wrappers on top.
- `app.py` — Flask app: thin routes that call the service functions.
- `templates/` — Jinja templates (`base.html`, `index.html`, `article.html`).
- `static/` — shared `style.css` and `app.js`.
- `tests/test_knowledge_base.py` — pytest unit tests for the service layer.

## CLI

```bash
python3 knowledge_base.py --help
python3 knowledge_base.py add "Git basics" "Ayesha Khan" --category "Git & GitHub" --body "Branch per feature." --tags git,branching
python3 knowledge_base.py list
python3 knowledge_base.py list --category Python --search venv
python3 knowledge_base.py view 1
python3 knowledge_base.py vote 1
python3 knowledge_base.py delete 1
python3 knowledge_base.py stats
```
