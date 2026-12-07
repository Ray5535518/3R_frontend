"""Frontend CSV and HTTP helpers, independent of Streamlit."""
from typing import Any

import pandas as pd
import requests

SAMPLE_CSV = "sepal_length,sepal_width,petal_length,petal_width\n5.1,3.5,1.4,0.2\n6.0,2.9,4.5,1.5\n6.5,3.0,5.8,2.2\n"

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


def results_csv(df: pd.DataFrame) -> bytes:
    """Export the displayed predictions without a pandas index."""
    return df.to_csv(index=False).encode("utf-8-sig")


def request_predictions(backend_url: str, filename: str, content: bytes,
                        timeout: int = 30) -> list[dict[str, Any]]:
    """Upload a CSV using the backend's multipart API contract."""
    response = requests.post(f"{backend_url.rstrip('/')}/predict",
                             files={"file": (filename, content, "text/csv")},
                             timeout=timeout)
    if response.status_code != 200:
        raise ValueError(f"HTTP {response.status_code}: {extract_error_detail(response)}")
    try:
        payload = response.json()
    except ValueError as exc:
        raise ValueError("後端回傳的預測結果不是有效的 JSON 格式。") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("predictions"), list):
        raise ValueError("後端回傳格式缺少 predictions 清單。")
    predictions = payload["predictions"]
    required = {"row_index", "sepal_length", "sepal_width", "petal_length", "petal_width", "predicted_species", "confidence", "probabilities"}
    if any(not isinstance(item, dict) or not required.issubset(item) for item in predictions):
        raise ValueError("後端預測結果缺少必要欄位。")
    return predictions
