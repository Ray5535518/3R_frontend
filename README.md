# Iris Classification Prediction System — Frontend (3R Final Project)

3R 課程 Final Project 的 Streamlit 前端儲存庫，透過 HTTP API 串接鳶尾花（Iris）分類預測後端，前端僅負責互動上傳與結果視覺化，不包含任何模型運算。

## 環境變數

- `BACKEND_URL`：後端 API 基底網址，預設值為 `http://backend:8000`（嚴禁寫死 `localhost`）。

## 本地執行

```bash
pip install -r requirements.txt
# 依實際後端位址設定環境變數（例如部署或容器網路位址）
streamlit run app.py --server.address=0.0.0.0 --server.port=8501
```

## Docker 建置與執行

```bash
docker build -t iris-frontend:v1.0.0 .
docker run --rm -p 8501:8501 -e BACKEND_URL=http://backend:8000 iris-frontend:v1.0.0
```
