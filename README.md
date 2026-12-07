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

## 功能與系統架構

前端負責 CSV 上傳、呼叫後端 API、結果表格與圖表，不執行模型訓練或推論。

```mermaid
flowchart LR
  A[CSV upload] --> B[Streamlit]
  B -->|POST /predict| C[FastAPI backend]
  C -->|JSON predictions| B
  B --> D[Charts and CSV export]
```

## 本機整合示範（Ubuntu / WSL）

先啟動後端，例如 `uvicorn example.api:app --host 127.0.0.1 --port 8002`，再於前端目錄執行：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
BACKEND_URL=http://127.0.0.1:8002 streamlit run app.py --server.port=8501
```

開啟 http://localhost:8501。容器內的 BACKEND_URL 仍使用 Compose 服務名稱 `http://backend:8000`。

1. 確認側邊欄後端連線狀態。
2. 點擊「下載範例 CSV」，再上傳該檔案（3 筆示範資料）。
3. 點擊「開始預測」，檢查分類、信心分數及圖表。
4. 點擊「下載預測結果 CSV」，結果保留在目前 Streamlit session；更換輸入檔案時清除舊結果。

輸入欄位：`sepal_length,sepal_width,petal_length,petal_width`。輸出 CSV 包含預測品種、信心分數與各品種機率。平均信心分數並非模型準確率。

## 測試與 CI

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

測試包含 CSV 格式、結果轉換、匯出、模擬 API 正常回應與錯誤處理。HTTP 測試使用 mock，不需要啟動後端，也不等同於實際前後端端對端測試。GitHub Actions 在 push 與 pull request 執行測試。

實際整合驗證需另行啟動前後端，確認正常 CSV 成功預測、缺欄位 CSV 顯示錯誤、下載結果內容一致。
