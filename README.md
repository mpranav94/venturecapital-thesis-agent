# Venture Capital Thesis Agent

**[View Sample Output](examples/sample-investment-memo.md)**

## Overview

Which clean energy and mobility stories warrant a closer look? For a venture capital team, answering that question means sorting through overlapping headlines, distinguishing commercial activity from general coverage, and deciding what to investigate next.

This [Jupyter notebook](venturecapital-thesis-agent.ipynb) automates the first pass. It gathers recent news, ranks headlines using explicit rules, and summarizes activity across eight sectors. Investors can inspect the evidence directly or use Claude to draft a research memo with investment hypotheses and diligence questions.

## Key Features

- **Market intelligence** — Collect headlines, publishers, dates, and links from Google News RSS. Check vehicle recalls separately through the US National Highway Traffic Safety Administration (NHTSA).
- **Signal classification** — Tag funding, partnerships, expansion, infrastructure, policy, adoption, and risk signals. Keep overlapping topics separate from the primary sector.
- **Sector analysis** — Compare article counts in a chart and inspect the highest-scoring headlines alongside their signal labels.
- **Model Context Protocol (MCP)** — Give Claude four local tools to query the exported news dataset.
- **Memo generation** — Ask Claude for a structured brief covering sector activity, investment themes, risks, and what to track next.

## System Architecture

```mermaid
flowchart TD
    news["Google News RSS"] --> analysis["Python notebook · deduplicate, classify and score"]
    analysis --> chart["Sector chart and ranked headlines"]
    analysis --> csv["data/ev_intel_topics.csv"]
    csv --> server["Local MCP server · four research tools"]
    recalls["NHTSA Recall API"] --> risk["Python notebook · vehicle recall summary"]
    risk --> prompt["Memo prompt and recall context"]
    prompt --> client["Python MCP client"]
    client -->|Tool calls over stdio| server
    server -->|Tool definitions and results| client
    client -->|Prompt, tools and results| claude["Anthropic Claude API"]
    claude -->|Tool requests and draft text| client
    client --> memo["Research memo in Jupyter"]
```

The client starts the MCP server as a local subprocess. Claude requests tools through the client, which executes them locally and sends results back to Anthropic. The recall summary goes directly into the prompt, separate from the news CSV.

## Technology Stack

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![Anthropic Claude](https://img.shields.io/badge/Anthropic-Claude-D97757)
![MCP with FastMCP](https://img.shields.io/badge/MCP-FastMCP-323232)
![Jupyter Notebook](https://img.shields.io/badge/Jupyter-Notebook-F37626)
![pandas 2.3.3](https://img.shields.io/badge/pandas-2.3.3-150458)

Python and Jupyter run the workflow. Requests retrieves RSS and JSON, pandas processes the records, and Matplotlib plots sector counts. FastMCP exposes the research tools, and the asynchronous Anthropic SDK handles the Claude conversation.

## How It Works

1. **Collect the sample.** Search the US English news feed over 21 days, taking up to 15 items per query. Deduplicate by URL and keep the latest 80 articles. The notebook stops if fewer than 50 remain.
2. **Classify and prioritize.** The first matching query determines the primary sector. Each article starts at one point. Funding adds three points, so a funding headline reaches the high-priority threshold of four unless a risk deduction lowers its score. Other signals can also contribute.
3. **Check recall history.** Query NHTSA for a 2023 Tesla Model 3 and summarize recall frequency as an example of vehicle-specific diligence.
4. **Review and export.** Inspect sector counts and ranked headlines. Each run replaces `data/ev_intel_topics.csv`.
5. **Draft the memo.** With an API key configured, the client offers Claude the tools below and prints the resulting memo in the notebook.

| MCP tool | What it returns |
| --- | --- |
| `get_sector_trends` | Article counts and mean priority scores by sector |
| `get_location_trends` | Counts by the feed's configured source country |
| `get_high_priority_topics` | Articles scoring at least four, with signals and links |
| `get_articles_by_sector` | Headlines, scores, signals, country labels, and links for one sector |

## Getting Started

Use Git, Python 3.11 or newer, and an internet connection for Google News and NHTSA. Run the commands from a terminal. The examples use `python` for your Python 3.11+ interpreter.

### 1. Clone the repository

```bash
git clone https://github.com/mpranav94/venturecapital-thesis-agent.git
cd venturecapital-thesis-agent
```

### 2. Create and activate a virtual environment

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure Claude (optional)

Skip this step to run the analysis without generating a memo. If `ANTHROPIC_API_KEY` is already set in your environment, the notebook uses it in preference to the local file.

To configure a key locally, copy [.env.example](.env.example) to `.env` in the repository root.

```bash
# macOS or Linux
cp .env.example .env
```

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

Open `.env` and enter your key after `ANTHROPIC_API_KEY=`. Keep this file private. Git ignores it.

**Cost and data sharing.** When a key is present, running the final cell sends the prompt, recall summary, and requested tool results to Anthropic. The conversation can make multiple billable requests and requires access to `claude-sonnet-4-5`.

### 5. Run the notebook

```bash
python -m notebook
```

Open `venturecapital-thesis-agent.ipynb`, select the virtual environment's Python kernel, and run the cells in order. No separate server command is needed. Without a key, the final cell prints a skip message and the charts and CSV remain available.

## Repository Structure

```text
venturecapital-thesis-agent/
├── venturecapital-thesis-agent.ipynb  # End-to-end workflow
├── src/
│   ├── ev_intel_server.py            # CSV-backed MCP tools
│   └── ev_mcp_client.py              # Claude conversation and tool calls
├── data/
│   └── .gitkeep                      # Keeps the export directory in Git
├── examples/
│   ├── sample-investment-memo.md     # Prior Claude memo and source review
│   └── sector_summary.csv            # Sector counts from a prior run
├── .env.example                      # API key template
├── .gitignore                        # Local credentials and generated files
├── requirements.txt                  # Pinned direct dependencies
├── LICENSE                           # MIT license
└── README.md
```

## Sample Output

[Read the full Claude-generated memo](examples/sample-investment-memo.md) from a previous execution. The source review flags claims that the saved evidence cannot verify, including the memo’s attribution of battery examples to NHTSA.

The [sample sector summary](examples/sector_summary.csv) contains 80 articles across eight sectors. It records counts from a later notebook execution.

## Current Limitations

- Query caps and overlapping search terms affect sector counts. A single snapshot cannot establish growth over time. The country field reflects the US feed setting, so it cannot establish publisher geography.
- Keyword rules score headlines without reading full articles. They can miss context or misread a negative announcement. Scores prioritize reading and have no validated relationship to investment returns.
- The recall example covers one vehicle and uses counts alone. It does not measure severity or exposure across a fleet.
- Live feeds can change or fail. The optional memo has a 90-second overall timeout, and Claude's claims require review against the original sources.

## Future Development

- Retain dated snapshots to compare sector activity across consistent time windows.
- Evaluate classification errors against analyst-labeled headlines and adjust scoring rules.
- Tie each memo claim to specific source links so reviewers can check the evidence.

## Author

[Pranav Mohindroo](https://github.com/mpranav94)
