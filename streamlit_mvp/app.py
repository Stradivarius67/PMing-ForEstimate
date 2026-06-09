"""Streamlit-MVP дашборда PM Metrics.

Самодостаточный прототип: загрузка CSV → расчёт ядра метрик (lead time с
перцентилями, velocity по спринтам, распределение статусов, defect rate) →
графики. Не требует backend: метрики считаются локально из загруженного файла.
"""

from __future__ import annotations

import io
import os

import pandas as pd
import requests
import streamlit as st

from metrics import (
    DEFAULT_MAPPING,
    canonical_status,
    defect_rate,
    lead_time_days,
    percentiles,
    velocity_by_sprint,
)

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="PM Metrics MVP", layout="wide")
st.title("PM Metrics — MVP")
st.caption("Загрузите CSV с задачами и получите ядро метрик.")


with st.sidebar:
    st.header("Статус API")
    try:
        resp = requests.get(f"{API_URL}/health", timeout=3)
        resp.raise_for_status()
        data = resp.json()
        st.success(f"API: {data['status']} (v{data['version']})")
    except requests.RequestException:
        st.info("API недоступен — MVP работает автономно.")

    st.header("Пример формата")
    st.code(
        "id,title,status,type,story_points,sprint,created_at,closed_at\n"
        "1,Login,Done,story,3,Sprint 1,2026-01-01,2026-01-04",
        language="csv",
    )


uploaded = st.file_uploader("CSV с задачами", type=["csv"])

if uploaded is None:
    st.stop()

df = pd.read_csv(io.BytesIO(uploaded.getvalue()))
st.subheader("Предпросмотр данных")
st.dataframe(df.head(20), use_container_width=True)

# Маппинг колонок (с настройкой через сайдбар).
with st.sidebar:
    st.header("Маппинг колонок")
    columns = ["—", *df.columns.tolist()]

    def pick(label: str, default: str) -> str | None:
        idx = columns.index(default) if default in columns else 0
        choice = st.selectbox(label, columns, index=idx)
        return None if choice == "—" else choice

    mapping = {key: pick(key, default) for key, default in DEFAULT_MAPPING.items()}

if not mapping["status"] or not mapping["created_at"]:
    st.warning("Для метрик нужны как минимум колонки status и created_at.")
    st.stop()

# Нормализация статусов и расчёт длительностей.
df["_canonical"] = df[mapping["status"]].map(canonical_status)
df["_lead_days"] = df.apply(lambda row: lead_time_days(row, mapping), axis=1)

done = df[df["_canonical"] == "done"]
lead_values = df["_lead_days"].dropna().tolist()

# --- KPI ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Всего задач", len(df))
col2.metric("Выполнено", len(done))
pcts = percentiles(lead_values)
col3.metric("Lead time p50 (дн.)", "—" if pcts["p50"] is None else f"{pcts['p50']:.1f}")
col4.metric("Lead time p85 (дн.)", "—" if pcts["p85"] is None else f"{pcts['p85']:.1f}")

# --- Lead time распределение ---
st.subheader("Распределение lead time (дни)")
if lead_values:
    hist = pd.Series(lead_values, name="lead_time").value_counts(bins=10, sort=False)
    hist.index = hist.index.astype(str)
    st.bar_chart(hist)
else:
    st.info("Нет завершённых задач с датами для расчёта lead time.")

# --- Velocity ---
st.subheader("Velocity по спринтам")
vel = velocity_by_sprint(df, mapping)
if vel is not None and not vel.empty:
    st.bar_chart(vel.set_index("sprint")[["completed_points"]])
    st.dataframe(vel, use_container_width=True)
else:
    st.info("Нет данных по спринтам (нужны колонки sprint и story_points).")

# --- Распределение по статусам ---
st.subheader("Распределение по каноническим стадиям")
status_counts = df["_canonical"].value_counts()
st.bar_chart(status_counts)

# --- Defect rate ---
st.subheader("Defect rate")
dr = defect_rate(df, mapping)
if dr is None:
    st.info("Нет колонки type — defect rate недоступен.")
else:
    st.metric("Доля дефектов", f"{dr * 100:.1f}%")
