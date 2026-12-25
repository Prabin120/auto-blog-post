# auto-blog-post

Autonomous multi-agent blogging and publishing workflow powered by **CrewAI**, **LiteLLM**, **Telegram Bot controls**, **LinkedIn integration**, **FastAPI**, and **Docker**.

> Built to research topics, draft structured articles, manage publishing queues, and operate daily via Telegram commands or scheduled runs.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10–3.13](https://img.shields.io/badge/Python-3.10--3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![uv](https://img.shields.io/badge/Package%20Manager-uv-DE5FE9)](https://docs.astral.sh/uv/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](docker-compose.yml)

---

## Key Features

- **Multi-Agent CrewAI Pipeline** (`src/blog_post_ai/crew.py`, `config/`) — configurable agents and tasks using CrewAI (`crewai[google-genai,tools]`) and LiteLLM.
- **Telegram Master Bot** (`src/blog_post_ai/master_bot.py`, `ai_intent.py`, `notifications.py`, `handlers/`) — trigger runs, inspect status, and receive notifications remotely.
- **Scheduled Daily Execution** (`run_daily.py`, `supervisor.py`) — automated scheduling with process supervision.
- **Blog Queue & Publishing** (`blogs.json`, `blog-posts/`, `uploaded-blogs/`, `upload_blogs.py`) — tracks generated vs. uploaded articles.
- **LinkedIn Integration** (`src/blog_post_ai/linkedin_manager.py`, `get_linkedin_keys.py`) — env-configured LinkedIn token helper and post manager.
- **Containerized Setup** (`Dockerfile`, `docker-compose.yml`) — reproducible deployment with `uv`.

---

## Project Structure

```text
auto-blog-post/
├── src/blog_post_ai/
│   ├── config/              # Agent & task YAML configs
│   ├── handlers/            # Telegram bot command handlers
│   ├── tools/               # Custom agent tools
│   ├── crew.py              # CrewAI orchestration
│   ├── main.py              # Crew entrypoints (run/train/replay/test)
│   ├── master_bot.py        # Telegram master bot entrypoint
│   ├── ai_intent.py         # Intent parsing for bot commands
│   ├── linkedin_manager.py  # LinkedIn publishing helper
│   ├── notifications.py     # Notification delivery
│   └── models.py            # Pydantic models
├── run_daily.py             # Daily scheduler
├── supervisor.py            # Runtime supervisor
├── upload_blogs.py          # Blog upload runner
├── get_linkedin_keys.py     # LinkedIn OAuth/env helper
├── blogs.json               # Blog metadata & status tracking
├── blog-posts/              # Generated drafts
├── uploaded-blogs/          # Uploaded archive
├── knowledge/               # Supporting knowledge files
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
```

---

## Quick Start

### Prerequisites

- Python `>=3.10,<3.14`
- [`uv`](https://docs.astral.sh/uv/) (recommended) or Docker Compose
- Environment variables configured in a local `.env` file (never commit `.env`): LLM API key(s) for LiteLLM / Google GenAI, Telegram bot token (if using `bot`), and LinkedIn OAuth variables (if using LinkedIn publishing).

### Run Locally with `uv`

```bash
git clone https://github.com/Prabin120/auto-blog-post.git
cd auto-blog-post

# Install dependencies
uv sync

# Run the CrewAI blog pipeline
uv run run_crew

# Start the Telegram master bot
uv run bot

# Or run the scheduled daily workflow
uv run python run_daily.py
```

### Run with Docker Compose

```bash
docker compose up --build -d
```

---

## Want to Build Production AI Agents Like This?

- **Portfolio:** [prabin-sharma-portfolio.vercel.app](https://prabin-sharma-portfolio.vercel.app/)
- **Book a 1:1 / Consulting Call:** [topmate.io/prabin_sharma10](https://topmate.io/prabin_sharma10)
- **Claude Certified Architect Exam Prep:** [topmate.io/prabin_sharma10/2481091](https://topmate.io/prabin_sharma10/2481091)
- **More Projects:** [company-os](https://github.com/Prabin120/company-os) · [browser-buddy](https://github.com/Prabin120/browser-buddy) · [knowledge-hub-backend](https://github.com/Prabin120/knowledge-hub-backend)

---

## License

Licensed under the [MIT License](LICENSE) — © 2026 [Prabin Sharma](https://github.com/Prabin120).
