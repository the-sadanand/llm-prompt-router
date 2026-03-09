# 🤖 LLM-Powered Prompt Router

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)
![Groq](https://img.shields.io/badge/LLM-Groq-orange)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker)
![License](https://img.shields.io/badge/License-MIT-green)

> An intelligent intent-classification service that routes your messages to specialised AI personas — powered by **Groq** (100% free, no credit card needed).

---

## 📌 Table of Contents

- [What is This?](#-what-is-this)
- [How It Works](#-how-it-works)
- [Project Structure](#-project-structure)
- [Tech Stack](#-tech-stack)
- [Prerequisites](#-prerequisites)
- [Getting Your Free Groq API Key](#-getting-your-free-groq-api-key)
- [Installation & Setup](#-installation--setup)
- [Running Without Docker](#-running-without-docker)
- [Running With Docker](#-running-with-docker)
- [How to Use the Router](#-how-to-use-the-router)
- [Expert Personas](#-expert-personas)
- [Environment Variables](#-environment-variables)
- [Project Files Explained](#-project-files-explained)
- [Log File Format](#-log-file-format)
- [Running Tests](#-running-tests)
- [GitHub Setup](#-github-setup)
- [Troubleshooting](#-troubleshooting)
- [Free Model Options on Groq](#-free-model-options-on-groq)

---

## 🧠 What is This?

Most real-world AI apps don't use a single giant prompt. They use a **classify → route → respond** pipeline:

1. A **fast, cheap LLM call** figures out what the user wants (coding help? data analysis? writing feedback? career advice?)
2. A **second, richer LLM call** uses a specialist prompt designed exactly for that task

This produces far better results than dumping everything into one generic prompt.

This project implements exactly that pattern in Python, using **Groq's free API** for blazing-fast inference.

---

## ⚙️ How It Works

```
┌─────────────────────────────────────────────────────────────┐
│                        User Message                         │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              Step 1 — Classify Intent                       │
│   Model: llama-3.1-8b-instant  |  temp=0  |  max_tokens=64 │
│   Returns: {"intent": "code",  "confidence": 0.97}         │
└───────────────────────────┬─────────────────────────────────┘
                            │
               ┌────────────▼────────────┐
               │  Confidence ≥ 0.7?      │
               │  Yes → use intent       │
               │  No  → use "unclear"    │
               └────────────┬────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              Step 2 — Pick Expert Persona                   │
│   code / data / writing / career / unclear                  │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              Step 3 — Generate Response                     │
│   Model: llama-3.3-70b-versatile  |  temp=0.4  |  1024 tok │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              Step 4 — Log to route_log.jsonl                │
│   intent, confidence, user_message, final_response          │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
                    Final Response to User
```

### Two-Model Strategy

| Call | Model | Temp | Max Tokens | Purpose |
|------|-------|------|------------|---------|
| Classifier | `llama-3.1-8b-instant` | 0.0 | 64 | Fast, deterministic intent detection |
| Generator | `llama-3.3-70b-versatile` | 0.4 | 1024 | High-quality expert response |

---

## 📁 Project Structure

```
prompt_router/
│
├── 📄 prompts.py            # All system prompts — single source of truth
├── 📄 router.py             # Core logic: classify_intent() + route_and_respond()
├── 📄 main.py               # CLI entry point (interactive / single / test mode)
├── 📄 tests.py              # 26 unit tests — all mocked, no API calls needed
│
├── 📄 requirements.txt      # Python dependencies (httpx, python-dotenv)
├── 📄 Dockerfile            # Multi-stage Python 3.12 slim image
├── 📄 docker-compose.yml    # Docker service definition
├── 📄 .dockerignore         # Files excluded from Docker build
├── 📄 .env.example          # Environment variable template (safe to commit)
├── 📄 .env                  # Your actual secrets — NEVER commit this
├── 📄 .gitignore            # Git ignore rules
│
└── 📄 route_log.jsonl       # Auto-generated log of all requests
```

---

## 🛠 Tech Stack

| Technology | Purpose |
|-----------|---------|
| **Python 3.12** | Core language |
| **Groq API** | Free, ultra-fast LLM inference |
| **llama-3.1-8b-instant** | Intent classification (fast + cheap) |
| **llama-3.3-70b-versatile** | Expert response generation (high quality) |
| **httpx** | HTTP client for API calls |
| **python-dotenv** | Environment variable management |
| **Docker** | Containerisation |
| **JSON Lines** | Append-only request logging |

---

## ✅ Prerequisites

- **Python 3.10 or higher** — check with `python --version`
- **pip** — check with `pip --version`
- **Docker Desktop** *(only if using Docker method)* — download from [docker.com](https://www.docker.com/products/docker-desktop)
- A **free Groq account** — sign up at [console.groq.com](https://console.groq.com)

---

## 🔑 Getting Your Free Groq API Key

1. Go to 👉 **https://console.groq.com**
2. Click **Sign Up** — it's completely free, no credit card required
3. Verify your email and log in
4. In the left sidebar click **API Keys**
5. Click **Create API Key**
6. Give it a name like `prompt-router`
7. Copy the key — it starts with `gsk_...`
8. Save it somewhere safe — you won't be able to see it again

> 💡 Groq's free tier gives you **14,400 requests/day** on llama-3.1-8b-instant — more than enough for development and testing.

---

## 💾 Installation & Setup

### Step 1 — Clone or Download the Project

```bash
# If using git
git clone https://github.com/yourusername/prompt-router.git
cd prompt-router

# If using the zip file
unzip prompt_router.zip
cd prompt_router
```

### Step 2 — Create Your `.env` File

```bash
cp .env.example .env
```

Now open `.env` in any text editor and fill in your Groq key:

```env
OPENAI_API_KEY=gsk_your_actual_groq_key_here
OPENAI_BASE_URL=https://api.groq.com/openai/v1
CLASSIFIER_MODEL=llama-3.1-8b-instant
GENERATION_MODEL=llama-3.3-70b-versatile
CONFIDENCE_THRESHOLD=0.7
LOG_FILE=route_log.jsonl
```

> ⚠️ **Never commit `.env` to GitHub.** It's already listed in `.gitignore` to protect you.

---

## 🐍 Running Without Docker

### Step 1 — Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2 — Run

```bash
# Interactive chat mode
python main.py

# Route a single message and exit
python main.py --message "how do I sort a list in Python?"

# Run all 15 built-in test messages
python main.py --test
```

---

## 🐳 Running With Docker

### Step 1 — Update `docker-compose.yml` for Groq

Replace the contents of `docker-compose.yml` with this (removes the Ollama service, only keeps the router):

```yaml
version: "3.9"

services:
  router:
    build:
      context: .
      dockerfile: Dockerfile
    image: prompt-router:latest
    container_name: prompt_router
    env_file:
      - .env
    volumes:
      - router_logs:/app/logs
    stdin_open: true
    tty: true
    restart: "no"

volumes:
  router_logs:
```

### Step 2 — Update `Dockerfile` ENV block for Groq

In `Dockerfile`, replace the `ENV` section with:

```dockerfile
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LOG_FILE=/app/logs/route_log.jsonl
```

### Step 3 — Build the Image

```bash
docker compose build
```

You'll see:
```
[+] Building 12.3s
 => [builder] pip install requirements    4.2s
 => [runtime] COPY app files              0.1s
 => Successfully built prompt-router
```

### Step 4 — Run

```bash
# Interactive chat
docker compose run --rm router

# Single message
docker compose run --rm router python main.py --message "explain a pivot table"

# Full test suite
docker compose run --rm router python main.py --test
```

### Step 5 — Stop

```bash
docker compose down
```

---

## 💬 How to Use the Router

### Interactive Mode

Start the app and just type your messages:

```
🤖  LLM Prompt Router
Supported intents: code · data · writing · career
Tip: prefix with @intent to override
Type 'quit' or Ctrl-C to exit.

You: how do I reverse a string in Python?

────────────────────────────────────────────────────────────
▶ how do I reverse a string in Python?
[CODE] confidence 97% ██████████

  The idiomatic Python way to reverse a string is using slice notation:

  s = "hello"
  reversed_s = s[::-1]
  print(reversed_s)  # "olleh"

  This works because s[start:stop:step] with step=-1 reads
  the string backwards from end to start.
────────────────────────────────────────────────────────────

You:
```

### Manual Override with `@intent`

Skip the classifier and force a specific persona:

```bash
You: @code fix this bug: for i in range(10) print(i)
You: @writing is this email too formal?
You: @data what is the average of 5, 10, 15, 20?
You: @career how do I negotiate a salary raise?
```

### Single Message Mode

```bash
python main.py --message "I have a job interview tomorrow"
```

### Test Mode

Runs all 15 pre-built test messages automatically:

```bash
python main.py --test
```

---

## 🎭 Expert Personas

### 💻 `code` — Software Engineer
Triggered by: coding questions, debugging, script writing, syntax help

> Delivers production-quality code with robust error handling, idiomatic style, and inline comments. States assumptions clearly. Never writes pseudocode when real code is possible.

**Example triggers:**
- `how do I sort a list of objects in Python?`
- `fix this bug: for i in range(10) print(i)`
- `explain this SQL query`
- `write a function that reverses a linked list`

---

### 📊 `data` — Data Analyst
Triggered by: statistics, datasets, SQL, spreadsheets, numbers

> Frames answers in statistical concepts — distributions, correlations, outliers. Always suggests appropriate visualisations. Computes descriptive statistics before drawing conclusions.

**Example triggers:**
- `what's the average of 12, 45, 23, 67, 34`
- `what is a pivot table`
- `explain this SQL GROUP BY query`
- `my dataset has outliers, what should I do?`

---

### ✍️ `writing` — Writing Coach
Triggered by: requests to improve text, emails, essays, documents

> Diagnoses specific weaknesses — passive voice, filler words, nominalizations, unclear antecedents. Quotes the problematic phrase and gives actionable notes. **Never rewrites your text for you.**

**Example triggers:**
- `this paragraph sounds awkward, can you help?`
- `my boss says my writing is too verbose`
- `is this email too formal?`
- `rewrite this sentence to be more professional`

---

### 💼 `career` — Career Advisor
Triggered by: job search, interviews, resumes, career decisions

> Gives concrete, actionable advice. Asks one clarifying question when context is missing. Names specific steps, tools, frameworks — no generic platitudes.

**Example triggers:**
- `I'm preparing for a job interview, any tips?`
- `how do I structure a cover letter?`
- `I'm not sure what to do with my career`
- `how do I negotiate a salary raise?`

---

### ❓ `unclear` — Clarification Handler
Triggered by: ambiguous, off-topic, or multi-intent messages

> Asks one friendly question to understand what you need. Does not attempt to answer the original message. Always offers the four supported options explicitly.

**Example triggers:**
- `hey`
- `help me make this better` *(too vague)*
- `can you write me a poem?` *(not a supported intent)*
- `I need a function AND help with my resume` *(multiple intents)*

---

## 🔧 Environment Variables

All configuration lives in your `.env` file:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | ✅ Yes | — | Your Groq API key (`gsk_...`) |
| `OPENAI_BASE_URL` | ✅ Yes | — | `https://api.groq.com/openai/v1` |
| `CLASSIFIER_MODEL` | No | `llama3.2` | Model for intent classification |
| `GENERATION_MODEL` | No | `llama3.2` | Model for expert response |
| `CONFIDENCE_THRESHOLD` | No | `0.7` | Min confidence before treating as unclear |
| `LOG_FILE` | No | `route_log.jsonl` | Path to the log file |

### Recommended values for Groq:

```env
OPENAI_API_KEY=gsk_your_key_here
OPENAI_BASE_URL=https://api.groq.com/openai/v1
CLASSIFIER_MODEL=llama-3.1-8b-instant
GENERATION_MODEL=llama-3.3-70b-versatile
CONFIDENCE_THRESHOLD=0.7
LOG_FILE=route_log.jsonl
```

---

## 📄 Project Files Explained

### `prompts.py`
The **single source of truth** for all AI behaviour. Contains:
- `SYSTEM_PROMPTS` — a dictionary of 5 expert personas keyed by intent label
- `CLASSIFIER_PROMPT` — the prompt that instructs the LLM to return JSON intent classification

Edit this file to change how each persona behaves.

### `router.py`
The **core engine**. Contains three public functions:

```python
classify_intent(message: str) → {"intent": str, "confidence": float}
```
Makes a fast LLM call to detect intent. Handles malformed JSON, HTTP errors, low confidence, and `@intent` overrides gracefully — never crashes.

```python
route_and_respond(message: str, intent_result: dict) → str
```
Looks up the expert system prompt and makes a second LLM call to generate the final response.

```python
handle_message(message: str) → {"intent": str, "confidence": float, "response": str}
```
Full pipeline: classify → route → respond → log. This is the main function you'd call if integrating into another app.

### `main.py`
The **CLI interface**. Supports three modes:
- `python main.py` — interactive REPL with colour output
- `python main.py --message "..."` — single message, then exit
- `python main.py --test` — runs all 15 test messages

### `tests.py`
**26 unit tests** covering every requirement. All tests are fully mocked — they don't make any API calls and cost nothing. Safe to run offline.

---

## 📋 Log File Format

Every request is automatically appended to `route_log.jsonl`. Each line is a complete, self-contained JSON object:

```json
{
  "timestamp": "2026-03-08T11:45:00.123456+00:00",
  "intent": "code",
  "confidence": 0.97,
  "user_message": "how do I sort a list of objects in python?",
  "final_response": "To sort a list of objects by an attribute, use sorted() with a key argument..."
}
```

### View your logs

```bash
# Print all log entries
cat route_log.jsonl

# Pretty-print the most recent entry
tail -1 route_log.jsonl | python -m json.tool

# Count total requests
wc -l route_log.jsonl

# Filter only "code" intent entries
grep '"intent": "code"' route_log.jsonl

# Pretty-print all entries one by one
while IFS= read -r line; do echo "$line" | python -m json.tool; echo "---"; done < route_log.jsonl
```

---

## 🧪 Running Tests

```bash
# Using pytest (recommended)
pip install pytest
python -m pytest tests.py -v

# Using built-in unittest runner
python tests.py
```

### What is tested (26 tests total):

| Test Group | Count | What it checks |
|-----------|-------|---------------|
| `TestSystemPrompts` | 4 | ≥4 prompts exist, all labels present, prompts non-empty |
| `TestClassifyIntent` | 14 | All 5 intents, malformed JSON, HTTP errors, confidence threshold, `@override`, markdown-fenced JSON |
| `TestRouteAndRespond` | 4 | Correct routing, unclear handling, prefix stripping, HTTP error fallback |
| `TestLogging` | 3 | Log file created, valid JSON, multiple entries appended |
| `TestHandleMessage` | 1 | Full pipeline integration, two API calls made |

---

## 🐙 GitHub Setup

### Step 1 — Create `.gitignore`

```gitignore
# Secrets — NEVER commit
.env

# Python cache
__pycache__/
*.pyc
*.pyo

# Virtual environments
venv/
env/
.venv/

# OS files
.DS_Store
Thumbs.db

# IDE files
.vscode/
.idea/
```

### Step 2 — Initialize and Push

```bash
git init
git add .
git commit -m "Initial commit: LLM Prompt Router with Groq"

# Create a new repo on github.com, then:
git remote add origin https://github.com/yourusername/prompt-router.git
git branch -M main
git push -u origin main
```

### Step 3 — Add GitHub Actions (Auto-test on push)

Create `.github/workflows/test.yml`:

```yaml
name: Tests

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt
      - run: python tests.py
```

### Security checklist before pushing ✅

- [ ] `.env` is listed in `.gitignore`
- [ ] Only `.env.example` is committed (not `.env`)
- [ ] No API keys hardcoded in any `.py` file
- [ ] `__pycache__/` excluded
- [ ] `route_log.jsonl` contains no real sensitive user data

---

## 🔧 Troubleshooting

| Problem | Likely Cause | Fix |
|---------|-------------|-----|
| `401 Unauthorized` | Wrong or missing API key | Check `OPENAI_API_KEY` in `.env` |
| `404 Not Found` | Wrong `BASE_URL` | Set to `https://api.groq.com/openai/v1` |
| `model not found` | Wrong model name | Use exact names from table below |
| `Connection refused` | No internet / firewall | Check your network connection |
| `rate_limit_exceeded` | Too many requests | Wait 60 seconds and retry |
| Response is very slow | Network latency | Groq is normally <1s — check your connection |
| JSON parse error in logs | LLM gave bad output | Safe — falls back to `unclear` automatically |
| `ModuleNotFoundError: httpx` | Dependencies not installed | Run `pip install -r requirements.txt` |
| `docker: command not found` | Docker not installed | Download from docker.com |
| `.env not found` | Forgot to create it | Run `cp .env.example .env` |

---

## 🚀 Free Model Options on Groq

All of these are free on Groq's free tier. Update `CLASSIFIER_MODEL` and `GENERATION_MODEL` in `.env`:

| Model | Speed | Quality | Best for |
|-------|-------|---------|----------|
| `llama-3.1-8b-instant` | ⚡⚡⚡ Fastest | ⭐⭐⭐ | Classifier (recommended) |
| `llama-3.3-70b-versatile` | ⚡⚡ Fast | ⭐⭐⭐⭐⭐ | Generator (recommended) |
| `llama-3.1-70b-versatile` | ⚡⚡ Fast | ⭐⭐⭐⭐⭐ | Generator (alternative) |
| `gemma2-9b-it` | ⚡⚡ Fast | ⭐⭐⭐⭐ | Good all-rounder |
| `mixtral-8x7b-32768` | ⚡ Medium | ⭐⭐⭐⭐ | Long context tasks |

### Recommended `.env` for best results:

```env
CLASSIFIER_MODEL=llama-3.1-8b-instant      # small + fast for classification
GENERATION_MODEL=llama-3.3-70b-versatile   # large + smart for responses
```

---

## 📜 License

MIT License — free to use, modify, and distribute.

---

## 🙋 Author

Built as a demonstration of the **intent-based prompt routing** pattern in production AI systems.

---

*Made with 🐍 Python + ⚡ Groq*
