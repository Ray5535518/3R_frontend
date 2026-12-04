"""Streamlit frontend for the Iris Classification Prediction System."""

from __future__ import annotations

import os
from typing import Any

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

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


def extract_error_detail(response: requests.Response) -> str:
    """Safely extract a readable error detail message from a backend response."""
    try:
        payload = response.json()
        if isinstance(payload, dict) and "detail" in payload:
            return str(payload["detail"])
    except ValueError:
        pass
    return response.text or f"HTTP {response.status_code}"


def build_results_dataframe(predictions: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert backend prediction payloads into a clean display DataFrame."""
    rows: list[dict[str, Any]] = []
    for item in predictions:
        row: dict[str, Any] = {
            "row_index": item.get("row_index"),
            "sepal_length": item.get("sepal_length"),
            "sepal_width": item.get("sepal_width"),
            "petal_length": item.get("petal_length"),
            "petal_width": item.get("petal_width"),
            "predicted_species": item.get("predicted_species"),
            "confidence": item.get("confidence"),
        }
        probs = item.get("probabilities")
        if isinstance(probs, dict):
            for species_name, prob in probs.items():
                row[f"prob_{species_name}"] = prob
        rows.append(row)
    return pd.DataFrame(rows)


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

        if st.button("重新檢查連線", use_container_width=True):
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
    st.dataframe(results_df, use_container_width=True, hide_index=True)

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
        st.plotly_chart(bar_fig, use_container_width=True)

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
        st.plotly_chart(scatter_fig, use_container_width=True)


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

    if predict_clicked and uploaded_file is not None:
        with st.spinner("正在呼叫後端 API 進行鳶尾花品種推論..."):
            try:
                response = requests.post(
                    f"{BACKEND_URL}/predict",
                    files={
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            "text/csv",
                        )
                    },
                    timeout=PREDICT_TIMEOUT_SECONDS,
                )
            except requests.exceptions.RequestException as exc:
                st.error(
                    f"無法連線至後端 API（`{BACKEND_URL}`），"
                    f"請確認後端服務已啟動且網路設定正確。\n\n詳細資訊：{exc}"
                )
                return

        if response.status_code == 200:
            try:
                payload = response.json()
                predictions = payload.get("predictions", [])
            except ValueError:
                st.error("後端回傳的預測結果不是有效的 JSON 格式。")
                return

            if not predictions:
                st.warning("後端未回傳任何預測結果。")
                return

            results_df = build_results_dataframe(predictions)
            st.success(f"預測完成！共取得 {len(results_df)} 筆樣本結果。")
            render_visualizations(results_df)
        elif response.status_code == 422:
            detail = extract_error_detail(response)
            st.error(f"資料驗證失敗（HTTP 422）：{detail}")
        else:
            detail = extract_error_detail(response)
            st.error(f"後端發生非預期錯誤（HTTP {response.status_code}）：{detail}")


if __name__ == "__main__":
    main()
