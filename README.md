# Krishi Bondhu (কৃষি বন্ধু)

**AI-powered farm advisory for Bangladesh — built with Google ADK, MCP, and Antigravity.**

Krishi Bondhu ("farmer's friend") is a multi-agent AI system that helps smallholder farmers in Bangladesh diagnose crop problems and decide what to do next — in plain Bangla and English. A farmer describes a symptom, and the system returns a likely diagnosis, current weather, indicative market prices, and a short, practical action plan, while refusing to recommend any pesticide banned or restricted in Bangladesh.

Built for the **Google "AI Agents: Intensive" Vibe Coding Capstone** hackathon, Agents for Good track (agriculture).

---

## Why this exists

Smallholder farmers often make time-sensitive decisions — when to spray, when to sell, what's safe to use — without easy access to an agricultural extension officer. Krishi Bondhu doesn't replace that expert. It gives a fast, honest first opinion, and explicitly defers to a human expert whenever its confidence is low.

---

## Demo

- **Live app:** `<add your deployed Cloud Run / hosted URL here>`
- **Video walkthrough:** `<add your video link here>`

---

## Architecture

```
                    ┌─────────────────────┐
   Farmer query ──▶ │  Orchestrator Agent  │  (ADK root agent)
                    └──────────┬───────────┘
                               │ routes to
              ┌────────────────┴────────────────┐
              ▼                                  ▼
   ┌─────────────────────┐          ┌─────────────────────┐
   │  Diagnosis Agent     │ ──────▶ │  Advisory Agent       │
   │  (ADK sub-agent)      │ result  │  (ADK sub-agent)      │
   └─────────────────────┘          └──────────┬───────────┘
                                                │ calls tools via
                                                ▼
                                   ┌─────────────────────────┐
                                   │   MCP Server (FastMCP)    │
                                   │  • get_weather             │
                                   │  • get_market_price        │
                                   │  • check_pesticide_safety  │
                                   └─────────────────────────┘
```

1. **Orchestrator agent** reads the farmer's query and routes it to the right sub-agent(s).
2. **Diagnosis agent** identifies the likely pest/disease from a symptom description, with an explicit confidence level. Low confidence → it says so and recommends consulting a local extension officer, rather than guessing.
3. **Advisory agent** combines the diagnosis with live tool calls to produce one short, practical action plan in Bangla/English.
4. **MCP server** exposes three tools as a standardized, reusable interface: weather (via Open-Meteo), indicative crop market prices (curated dataset), and pesticide-safety verification against Bangladesh's restricted/banned list.

---

## Where each hackathon concept is demonstrated

| Concept | Where to find it |
|---|---|
| **Agent / Multi-agent system (ADK)** | `agents/orchestrator_agent.py`, `agents/diagnosis_agent.py`, `agents/advisory_agent.py` |
| **MCP Server** | `mcp_server/advisory_mcp_server.py` — built with FastMCP, exposes `get_weather`, `get_market_price`, `check_pesticide_safety` |
| **Security features** | Hard-coded pesticide-ban filter in `agents/advisory_agent.py` (post-processing check, not just a prompt instruction) + `evals/security_evals.py` for adversarial/edge-case test results |
| **Antigravity** | See demo video, 3:15–4:00 — built using Antigravity's agent-first workflow with reviewed implementation plans |
| **Deployability** | Deployed via `<Cloud Run / Vertex AI Agent Engine — fill in>`; see live link above |
| **Agent skills** | `<fill in if implemented — e.g. a packaged diagnose_crop skill usable via Agents CLI>` |

---

## Project structure

```
krishi-bondhu/
├── README.md
├── LICENSE
├── requirements.txt
├── .env.example
├── app.py                          # Streamlit front end
├── agents/
│   ├── orchestrator_agent.py
│   ├── diagnosis_agent.py
│   └── advisory_agent.py
├── mcp_server/
│   └── advisory_mcp_server.py
├── data/
│   ├── bd_districts.json           # lat/lon for ~20 Bangladeshi districts
│   ├── market_prices.json          # indicative crop prices (sample data)
│   └── banned_pesticides_bd.json   # curated banned/restricted pesticide list
└── evals/
    └── security_evals.py           # guardrail test cases + pass/fail results
```

---

## Running locally

### 1. Clone and set up the environment

```bash
git clone https://github.com/AHAAkash/krishi-bondhu.git
cd krishi-bondhu
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

### 2. Get a free Gemini API key

No credit card required. Go to [Google AI Studio](https://aistudio.google.com), sign in, and create an API key.

### 3. Configure environment variables

```bash
cp .env.example .env
# then edit .env and paste your real key:
# GOOGLE_API_KEY=your_actual_key_here
```

### 4. Run the MCP server (separate terminal)

```bash
python mcp_server/advisory_mcp_server.py
```

### 5. Run the app

```bash
streamlit run app.py
```

Open the printed local URL (typically `http://localhost:8501`) in your browser.

> **Note:** All agents use free-tier Gemini Flash models (e.g. `gemini-2.5-flash`). No billing setup is required for development or demo use.

---

## Data sources & limitations

- **Weather:** live data via [Open-Meteo](https://open-meteo.com) (free, no API key required).
- **Market prices:** sample/indicative data for ~15 common crops, not live-scraped. Labeled clearly in the data and in tool responses. Real deployment would integrate with Bangladesh's Department of Agricultural Marketing (DAM) data.
- **Banned pesticide list:** curated from public sources; should be independently verified before any real-world use.
- **Diagnosis:** currently text-based symptom description only; image-based diagnosis is a planned next step.

---

## What we'd build next

- Live (rather than curated) market price integration
- Photo-based disease diagnosis using image input
- Support for additional regional dialects
- Expanded pesticide/agro-chemical safety database with official source citations

---

## License

MIT — see [LICENSE](./LICENSE).

---

## Acknowledgments

Built using [Google's Agent Development Kit (ADK)](https://google.github.io/adk-docs/), [FastMCP](https://github.com/jlowin/fastmcp), and [Google Antigravity](https://antigravity.google), as part of the Kaggle "AI Agents: Intensive" 5-day course and capstone hackathon.
