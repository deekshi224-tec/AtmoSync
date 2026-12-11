from __future__ import annotations

from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------
# AtmoSync - Micro-Climate Arbitrage Analytics
# Works with the sensor_data.csv format (sensor-level records).
# ---------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DEFAULT_CSV = DATA_DIR / "sensor_data.csv"

st.set_page_config(
    page_title="AtmoSync | Climate Intelligence",
    page_icon="🌦️",
    layout="wide",
)

st.markdown("""
<style>
.stApp {background:linear-gradient(145deg,#08121d,#0b1b28); color:#e8f0f6;}
[data-testid="stSidebar"] {background:#0d1b28;}
.block-container {max-width:1500px;padding-top:1.5rem;}
div[data-testid="stMetric"] {background:#122536;border:1px solid #294052;
 border-radius:14px;padding:15px;}
.hero {background:linear-gradient(110deg,#143443,#102536);
 border:1px solid #286052;border-radius:18px;padding:22px;margin-bottom:18px;}
.hero h1 {color:#f3fafc;margin:0;}
.hero p {color:#aac1ce;margin:7px 0 0;}
</style>
""", unsafe_allow_html=True)


def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [
        str(c).strip().lower().replace(" ", "_").replace("-", "_")
        for c in df.columns
    ]
    return df


def find_column(df: pd.DataFrame, names: list[str]) -> str | None:
    """Return the first matching source column, including common variants."""
    for name in names:
        key = name.lower().replace(" ", "_").replace("-", "_")
        if key in df.columns:
            return key
    return None


def numeric_series(df: pd.DataFrame, candidates: list[str], default=0.0):
    col = find_column(df, candidates)
    if col is None:
        return pd.Series(default, index=df.index, dtype="float64")
    return pd.to_numeric(df[col], errors="coerce").fillna(default)


def text_series(df: pd.DataFrame, candidates: list[str], default="Unknown"):
    col = find_column(df, candidates)
    if col is None:
        return pd.Series(default, index=df.index, dtype="object")
    return df[col].fillna(default).astype(str).replace("", default)


def truthy(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower().isin(
        ["true", "1", "yes", "y", "alert", "high"]
    )


def normalise_sensor_data(source: pd.DataFrame) -> pd.DataFrame:
    """Convert the uploaded sensor dataset into one consistent dashboard schema."""
    raw = clean_columns(source)

    # Identify important columns without requiring the old shipment template.
    shipment_col = find_column(raw, ["shipment_id", "shipment", "shipmentid"])
    if shipment_col is None:
        raise ValueError(
            "Could not find shipment_id. Please upload the AtmoSync sensor dataset."
        )

    out = pd.DataFrame(index=raw.index)
    out["shipment_id"] = raw[shipment_col].fillna("Unknown").astype(str)
    out["container_id"] = text_series(raw, ["container_id", "container", "containerid"])
    out["sensor_id"] = text_series(raw, ["sensor_id", "sensor", "sensorid"])
    out["origin"] = text_series(raw, ["origin_city", "origin", "source_city"])
    out["destination"] = text_series(
        raw, ["primary_market", "destination", "destination_city", "market"]
    )
    out["secondary_market"] = text_series(
        raw, ["secondary_market", "alternate_market", "alternative_market"]
    )
    out["product"] = text_series(
        raw, ["commodity_type", "product", "commodity", "cargo_type"]
    )

    out["temperature_c"] = numeric_series(
        raw, ["temperature", "temperature_c", "temp_c", "temperature_celsius"]
    )
    out["humidity_pct"] = numeric_series(
        raw, ["humidity", "humidity_pct", "relative_humidity"]
    )
    out["vibration"] = numeric_series(
        raw, ["vibration", "vibration_level", "vibration_g"]
    )

    out["risk_score"] = numeric_series(
        raw, ["spoilage_risk_score", "risk_score", "spoilage_score"]
    ).clip(0, 100)

    risk_col = find_column(raw, ["spoilage_risk", "risk_level", "risk_category"])
    if risk_col:
        risk_text = raw[risk_col].astype(str).str.strip().str.lower()
        mapping = {
            "high": "High", "critical": "High",
            "medium": "Moderate", "moderate": "Moderate",
            "low": "Low",
        }
        out["risk_level"] = risk_text.map(mapping)
    else:
        out["risk_level"] = np.nan

    computed_level = np.select(
        [out["risk_score"] >= 65, out["risk_score"] >= 35],
        ["High", "Moderate"],
        default="Low",
    )
    out["risk_level"] = out["risk_level"].fillna(
        pd.Series(computed_level, index=out.index)
    )

    # Preserve actual alert flags if the dataset contains them.
    for flag in ["temperature_alert", "humidity_alert", "vibration_alert"]:
        col = find_column(raw, [flag])
        out[flag] = truthy(raw[col]) if col else False

    out["quantity_kg"] = numeric_series(
        raw, ["quantity_kg", "quantity", "cargo_quantity_kg"]
    )
    out["estimated_spoilage_pct"] = numeric_series(
        raw, ["estimated_spoilage_pct", "spoilage_pct", "spoilage_percentage"]
    ).clip(0, 100)

    out["arbitrage_margin_inr"] = numeric_series(
        raw, [
            "estimated_arbitrage_margin_inr",
            "arbitrage_margin_inr",
            "arbitrage_margin",
        ]
    )

    out["primary_price"] = numeric_series(
        raw, [
            "primary_market_price_inr_per_kg",
            "primary_market_price",
            "primary_price_inr_per_kg",
        ]
    )
    out["secondary_price"] = numeric_series(
        raw, [
            "secondary_market_price_inr_per_kg",
            "secondary_market_price",
            "secondary_price_inr_per_kg",
        ]
    )

    time_col = find_column(
        raw, ["timestamp", "recorded_at", "created_at", "datetime", "date_time"]
    )
    if time_col:
        out["timestamp"] = pd.to_datetime(raw[time_col], errors="coerce")
    else:
        out["timestamp"] = pd.NaT

    # Retain all source columns for the downloadable data table.
    for col in raw.columns:
        if col not in out.columns:
            out[f"source_{col}"] = raw[col].values

    # Sensor CSVs often contain many readings for one shipment. Show the
    # latest reading per shipment when a usable timestamp exists.
    if out["timestamp"].notna().any():
        out = out.sort_values("timestamp")
        out = out.drop_duplicates("shipment_id", keep="last")

    out["status"] = np.select(
        [
            out["temperature_alert"] | out["humidity_alert"] | out["vibration_alert"],
            out["risk_level"].eq("High"),
            out["risk_level"].eq("Moderate"),
        ],
        ["Sensor alert", "High risk", "Monitor"],
        default="Normal",
    )
    out["route"] = out["origin"] + " → " + out["destination"]
    out["estimated_exposure_inr"] = (
        out["quantity_kg"] * out["primary_price"] *
        out["estimated_spoilage_pct"] / 100
    )
    # Where source prices/spoilage percentage are unavailable, do not
    # manufacture a financial exposure estimate.
    out.loc[
        (out["primary_price"] <= 0) | (out["estimated_spoilage_pct"] <= 0),
        "estimated_exposure_inr"
    ] = np.nan

    return out.reset_index(drop=True)


def money(value) -> str:
    if pd.isna(value):
        return "N/A"
    value = float(value)
    if abs(value) >= 10_000_000:
        return f"₹{value / 10_000_000:.2f} Cr"
    if abs(value) >= 100_000:
        return f"₹{value / 100_000:.2f} L"
    return f"₹{value:,.0f}"


def style_chart(fig, height=320):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#c4d3dd"),
        margin=dict(l=10, r=10, t=35, b=10),
        legend=dict(orientation="h", y=1.12),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(150,180,200,.12)")
    return fig


# ----------------------------- Data loading -----------------------------

st.sidebar.title("🌦️ AtmoSync")
st.sidebar.caption("MICRO-CLIMATE INTELLIGENCE")
st.sidebar.markdown("---")
st.sidebar.subheader("Data source")

uploaded = st.sidebar.file_uploader("Upload AtmoSync sensor CSV", type=["csv"])
data_source = None
source_name = ""

try:
    if uploaded is not None:
        source = pd.read_csv(uploaded)
        source_name = uploaded.name
    elif DEFAULT_CSV.exists():
        source = pd.read_csv(DEFAULT_CSV)
        source_name = str(DEFAULT_CSV.relative_to(BASE_DIR))
    else:
        st.error(
            f"Dataset not found at `{DEFAULT_CSV}`. Upload your sensor CSV "
            "using the sidebar, or place it in the project's data folder."
        )
        st.stop()

    data = normalise_sensor_data(source)
    data_source = data
    st.sidebar.success(f"Loaded {len(source):,} sensor rows")
    st.sidebar.caption(f"Dashboard records: {len(data):,} shipments")
except Exception as exc:
    st.error(f"Could not load sensor CSV: {exc}")
    st.info(
        "Check that this is the AtmoSync sensor dataset and that it contains "
        "a shipment_id column."
    )
    st.stop()

st.sidebar.markdown("---")
st.sidebar.subheader("Filters")
products_all = sorted(data["product"].dropna().unique().tolist())
origins_all = sorted(data["origin"].dropna().unique().tolist())
destinations_all = sorted(data["destination"].dropna().unique().tolist())
selected_products = st.sidebar.multiselect(
    "Commodity", products_all, default=products_all
)
selected_risks = st.sidebar.multiselect(
    "Spoilage risk", ["High", "Moderate", "Low"],
    default=["High", "Moderate", "Low"]
)
selected_containers = st.sidebar.multiselect(
    "Container", sorted(data["container_id"].unique().tolist()),
    default=sorted(data["container_id"].unique().tolist())
)

filtered = data[
    data["product"].isin(selected_products)
    & data["risk_level"].isin(selected_risks)
    & data["container_id"].isin(selected_containers)
].copy()

# ------------------------------- Header ---------------------------------

st.markdown("""
<div class="hero">
  <div style="color:#59e3cd;font-size:.72rem;letter-spacing:.16em;font-weight:700">
    CLIMATE-AWARE SUPPLY CHAIN CONTROL TOWER
  </div>
  <h1>AtmoSync: Micro-Climate Arbitrage Analytics</h1>
  <p>Monitor container conditions, identify spoilage exposure and compare
  market opportunities using your sensor dataset.</p>
</div>
""", unsafe_allow_html=True)

st.caption(
    f"Data source: {source_name}  |  Updated dashboard view: "
    f"{datetime.now().strftime('%d %b %Y, %H:%M')}"
)

if filtered.empty:
    st.warning("No records match the selected filters. Adjust the sidebar filters.")
    st.stop()

# -------------------------------- KPIs ----------------------------------

total = len(filtered)
high = int((filtered["risk_level"] == "High").sum())
moderate = int((filtered["risk_level"] == "Moderate").sum())
avg_risk = float(filtered["risk_score"].mean())
alert_count = int(
    (filtered["temperature_alert"] |
     filtered["humidity_alert"] |
     filtered["vibration_alert"]).sum()
)
margin_total = filtered["arbitrage_margin_inr"].sum(min_count=1)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Shipments monitored", f"{total:,}")
k2.metric("High-risk shipments", f"{high:,}", f"{moderate} moderate")
k3.metric("Average spoilage risk", f"{avg_risk:.1f}/100")
k4.metric("Sensor alert records", f"{alert_count:,}")
k5.metric("Estimated arbitrage margin", money(margin_total))

overview, explorer, arbitrage, data_tab = st.tabs(
    ["Control tower", "Shipment explorer", "Market arbitrage", "Dataset"]
)

# ----------------------------- Control tower ----------------------------

with overview:
    left, right = st.columns([1.25, 1], gap="large")

    with left:
        st.subheader("Temperature and humidity by shipment")
        plot_data = filtered.sort_values("risk_score", ascending=False).head(30)
        plot_data = plot_data.melt(
            id_vars=["shipment_id"],
            value_vars=["temperature_c", "humidity_pct"],
            var_name="sensor_metric",
            value_name="reading",
        )
        fig = px.bar(
            plot_data, x="shipment_id", y="reading",
            color="sensor_metric", barmode="group",
            labels={"shipment_id": "Shipment", "reading": "Sensor reading",
                    "sensor_metric": "Metric"},
        )
        st.plotly_chart(style_chart(fig, 340), use_container_width=True)

    with right:
        st.subheader("Spoilage risk distribution")
        counts = (
            filtered["risk_level"].value_counts()
            .reindex(["High", "Moderate", "Low"], fill_value=0)
            .rename_axis("Risk level").reset_index(name="Shipments")
        )
        fig = px.pie(
            counts, names="Risk level", values="Shipments", hole=.62,
            color="Risk level",
            color_discrete_map={
                "High": "#ff737e", "Moderate": "#f4bd66", "Low": "#4bd8be"
            },
        )
        fig.update_traces(textinfo="percent+label")
        st.plotly_chart(style_chart(fig, 340), use_container_width=True)

    st.subheader("Highest-risk shipments")
    alerts = filtered.sort_values(
        ["risk_score", "arbitrage_margin_inr"], ascending=False
    ).head(10)
    alert_view = alerts[
        ["shipment_id", "container_id", "product", "origin", "destination",
         "temperature_c", "humidity_pct", "risk_score", "risk_level", "status"]
    ].rename(columns={
        "shipment_id": "Shipment ID", "container_id": "Container",
        "product": "Commodity", "origin": "Origin",
        "destination": "Primary market", "temperature_c": "Temperature °C",
        "humidity_pct": "Humidity %", "risk_score": "Risk score",
        "risk_level": "Risk band", "status": "Status",
    })
    st.dataframe(alert_view, use_container_width=True, hide_index=True)

    st.subheader("Container-level risk")
    container_risk = (
        filtered.groupby("container_id", as_index=False)
        .agg(avg_risk=("risk_score", "mean"),
             shipments=("shipment_id", "nunique"))
        .sort_values("avg_risk", ascending=False)
    )
    fig = px.bar(
        container_risk, x="container_id", y="avg_risk",
        color="avg_risk", text_auto=".1f",
        labels={"container_id": "Container", "avg_risk": "Average risk score"},
        color_continuous_scale=["#4bd8be", "#f4bd66", "#ff737e"],
    )
    st.plotly_chart(style_chart(fig, 300), use_container_width=True)

# ---------------------------- Shipment explorer ------------------------

with explorer:
    st.subheader("Shipment register")
    search = st.text_input(
        "Search shipment, container, commodity or market",
        placeholder="Enter an ID, commodity or city",
    )
    view = filtered.copy()
    if search.strip():
        term = search.strip().lower()
        searchable = [
            "shipment_id", "container_id", "product",
            "origin", "destination", "secondary_market"
        ]
        mask = view[searchable].astype(str).apply(
            lambda col: col.str.lower().str.contains(term, na=False)
        ).any(axis=1)
        view = view[mask]

    columns = [
        "shipment_id", "container_id", "product", "origin", "destination",
        "temperature_c", "humidity_pct", "vibration", "risk_score",
        "risk_level", "status"
    ]
    st.dataframe(
        view[columns].rename(columns={
            "shipment_id": "Shipment ID", "container_id": "Container",
            "product": "Commodity", "origin": "Origin",
            "destination": "Primary market", "temperature_c": "Temp °C",
            "humidity_pct": "Humidity %", "vibration": "Vibration",
            "risk_score": "Risk /100", "risk_level": "Risk band",
            "status": "Status",
        }),
        use_container_width=True, hide_index=True, height=400
    )
    st.download_button(
        "Download filtered shipment data",
        data=view.to_csv(index=False).encode("utf-8"),
        file_name="atmosync_filtered_shipments.csv",
        mime="text/csv",
    )

    if not view.empty:
        st.markdown("---")
        selected_id = st.selectbox(
            "Select shipment", view["shipment_id"].astype(str).tolist()
        )
        selected = view[view["shipment_id"].astype(str) == selected_id].iloc[0]

        a, b, c, d = st.columns(4)
        a.metric("Spoilage risk", f"{selected['risk_score']:.0f}/100",
                 selected["risk_level"])
        b.metric("Temperature", f"{selected['temperature_c']:.1f} °C")
        c.metric("Humidity", f"{selected['humidity_pct']:.1f}%")
        d.metric("Vibration", f"{selected['vibration']:.2f}")

        st.write("**Sensor alerts**")
        st.write({
            "Temperature alert": bool(selected["temperature_alert"]),
            "Humidity alert": bool(selected["humidity_alert"]),
            "Vibration alert": bool(selected["vibration_alert"]),
        })

# ----------------------------- Arbitrage --------------------------------

with arbitrage:
    st.subheader("Primary vs secondary market opportunity")
    st.caption(
        "Values below come from the dataset. A missing margin or price is "
        "shown as unavailable rather than being estimated."
    )

    margin_available = filtered[filtered["arbitrage_margin_inr"].notna()]
    if not margin_available.empty:
        fig = px.bar(
            margin_available.sort_values("arbitrage_margin_inr", ascending=False)
            .head(20),
            x="shipment_id", y="arbitrage_margin_inr",
            color="arbitrage_margin_inr",
            labels={"shipment_id": "Shipment", "arbitrage_margin_inr":
                    "Estimated arbitrage margin (₹)"},
            color_continuous_scale=["#f16f7a", "#e8bd6d", "#46d9bf"],
        )
        st.plotly_chart(style_chart(fig, 350), use_container_width=True)
    else:
        st.info(
            "No recognised arbitrage margin column was found. Expected "
            "`estimated_arbitrage_margin_inr` or `arbitrage_margin_inr`."
        )

    market_cols = [
        "shipment_id", "product", "destination", "secondary_market",
        "primary_price", "secondary_price", "arbitrage_margin_inr"
    ]
    market_view = filtered[market_cols].rename(columns={
        "shipment_id": "Shipment ID", "product": "Commodity",
        "destination": "Primary market",
        "secondary_market": "Secondary market",
        "primary_price": "Primary price (₹/kg)",
        "secondary_price": "Secondary price (₹/kg)",
        "arbitrage_margin_inr": "Estimated margin (₹)",
    })
    st.dataframe(market_view, use_container_width=True, hide_index=True)

    if (
        filtered["primary_price"].gt(0).any()
        and filtered["secondary_price"].gt(0).any()
    ):
        price_data = filtered[
            ["shipment_id", "primary_price", "secondary_price"]
        ].melt(
            id_vars="shipment_id",
            var_name="market",
            value_name="price_inr_per_kg",
        )
        price_data["market"] = price_data["market"].map({
            "primary_price": "Primary market",
            "secondary_price": "Secondary market",
        })
        fig = px.bar(
            price_data, x="shipment_id", y="price_inr_per_kg",
            color="market", barmode="group",
            labels={"shipment_id": "Shipment", "price_inr_per_kg": "Price (₹/kg)"},
        )
        st.plotly_chart(style_chart(fig, 330), use_container_width=True)
    else:
        st.info(
            "Primary/secondary price comparison is unavailable because both "
            "market price columns were not found in this CSV."
        )

# -------------------------------- Dataset -------------------------------

with data_tab:
    st.subheader("Source dataset preview")
    st.write(f"**Sensor rows loaded:** {len(source):,}")
    st.write(f"**Shipment records displayed:** {len(data):,}")
    st.write("**Original CSV columns:**")
    st.code(", ".join(map(str, source.columns)))
    st.dataframe(source.head(100), use_container_width=True, hide_index=True)
    st.download_button(
        "Download normalised dashboard data",
        data=data.to_csv(index=False).encode("utf-8"),
        file_name="atmosync_normalised_data.csv",
        mime="text/csv",
    )

st.markdown("---")
st.caption(
    "AtmoSync prototype | Sensor readings and risk values are sourced from "
    "the uploaded dataset. Market margin is shown only when supplied by the "
    "dataset. This dashboard is decision support, not a food-safety certification."
)
