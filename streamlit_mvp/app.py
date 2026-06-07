"""Streamlit-MVP дашборда PM Metrics.

Ранний прототип для проверки гипотез по метрикам до готовности
полноценного фронтенда. Источник данных подключается на следующих этапах.
"""

import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="PM Metrics MVP", layout="wide")
st.title("PM Metrics — MVP")

st.caption("Ранний прототип дашборда метрик.")

with st.sidebar:
    st.header("Статус API")
    try:
        resp = requests.get(f"{API_URL}/health", timeout=3)
        resp.raise_for_status()
        data = resp.json()
        st.success(f"API: {data['status']} (v{data['version']})")
    except requests.RequestException as exc:
        st.error(f"API недоступен: {exc}")

st.info("Метрики появятся здесь по мере реализации backend-эндпоинтов.")
