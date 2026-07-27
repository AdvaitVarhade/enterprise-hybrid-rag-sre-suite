"""
dashboard/app.py — Agency Agents SRE Monitoring Dashboard
==========================================================
Run:  streamlit run dashboard/app.py

Reads traces/traces.jsonl written by src/trace_logger.py.
Falls back to synthetic demo data when no real traces exist yet.
"""

import json
import math
import os
import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

# ── Config ────────────────────────────────────────────────────────────────────
TRACE_FILE = Path(__file__).parent.parent / "traces" / "traces.jsonl"
RAGAS_FILE = Path(__file__).parent.parent / "reports" / "evaluation_results.json"

st.set_page_config(
    page_title="Agency Agents · SRE Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Palette ───────────────────────────────────────────────────────────────────
COLORS = {
    "retrieval":  "#6366f1",
    "rerank":     "#f59e0b",
    "llm":        "#38bdf8",
    "error":      "#ef4444",
    "success":    "#22c55e",
    "refusal":    "#f97316",
    "faithful":   "#a78bfa",
    "relevance":  "#34d399",
    "precision":  "#fb923c",
}

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font_color="#e5e7eb",
    font_family="Inter, sans-serif",
    margin=dict(l=8, r=8, t=32, b=8),
    legend=dict(bgcolor="rgba(0,0,0,0)", font_size=11),
    xaxis=dict(gridcolor="rgba(255,255,255,0.06)", showgrid=True),
    yaxis=dict(gridcolor="rgba(255,255,255,0.06)", showgrid=True),
)

# ── Inline CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: #09090b; color: #e5e7eb; }
header[data-testid="stHeader"] { background: transparent; }
section[data-testid="stSidebar"] { background: #111113; }

/* Metric cards */
div[data-testid="metric-container"] {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 14px;
    padding: 14px 18px !important;
}
div[data-testid="metric-container"] label { color: #9ca3af !important; font-size: 12px !important; }
div[data-testid="metric-container"] [data-testid="stMetricValue"] { font-size: 28px !important; font-weight: 700; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 8px; background: transparent; }
.stTabs [data-baseweb="tab"] {
    background: rgba(255,255,255,0.04); border-radius: 8px;
    border: 1px solid rgba(255,255,255,0.08); color: #9ca3af; padding: 6px 16px;
}
.stTabs [aria-selected="true"] {
    background: rgba(99,102,241,0.2) !important;
    border-color: rgba(99,102,241,0.5) !important;
    color: white !important;
}
div[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
.block-container { padding-top: 1.5rem; padding-bottom: 1rem; }
</style>
""", unsafe_allow_html=True)


# ── Data loading ──────────────────────────────────────────────────────────────

def _synthetic_traces(n: int = 120) -> list[dict]:
    """Generate realistic synthetic traces for demo mode."""
    rng = random.Random(42)
    base = datetime.now(timezone.utc) - timedelta(hours=24)
    traces = []
    queries = [
        "What is the P99 latency SLO for tier-1 services?",
        "How should on-call engineers respond to SEV-1?",
        "What are the retry policies for internal APIs?",
        "Describe the circuit breaker pattern used in the gateway.",
        "What is the expected availability for the payment service?",
        "How are deployment canaries validated?",
        "Who owns the incident management runbook?",
        "What triggers an automatic rollback in CI/CD?",
    ]
    for i in range(n):
        ts = base + timedelta(seconds=i * 720 + rng.randint(0, 600))
        is_error = rng.random() < 0.06
        is_refusal = rng.random() < 0.08
        total = rng.gauss(2200, 600) if not is_error else rng.gauss(4500, 800)
        total = max(300, total)
        retrieval_ms = total * rng.uniform(0.35, 0.45)
        rerank_ms    = total * rng.uniform(0.08, 0.14)
        llm_ms       = total - retrieval_ms - rerank_ms
        inp = rng.randint(180, 900)
        out = rng.randint(40, 250) if not is_error else 0
        traces.append({
            "trace_id": str(uuid.uuid4()),
            "timestamp": ts.isoformat(),
            "query": rng.choice(queries),
            "answer": "This is a sample answer." if not is_error else "",
            "context_chunks": [{"content": f"chunk_{j}"} for j in range(rng.randint(2, 5))],
            "timings": {
                "retrieval_ms": round(retrieval_ms, 2),
                "rerank_ms":    round(rerank_ms, 2),
                "llm_ms":       round(llm_ms, 2),
                "total_ms":     round(total, 2),
            },
            "tokens": {"input": inp, "output": out, "total": inp + out},
            "cost_usd": round((inp * 0.05 + out * 0.08) / 1_000_000, 8),
            "model": "llama3-8b-8192",
            "quality": {
                "citation_covered": rng.random() > 0.25,
                "is_refusal": is_refusal,
            },
            "ragas": {
                "faithfulness":      round(rng.uniform(0.72, 1.0), 3),
                "answer_relevancy":  round(rng.uniform(0.68, 1.0), 3),
                "context_precision": round(rng.uniform(0.70, 1.0), 3),
            } if not is_error else {},
            "error": "Timeout" if is_error else None,
        })
    return traces


@st.cache_data(ttl=10)
def load_traces() -> tuple[pd.DataFrame, bool]:
    rows = []
    demo_mode = False
    if TRACE_FILE.exists():
        with open(TRACE_FILE, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass

    if len(rows) < 1:
        demo_mode = True
        rows = _synthetic_traces(120)

    df = pd.json_normalize(rows)

    # Flatten nested dicts
    for col in ["timings.total_ms","timings.retrieval_ms","timings.rerank_ms","timings.llm_ms"]:
        if col not in df.columns:
            df[col] = 0.0
    for col in ["tokens.input","tokens.output","tokens.total","cost_usd"]:
        if col not in df.columns:
            df[col] = 0.0
    for col in ["quality.citation_covered","quality.is_refusal"]:
        if col not in df.columns:
            df[col] = False
    for col in ["ragas.faithfulness","ragas.answer_relevancy","ragas.context_precision"]:
        if col not in df.columns:
            df[col] = None

    df["ts"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
    df["hour_bucket"] = df["ts"].dt.floor("h")
    df["is_error"] = df["error"].notna() & (df["error"] != "")
    return df.sort_values("ts").reset_index(drop=True), demo_mode


@st.cache_data(ttl=30)
def load_ragas() -> tuple[dict, pd.DataFrame]:
    snapshot = {}
    history_df = pd.DataFrame()
    
    # Load snapshot
    if RAGAS_FILE.exists():
        try:
            content = RAGAS_FILE.read_text(encoding="utf-8").strip()
            if content:
                snapshot = json.loads(content)
        except (json.JSONDecodeError, OSError):
            pass
            
    # Load history for trend chart
    HISTORY_FILE = Path(__file__).parent.parent / "reports" / "evaluation_history.jsonl"
    if HISTORY_FILE.exists():
        rows = []
        try:
            with open(HISTORY_FILE, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        rows.append(json.loads(line.strip()))
            if rows:
                history_df = pd.DataFrame(rows)
                history_df["timestamp"] = pd.to_datetime(history_df["timestamp"], utc=True)
        except Exception:
            pass
            
    return snapshot, history_df


# ── Helper widgets ─────────────────────────────────────────────────────────────

def stat_card(label: str, value: str, delta: str = "", delta_color: str = "normal"):
    st.metric(label=label, value=value, delta=delta if delta else None, delta_color=delta_color)


def percentile(series: pd.Series, p: float) -> float:
    return float(np.percentile(series.dropna(), p)) if len(series.dropna()) else 0.0


# ── Main ───────────────────────────────────────────────────────────────────────

df, _demo_mode = load_traces()
if _demo_mode:
    st.toast("📊 Demo mode — showing synthetic traces (run some queries to populate real data)", icon="ℹ️")
ragas_snapshot, ragas_history = load_ragas()

# ── Header ────────────────────────────────────────────────────────────────────
col_logo, col_title, col_refresh = st.columns([0.07, 0.8, 0.13])
with col_logo:
    st.markdown("<div style='font-size:42px;line-height:1'>🛡️</div>", unsafe_allow_html=True)
with col_title:
    st.markdown("""
    <h1 style='margin:0;font-size:24px;font-weight:700;
               background:linear-gradient(90deg,#fff,#38bdf8);
               -webkit-background-clip:text;-webkit-text-fill-color:transparent'>
      Agency Agents — SRE Monitoring Dashboard
    </h1>
    <p style='margin:0;font-size:13px;color:#6b7280'>
      Production observability · Last updated: {}
    </p>""".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")), unsafe_allow_html=True)
with col_refresh:
    if st.button("⟳  Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

st.markdown("<hr style='border-color:rgba(255,255,255,0.07);margin:12px 0'>", unsafe_allow_html=True)

# ── KPI Row ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5, k6, k7 = st.columns(7)
total = len(df)
errors = df["is_error"].sum()
p50 = percentile(df["timings.total_ms"], 50)
p95 = percentile(df["timings.total_ms"], 95)
citation_pct = df["quality.citation_covered"].mean() * 100 if total else 0
refusal_pct  = df["quality.is_refusal"].mean() * 100 if total else 0
error_pct    = errors / total * 100 if total else 0
total_cost   = df["cost_usd"].sum()

with k1: stat_card("Total Requests", str(total))
with k2: stat_card("P50 Latency", f"{p50/1000:.2f}s")
with k3: stat_card("P95 Latency", f"{p95/1000:.2f}s")
with k4: stat_card("Error Rate", f"{error_pct:.1f}%", delta_color="inverse")
with k5: stat_card("Citation Coverage", f"{citation_pct:.1f}%")
with k6: stat_card("Refusal Rate", f"{refusal_pct:.1f}%")
with k7: stat_card("Total Cost", f"${total_cost:.4f}")

st.markdown("<br>", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
t_perf, t_cost, t_quality, t_reliability, t_inspector = st.tabs([
    "⚡ Performance",
    "💰 Cost & Tokens",
    "🎯 Quality",
    "🔥 Reliability",
    "🔍 Trace Inspector",
])


# ════════════════════════════════════════════════════════════════════════════
# TAB 1 — PERFORMANCE
# ════════════════════════════════════════════════════════════════════════════
with t_perf:
    c1, c2 = st.columns(2)

    # P50 / P95 Trend
    with c1:
        st.markdown("### P50 & P95 Latency Trend")
        bucket = df.groupby("hour_bucket")["timings.total_ms"].agg(
            p50=lambda x: np.percentile(x, 50),
            p95=lambda x: np.percentile(x, 95),
        ).reset_index()

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=bucket["hour_bucket"], y=bucket["p50"] / 1000,
            name="P50", mode="lines+markers",
            line=dict(color=COLORS["success"], width=2),
            marker=dict(size=5),
        ))
        fig.add_trace(go.Scatter(
            x=bucket["hour_bucket"], y=bucket["p95"] / 1000,
            name="P95", mode="lines+markers",
            line=dict(color=COLORS["error"], width=2, dash="dot"),
            marker=dict(size=5),
        ))
        fig.update_layout(**PLOTLY_LAYOUT, yaxis_title="Latency (s)", height=300)
        st.plotly_chart(fig, use_container_width=True)

    # Component Latency Breakdown (stacked bar)
    with c2:
        st.markdown("### Component Latency Breakdown")
        comp = df[~df["is_error"]].groupby("hour_bucket").agg(
            retrieval=("timings.retrieval_ms", "median"),
            rerank=("timings.rerank_ms", "median"),
            llm=("timings.llm_ms", "median"),
        ).reset_index()

        fig2 = go.Figure()
        for field, label, color in [
            ("retrieval", "Dense+Sparse Retrieval", COLORS["retrieval"]),
            ("rerank",    "Cross-Encoder Rerank",   COLORS["rerank"]),
            ("llm",       "LLM Generation",         COLORS["llm"]),
        ]:
            fig2.add_trace(go.Bar(
                x=comp["hour_bucket"], y=comp[field] / 1000,
                name=label, marker_color=color,
            ))
        fig2.update_layout(**PLOTLY_LAYOUT, barmode="stack", yaxis_title="Median Latency (s)", height=300)
        st.plotly_chart(fig2, use_container_width=True)

    # Latency Histogram
    st.markdown("### Latency Distribution Histogram")
    ok = df[~df["is_error"]]["timings.total_ms"] / 1000
    fig3 = px.histogram(
        ok, nbins=40, color_discrete_sequence=[COLORS["llm"]],
        labels={"value": "Latency (s)", "count": "Requests"},
    )
    fig3.add_vline(x=p50/1000, line_color=COLORS["success"], line_dash="dash",
                   annotation_text=f"P50 {p50/1000:.2f}s", annotation_font_color=COLORS["success"])
    fig3.add_vline(x=p95/1000, line_color=COLORS["error"], line_dash="dot",
                   annotation_text=f"P95 {p95/1000:.2f}s", annotation_font_color=COLORS["error"])
    fig3.update_layout(**PLOTLY_LAYOUT, height=260)
    st.plotly_chart(fig3, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 2 — COST & TOKENS
# ════════════════════════════════════════════════════════════════════════════
with t_cost:
    c1, c2 = st.columns(2)

    # Hourly cost spend
    with c1:
        st.markdown("### Hourly Spend")
        spend = df.groupby("hour_bucket")["cost_usd"].sum().reset_index()
        fig = px.bar(spend, x="hour_bucket", y="cost_usd",
                     color_discrete_sequence=[COLORS["retrieval"]],
                     labels={"cost_usd": "Cost (USD)", "hour_bucket": "Hour"})
        fig.update_layout(**PLOTLY_LAYOUT, height=300)
        st.plotly_chart(fig, use_container_width=True)

    # Input vs Output tokens
    with c2:
        st.markdown("### Avg Input vs Output Tokens per Request")
        tok = df.groupby("hour_bucket").agg(
            inp=("tokens.input", "mean"),
            out=("tokens.output", "mean"),
        ).reset_index()
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(x=tok["hour_bucket"], y=tok["inp"], name="Input Tokens",  marker_color=COLORS["retrieval"]))
        fig2.add_trace(go.Bar(x=tok["hour_bucket"], y=tok["out"], name="Output Tokens", marker_color=COLORS["llm"]))
        fig2.update_layout(**PLOTLY_LAYOUT, barmode="group", height=300, yaxis_title="Avg Tokens")
        st.plotly_chart(fig2, use_container_width=True)

    # Cost per request scatter
    st.markdown("### Cost per Request Over Time")
    fig3 = px.scatter(df[~df["is_error"]], x="ts", y="cost_usd",
                      color="tokens.total", size="tokens.total",
                      color_continuous_scale="Plasma",
                      labels={"cost_usd": "Cost (USD)", "ts": "Time", "tokens.total": "Total Tokens"})
    fig3.update_layout(**PLOTLY_LAYOUT, height=280)
    st.plotly_chart(fig3, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 3 — QUALITY
# ════════════════════════════════════════════════════════════════════════════
with t_quality:
    c1, c2 = st.columns([1, 1])

    # Ragas scores over time
    with c1:
        st.markdown("### Ragas Scores Trend")
        if not ragas_history.empty:
            # ragas_history already has timestamps, we can just plot it
            fig = go.Figure()
            for field, label, color in [
                ("faithfulness",      "Faithfulness",       COLORS["faithful"]),
                ("answer_relevancy",  "Answer Relevancy",   COLORS["relevance"]),
                ("context_precision", "Context Precision",  COLORS["precision"]),
            ]:
                if field in ragas_history.columns:
                    fig.add_trace(go.Scatter(
                        x=ragas_history["timestamp"], y=ragas_history[field],
                        name=label, mode="lines+markers",
                        line=dict(color=color, width=2), marker=dict(size=5),
                    ))
            fig.add_hline(y=0.85, line_dash="dot", line_color="rgba(255,255,255,0.25)",
                          annotation_text="CI Gate (0.85)", annotation_font_size=10)
            ragas_layout = {**PLOTLY_LAYOUT, "yaxis": {"range": [0, 1.05], **PLOTLY_LAYOUT["yaxis"]}}
            fig.update_layout(**ragas_layout, height=310)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Run `python src/evaluate.py` to populate Ragas scores.")

    # Citation + Refusal gauges
    with c2:
        st.markdown("### Quality Guardrail Metrics")

        def gauge(value, title, color):
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=value,
                number={"suffix": "%", "font": {"size": 28, "color": "#e5e7eb"}},
                title={"text": title, "font": {"size": 13, "color": "#9ca3af"}},
                gauge={
                    "axis": {"range": [0, 100], "tickcolor": "#4b5563"},
                    "bar":  {"color": color, "thickness": 0.25},
                    "bgcolor": "rgba(255,255,255,0.04)",
                    "bordercolor": "rgba(255,255,255,0.1)",
                    "steps": [
                        {"range": [0, 50],  "color": "rgba(239,68,68,0.12)"},
                        {"range": [50, 80], "color": "rgba(245,158,11,0.12)"},
                        {"range": [80, 100],"color": "rgba(34,197,94,0.12)"},
                    ],
                },
            ))
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", height=200, margin=dict(l=20,r=20,t=40,b=10))
            return fig

        st.plotly_chart(gauge(citation_pct, "Citation Coverage", COLORS["success"]), use_container_width=True)
        st.plotly_chart(gauge(refusal_pct,  "Refusal / Guardrail Rate", COLORS["refusal"]), use_container_width=True)

    # Latest Ragas snapshot
    if ragas_snapshot:
        st.markdown("### Latest Offline Evaluation Snapshot")
        snap_cols = st.columns(len(ragas_snapshot))
        for col, (k, v) in zip(snap_cols, ragas_snapshot.items()):
            col.metric(k.replace("_", " ").title(), f"{v:.3f}" if isinstance(v, float) else str(v))


# ════════════════════════════════════════════════════════════════════════════
# TAB 4 — RELIABILITY
# ════════════════════════════════════════════════════════════════════════════
with t_reliability:
    c1, c2 = st.columns(2)

    # Error rate over time
    with c1:
        st.markdown("### Error Rate Over Time")
        reliability = df.groupby("hour_bucket").agg(
            total=("trace_id", "count"),
            errors=("is_error", "sum"),
        ).reset_index()
        reliability["error_pct"] = reliability["errors"] / reliability["total"] * 100

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=reliability["hour_bucket"], y=reliability["error_pct"],
            fill="tozeroy", mode="lines",
            line=dict(color=COLORS["error"], width=2),
            fillcolor="rgba(239,68,68,0.12)",
            name="Error %",
        ))
        fig.add_hline(y=5, line_dash="dot", line_color=COLORS["refusal"],
                      annotation_text="5% SLO threshold", annotation_font_size=10)
        fig.update_layout(**PLOTLY_LAYOUT, yaxis_title="Error %", height=300)
        st.plotly_chart(fig, use_container_width=True)

    # Request volume
    with c2:
        st.markdown("### Request Volume (Success vs Error)")
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(
            x=reliability["hour_bucket"],
            y=reliability["total"] - reliability["errors"],
            name="Success", marker_color=COLORS["success"],
        ))
        fig2.add_trace(go.Bar(
            x=reliability["hour_bucket"],
            y=reliability["errors"],
            name="Error", marker_color=COLORS["error"],
        ))
        fig2.update_layout(**PLOTLY_LAYOUT, barmode="stack", yaxis_title="Requests", height=300)
        st.plotly_chart(fig2, use_container_width=True)

    # Error breakdown
    if df["is_error"].any():
        st.markdown("### Error Breakdown")
        err_counts = df[df["is_error"]]["error"].fillna("Unknown").value_counts().reset_index()
        err_counts.columns = ["Error Type", "Count"]
        fig3 = px.bar(err_counts, x="Count", y="Error Type", orientation="h",
                      color_discrete_sequence=[COLORS["error"]])
        fig3.update_layout(**PLOTLY_LAYOUT, height=max(200, len(err_counts) * 40 + 60))
        st.plotly_chart(fig3, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 5 — TRACE INSPECTOR
# ════════════════════════════════════════════════════════════════════════════
with t_inspector:
    st.markdown("### 🔍 Trace Inspector — Root Cause Analysis")

    # Filters
    fc1, fc2, fc3, fc4 = st.columns([2, 1.2, 1.2, 1.2])
    with fc1:
        search = st.text_input("Search query text", placeholder="Filter by keyword…")
    with fc2:
        show_errors = st.checkbox("Errors only", value=False)
    with fc3:
        show_refusals = st.checkbox("Refusals only", value=False)
    with fc4:
        latency_thresh = st.number_input("Min latency (ms)", value=0, step=100)

    filtered = df.copy()
    if search:
        filtered = filtered[filtered["query"].str.contains(search, case=False, na=False)]
    if show_errors:
        filtered = filtered[filtered["is_error"]]
    if show_refusals:
        filtered = filtered[filtered["quality.is_refusal"]]
    if latency_thresh > 0:
        filtered = filtered[filtered["timings.total_ms"] >= latency_thresh]

    # Summary table
    display_cols = {
        "ts":                    "Time",
        "query":                 "Query",
        "timings.total_ms":      "Total ms",
        "timings.retrieval_ms":  "Retrieval ms",
        "timings.rerank_ms":     "Rerank ms",
        "timings.llm_ms":        "LLM ms",
        "tokens.input":          "In Tokens",
        "tokens.output":         "Out Tokens",
        "cost_usd":              "Cost ($)",
        "quality.citation_covered": "Cited?",
        "quality.is_refusal":    "Refusal?",
        "is_error":              "Error?",
    }
    avail = {k: v for k, v in display_cols.items() if k in filtered.columns}
    tbl = filtered[list(avail.keys())].rename(columns=avail).tail(200)
    tbl["Total ms"]  = tbl["Total ms"].round(1)
    tbl["Cost ($)"]  = tbl["Cost ($)"].apply(lambda x: f"${x:.6f}")

    st.dataframe(
        tbl.sort_values("Time", ascending=False),
        use_container_width=True,
        height=320,
    )

    # Single trace deep-dive
    st.markdown("---")
    st.markdown("#### Deep-dive: inspect a single trace")
    trace_ids = filtered["trace_id"].tolist() if "trace_id" in filtered.columns else []
    if trace_ids:
        selected_id = st.selectbox("Select Trace ID", options=trace_ids[-50:][::-1])
        row = filtered[filtered["trace_id"] == selected_id].iloc[0]

        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Total Latency", f"{row['timings.total_ms']:.0f} ms")
        d2.metric("Input Tokens",  str(int(row["tokens.input"])))
        d3.metric("Output Tokens", str(int(row["tokens.output"])))
        d4.metric("Cost", f"${row['cost_usd']:.6f}")

        st.markdown("**Query**")
        st.code(row.get("query", ""), language=None)

        if row.get("answer"):
            st.markdown("**Answer**")
            st.code(row.get("answer", ""), language=None)

        if row.get("error"):
            st.error(f"**Error:** {row['error']}")

        # Component waterfall
        st.markdown("**Latency Waterfall**")
        stages = ["Retrieval", "Re-rank", "LLM"]
        timings = [row["timings.retrieval_ms"], row["timings.rerank_ms"], row["timings.llm_ms"]]
        colors  = [COLORS["retrieval"], COLORS["rerank"], COLORS["llm"]]
        wfig = go.Figure(go.Bar(
            x=stages, y=timings,
            marker_color=colors,
            text=[f"{v:.0f}ms" for v in timings],
            textposition="outside",
        ))
        wfig.update_layout(**PLOTLY_LAYOUT, yaxis_title="ms", height=250)
        st.plotly_chart(wfig, use_container_width=True)

        # Context chunks
        chunks = row.get("context_chunks", [])
        if isinstance(chunks, list) and chunks:
            st.markdown("**Retrieved Context Chunks**")
            for i, chunk in enumerate(chunks):
                content = chunk.get("content", str(chunk)) if isinstance(chunk, dict) else str(chunk)
                with st.expander(f"Chunk {i+1} — {len(content)} chars"):
                    st.write(content)
    else:
        st.info("No traces match the current filters.")

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("""
<hr style='border-color:rgba(255,255,255,0.07);margin-top:24px'>
<p style='text-align:center;font-size:12px;color:#4b5563'>
Agency Agents SRE Dashboard · Auto-refreshes every 10s cache TTL ·
Traces stored at <code>traces/traces.jsonl</code>
</p>
""", unsafe_allow_html=True)
