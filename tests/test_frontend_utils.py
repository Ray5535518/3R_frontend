import io
from unittest.mock import Mock, patch

import pandas as pd
import pytest
import requests

from frontend_utils import SAMPLE_CSV, build_results_dataframe, request_predictions, results_csv

PREDICTION = {"row_index": 0, "sepal_length": 5.1, "sepal_width": 3.5,
              "petal_length": 1.4, "petal_width": 0.2, "predicted_species": "setosa",
              "confidence": 0.98, "probabilities": {"setosa": 0.98, "versicolor": 0.01, "virginica": 0.01}}


def test_sample_csv():
    df = pd.read_csv(io.StringIO(SAMPLE_CSV))
    assert df.shape == (3, 4)
    assert list(df.columns) == ["sepal_length", "sepal_width", "petal_length", "petal_width"]


def test_flatten_predictions():
    df = build_results_dataframe([PREDICTION])
    assert df.loc[0, "predicted_species"] == "setosa"
    assert df.loc[0, "prob_setosa"] == 0.98


def test_export_roundtrip():
    df = build_results_dataframe([PREDICTION])
    pd.testing.assert_frame_equal(pd.read_csv(io.BytesIO(results_csv(df))), df)


@patch("frontend_utils.requests.post")
def test_api_contract(mock_post):
    mock_post.return_value = Mock(status_code=200, **{"json.return_value": {"predictions": [PREDICTION]}})
    assert request_predictions("http://backend:8000/", "sample.csv", b"csv") == [PREDICTION]
    mock_post.assert_called_once_with("http://backend:8000/predict", files={"file": ("sample.csv", b"csv", "text/csv")}, timeout=30)


@pytest.mark.parametrize("status", [422, 500])
@patch("frontend_utils.requests.post")
def test_api_errors(mock_post, status):
    mock_post.return_value = Mock(status_code=status, **{"json.return_value": {"detail": "bad input"}})
    with pytest.raises(ValueError, match=f"HTTP {status}: bad input"):
        request_predictions("http://backend:8000", "sample.csv", b"csv")


@patch("frontend_utils.requests.post")
def test_invalid_json(mock_post):
    mock_post.return_value = Mock(status_code=200, **{"json.side_effect": ValueError()})
    with pytest.raises(ValueError, match="JSON"):
        request_predictions("http://backend:8000", "sample.csv", b"csv")


@patch("frontend_utils.requests.post")
def test_connection_failure(mock_post):
    mock_post.side_effect = requests.ConnectionError("offline")
    with pytest.raises(requests.ConnectionError):
        request_predictions("http://backend:8000", "sample.csv", b"csv")


@patch("frontend_utils.requests.post")
def test_missing_predictions(mock_post):
    mock_post.return_value = Mock(status_code=200, **{"json.return_value": {}})
    with pytest.raises(ValueError, match="predictions"):
        request_predictions("http://backend:8000", "sample.csv", b"csv")
