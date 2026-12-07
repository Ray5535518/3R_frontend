"""Streamlit frontend for the Iris Classification Prediction System."""

from __future__ import annotations

import os
import hashlib

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

from frontend_utils import (
    SAMPLE_CSV, build_results_dataframe, extract_error_detail,
    request_predictions, results_csv,
)

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000").rstrip("/")
HEALTH_TIMEOUT_SECONDS = 5
PREDICT_TIMEOUT_SECONDS = 30

SPECIES_COLORS: dict[str, str] = {
    "setosa": "#2E86AB",
    "versicolor": "#F18F01",
    "virginica": "#C73E1D",
}


def check_backend_health(backend_url: str) -> tuple[bool, str]:
    """Check whether the backend `/health` endpoint is reachable and healthy."""
    try:
        response = requests.get(
            f"{backend_url}/health",
            timeout=HEALTH_TIMEOUT_SECONDS,
        )
        if response.status_code == 200:
            payload = response.json()
            status_text = payload.get("status", "ok")
            return True, f"連線正常（status: {status_text}）"
        return False, f"後端回應異常（HTTP {response.status_code}）"
    except requests.exceptions.RequestException as exc:
        return False, f"無法連線至後端服務：{exc}"
    except ValueError:
        return False, "後端 `/health` 回傳格式非有效 JSON。"


def render_sidebar(backend_url: str) -> None:
    """Render backend connection information and live health status in the sidebar."""
    with st.sidebar:
        st.header("後端連線狀態")
        st.caption("目前設定的 `BACKEND_URL`：")
        st.code(backend_url, language="text")

        is_healthy, message = check_backend_health(backend_url)
        if is_healthy:
            st.success(message)
        else:
            st.error(message)

        if st.button("重新檢查連線", width="stretch"):
            st.rerun()

        st.divider()
        st.subheader("CSV 欄位規格")
        st.markdown(
            "上傳的 CSV 必須包含以下 4 個數值特徵欄位：\n"
            "- `sepal_length`（花萼長度）\n"
            "- `sepal_width`（花萼寬度）\n"
            "- `petal_length`（花瓣長度）\n"
            "- `petal_width`（花瓣寬度）"
        )


def render_visualizations(results_df: pd.DataFrame) -> None:
    """Render prediction summary metrics, table, bar chart, and scatter plot."""
    st.subheader("預測結果總覽")

    col1, col2, col3 = st.columns(3)
    col1.metric("預測筆數", len(results_df))
    if "confidence" in results_df.columns and not results_df["confidence"].isna().all():
        avg_conf = float(results_df["confidence"].mean())
        col2.metric("平均信心分數", f"{avg_conf:.2%}")
    else:
        col2.metric("平均信心分數", "N/A")

    if "predicted_species" in results_df.columns and not results_df.empty:
        top_species = str(results_df["predicted_species"].mode().iloc[0])
        col3.metric("最多預測品種", top_species)
    else:
        col3.metric("最多預測品種", "N/A")

    st.subheader("完整預測結果表格")
    st.dataframe(results_df, width="stretch", hide_index=True)
    st.download_button("下載預測結果 CSV", results_csv(results_df),
                       file_name="iris_predictions.csv", mime="text/csv")

    st.subheader("視覺化分析")
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        counts_df = (
            results_df["predicted_species"]
            .value_counts()
            .rename_axis("predicted_species")
            .reset_index(name="count")
        )
        bar_fig = px.bar(
            counts_df,
            x="predicted_species",
            y="count",
            color="predicted_species",
            color_discrete_map=SPECIES_COLORS,
            text="count",
            title="各預測品種數量統計",
            labels={
                "predicted_species": "預測品種",
                "count": "樣本數",
            },
        )
        bar_fig.update_layout(showlegend=False)
        st.plotly_chart(bar_fig, width="stretch")

    with chart_col2:
        scatter_fig = px.scatter(
            results_df,
            x="petal_length",
            y="petal_width",
            color="predicted_species",
            color_discrete_map=SPECIES_COLORS,
            hover_data=[
                "row_index",
                "sepal_length",
                "sepal_width",
                "confidence",
            ],
            title="花瓣長度 vs 花瓣寬度（依預測品種著色）",
            labels={
                "petal_length": "花瓣長度 (petal_length)",
                "petal_width": "花瓣寬度 (petal_width)",
                "predicted_species": "預測品種",
            },
        )
        st.plotly_chart(scatter_fig, width="stretch")


def main() -> None:
    """Run the Iris Classification Prediction Streamlit application."""
    st.set_page_config(
        page_title="鳶尾花（Iris）分類預測系統",
        page_icon="🌸",
        layout="wide",
    )

    render_sidebar(BACKEND_URL)

    st.title("🌸 鳶尾花（Iris）分類預測系統")
    st.markdown(
        "請上傳包含 **`sepal_length`**、**`sepal_width`**、**`petal_length`**、"
        "**`petal_width`** 四個數值特徵欄位的 CSV 檔案（例如 30 筆獨立測試資料 "
        "`iris_test.csv` 或 `iris_test_features.csv`），並點擊「**開始預測**」送交後端 API 推論。"
    )

    st.download_button("下載範例 CSV", SAMPLE_CSV,
                       file_name="iris_sample.csv", mime="text/csv")
    uploaded_file = st.file_uploader(
        "選擇欲預測的 CSV 檔案",
        type=["csv"],
        help="僅支援 .csv 格式，需包含四個鳶尾花數值特徵欄位。",
    )

    if uploaded_file is not None:
        st.caption(
            f"已選擇檔案：`{uploaded_file.name}`（{uploaded_file.size:,} bytes）"
        )

    predict_clicked = st.button(
        "開始預測",
        type="primary",
        disabled=uploaded_file is None,
    )

    file_key = (uploaded_file.name, hashlib.sha256(uploaded_file.getvalue()).hexdigest()) if uploaded_file is not None else None
    if st.session_state.get("prediction_file") != file_key:
        st.session_state.pop("prediction_results", None)
        st.session_state["prediction_file"] = file_key

    if predict_clicked and uploaded_file is not None:
        st.session_state.pop("prediction_results", None)
        with st.spinner("正在呼叫後端 API 進行鳶尾花品種推論..."):
            try:
                predictions = request_predictions(BACKEND_URL, uploaded_file.name,
                                                  uploaded_file.getvalue(), PREDICT_TIMEOUT_SECONDS)
            except (ValueError, requests.exceptions.RequestException) as exc:
                st.error(str(exc))
                return
        if not predictions:
            st.warning("後端未回傳任何預測結果。")
            return
        st.session_state["prediction_results"] = build_results_dataframe(predictions)

    if "prediction_results" in st.session_state:
        results_df = st.session_state["prediction_results"]
        st.success(f"預測完成！共取得 {len(results_df)} 筆樣本結果。")
        render_visualizations(results_df)


if __name__ == "__main__":
    main()
