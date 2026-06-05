from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd


def empty_figure(message: str) -> go.Figure:
    figure = go.Figure()
    figure.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False)
    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=20, b=20),
        height=280,
    )
    return figure


def build_latency_figure(dataframe: pd.DataFrame) -> go.Figure:
    if dataframe.empty or "latency_ms" not in dataframe.columns:
        return empty_figure("No latency data yet.")
    return px.line(dataframe, x="timestamp", y="latency_ms", color="mode", markers=True, title="Latency")


def build_mode_figure(dataframe: pd.DataFrame) -> go.Figure:
    if dataframe.empty or "mode" not in dataframe.columns:
        return empty_figure("No mode data yet.")
    counts = dataframe["mode"].value_counts().reset_index()
    counts.columns = ["mode", "count"]
    return px.bar(counts, x="mode", y="count", title="Mode frequency")

