"""MCP research tools backed by the notebook export."""

from pathlib import Path

from mcp.server.fastmcp import FastMCP
import pandas as pd

mcp = FastMCP("EV Intel Desk Lite")

SERVER_PATH = Path(__file__).resolve()
PROJECT_ROOT = SERVER_PATH.parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "ev_intel_topics.csv"


def load_data():
    return pd.read_csv(DATA_PATH)


@mcp.tool()
def get_sector_trends() -> str:
    """
    Return article counts and average priority score by sector.
    """
    df = load_data()

    summary = (
        df.groupby("sector")
        .agg(
            article_count=("title", "count"),
            avg_priority_score=("priority_score", "mean")
        )
        .reset_index()
        .sort_values("article_count", ascending=False)
    )

    return summary.to_string(index=False)


@mcp.tool()
def get_location_trends() -> str:
    """
    Return article counts by source country.
    """
    df = load_data()

    summary = (
        df.groupby("sourcecountry")
        .agg(article_count=("title", "count"))
        .reset_index()
        .sort_values("article_count", ascending=False)
    )

    return summary.to_string(index=False)


@mcp.tool()
def get_high_priority_topics() -> str:
    """
    Return high-priority clean energy and mobility articles.
    """
    df = load_data()

    high_priority = df.loc[df["is_high_priority"]]

    if high_priority.empty:
        return "No high-priority articles found in this pull."

    cols = ["title", "sector", "vc_signal", "priority_score", "url"]
    cols = [col for col in cols if col in high_priority.columns]

    return high_priority[cols].to_string(index=False)


@mcp.tool()
def get_articles_by_sector(sector: str) -> str:
    """
    Return articles for a specific sector, such as Battery, Hydrogen, or Charging Infrastructure.
    """
    df = load_data()

    filtered = df[df["sector"].str.lower() == sector.lower()]

    if filtered.empty:
        return f"No articles found for sector: {sector}"

    cols = ["title", "sector", "vc_signal", "sourcecountry", "url"]
    cols = [col for col in cols if col in filtered.columns]

    return filtered[cols].to_string(index=False)


if __name__ == "__main__":
    mcp.run()
