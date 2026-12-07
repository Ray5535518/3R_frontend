# Iris Classification Prediction System — Frontend

**3R Final Project | Streamlit Web Application**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Visualization-Plotly-3F4F75?logo=plotly&logoColor=white)
![Docker](https://img.shields.io/badge/Deployment-Docker-2496ED?logo=docker&logoColor=white)

本專案為 3R 課程 Final Project 的前端儲存庫，使用 Streamlit 建立鳶尾花（Iris）分類預測系統的互動式網頁介面。使用者可上傳 CSV 檔案，透過 HTTP API 將資料送至 FastAPI 後端，並以摘要指標、表格及互動式圖表呈現預測結果，支援範例 CSV 與預測結果下載。前端將 HTTP 與 CSV 處理封裝於獨立工具模組，並透過 pytest 與 GitHub Actions 進行自動化測試。

前端不包含模型訓練、模型參數載入或分類推論邏輯。後端負責資料驗證與預訓練模型推論；前端負責使用者互動、API 通訊、結果整理及視覺化，藉此維持前後端職責分離。

## 目錄

- [主要功能](#主要功能)
- [系統架構](#系統架構)
- [專案結構](#專案結構)
- [核心函式說明](#核心函式說明)
- [環境需求與安裝](#環境需求與安裝)
- [環境變數](#環境變數)
- [本地執行](#本地執行)
- [CSV 輸入格式](#csv-輸入格式)
- [Backend API 串接](#backend-api-串接)
- [預測結果與視覺化](#預測結果與視覺化)
- [Docker 建置與執行](#docker-建置與執行)
- [測試與持續整合](#測試與持續整合)
- [功能驗證與疑難排解](#功能驗證與疑難排解)
- [可重現性與限制](#可重現性與限制)

## 主要功能

- **Backend Health Check：** 顯示後端 API 位址與即時查詢的連線狀態，支援手動重新檢查。
- **CSV File Upload：** 上傳包含四個鳶尾花數值特徵的 CSV 檔案。
- **Sample CSV Download：** 提供三筆示範資料，方便首次使用者測試。
- **CSV Export：** 下載完整預測結果（UTF-8 BOM 編碼）。
- **Session State：** 在目前 Streamlit session 保留結果，依檔名及 SHA-256 內容雜湊識別輸入檔案。
- **Automated Testing：** 以 pytest 及 mock 驗證 CSV 處理、API 契約與錯誤處理，並透過 GitHub Actions 自動執行。
- **Batch Prediction：** 透過 `POST /predict` 一次提交多筆樣本。
- **Prediction Summary：** 顯示預測筆數、平均信心分數及最多預測品種。
- **Interactive Table：** 顯示原始特徵、預測品種、信心分數與各類別機率。
- **Interactive Visualization：** 使用 Plotly 呈現品種數量長條圖與花瓣特徵散佈圖。
- **Error Handling：** 處理連線失敗、HTTP 422、其他非預期 HTTP 狀態及無效 JSON 等情況。
- **Containerized Deployment：** 支援 Docker，並透過環境變數設定後端位址。

## 系統架構

```mermaid
---
config:
  htmlLabels: false
  flowchart:
    wrappingWidth: 220
    nodeSpacing: 30
    rankSpacing: 35
---
flowchart TD
    A["User"] --> B["Streamlit UI"]
    B --> S["Download sample CSV"]
    S -.-> C["Upload CSV"]
    B --> C
    B --> D["GET /health"]
    D --> E["Health status"]
    C --> F["HTTP helper"]
    F -->|POST /predict| G["FastAPI backend"]
    G --> H["Pretrained model"]
    H --> I["JSON predictions"]
    I --> J["Validate response"]
    J --> K["Results DataFrame"]
    K --> L["Session state"]
    L --> M["Metrics and charts"]
    L --> N["CSV export"]
```


前端在 Python 程序中使用 `requests` 發送 HTTP 請求。瀏覽器與 Streamlit 服務互動，不需直接連線至後端 API。後端使用已儲存的 StandardScaler 與 Logistic Regression 模型參數進行推論；前端不重新訓練模型，也不需要自行載入模型 JSON。

| Component | Responsibility |
|---|---|
| Streamlit | 網頁介面、檔案上傳、操作按鈕與結果呈現 |
| requests | HTTP 請求、CSV multipart 上傳與回應處理 |
| `frontend_utils.py` | 獨立於 Streamlit 的 HTTP、CSV 與結果轉換工具 |
| pandas | 將預測結果轉換為 DataFrame 並匯出 CSV |
| pytest / GitHub Actions | 自動化工具函式測試與持續整合 |
| Plotly Express | 互動式長條圖與散佈圖 |
| FastAPI backend | 資料驗證、模型推論及 JSON 回應（獨立儲存庫） |

## 專案結構

```text
.
├── .github/
│   └── workflows/
│       └── frontend-ci.yml       # push / PR 自動化測試
├── tests/
│   └── test_frontend_utils.py    # CSV、API contract 與錯誤處理測試
├── .dockerignore                 # Docker build context 排除設定
├── .gitignore                    # Git 排除設定
├── app.py                        # Streamlit UI、session state 與視覺化
├── frontend_utils.py             # HTTP 請求、CSV 匯入範例與結果匯出工具
├── requirements.txt              # 執行階段相依套件
├── requirements-dev.txt          # 開發與測試相依套件
├── Dockerfile                    # 前端容器建置及啟動
└── README.md                     # 專案文件
```

## 核心函式說明

前端採用模組化設計：`app.py` 負責 UI 與狀態管理，`frontend_utils.py` 負責可獨立測試的 CSV 與 HTTP 工具，不依賴 Streamlit。

### `app.py` — User Interface

| Function | Description |
|---|---|
| `check_backend_health(backend_url)` | 發送 GET 請求，回傳 `(bool, str)` 連線狀態與訊息 |
| `render_sidebar(backend_url)` | 顯示後端位址、健康檢查與 CSV 欄位規格 |
| `render_visualizations(results_df)` | 顯示摘要、表格、CSV 下載及兩種 Plotly 圖表 |
| `main()` | 初始化頁面、管理檔案上傳、預測與 session state |

#### `check_backend_health(backend_url: str) -> tuple[bool, str]`

向 `/health` 發送 GET 請求，timeout 為 5 秒。HTTP 200 且回應可解析為預期 JSON 物件時顯示成功，其他 HTTP 狀態或請求例外顯示錯誤。程式會讀取 `status`（缺省為 `ok`），但不嚴格要求其值為 `ok`；健康檢查成功也不保證預測成功。此檢查在頁面執行時觸發，並非背景監控。

#### `render_sidebar(backend_url: str) -> None`

顯示 `BACKEND_URL`、連線狀態和四個特徵欄位。點擊「重新檢查連線」會呼叫 `st.rerun()`。

#### `render_visualizations(results_df: pd.DataFrame) -> None`

根據預測結果呈現三項摘要指標、完整表格、品種數量長條圖及花瓣特徵散佈圖。呼叫 `results_csv()` 產生可下載的 `iris_predictions.csv`。

#### `main() -> None`

設定頁面、提供範例 CSV 下載與檔案上傳；僅在有上傳檔案時啟用預測按鈕。呼叫 `request_predictions()` 執行推論請求，處理 HTTP、JSON 與網路例外。非空結果轉換為 DataFrame 並保存在 session state，後續 rerun 可直接呈現，不必重新呼叫預測 API。

### `frontend_utils.py` — CSV and HTTP Helpers

| Function / Constant | Description |
|---|---|
| `SAMPLE_CSV` | 三筆、四個特徵欄位的範例 CSV 字串 |
| `extract_error_detail(response)` | 擷取 JSON 的 `detail` 或替代錯誤文字 |
| `build_results_dataframe(predictions)` | 展開巢狀機率字典並建立 DataFrame |
| `results_csv(df)` | 匯出不含 pandas index 的 CSV bytes |
| `request_predictions(backend_url, filename, content, timeout=30)` | 發送 multipart 請求並驗證回應 |

#### `extract_error_detail(response: requests.Response) -> str`

優先取用 JSON 物件中的 `detail`，否則使用原始回應文字，最後以 HTTP 狀態碼作為替代訊息。

#### `build_results_dataframe(predictions: list[dict[str, Any]]) -> pd.DataFrame`

每筆預測轉換為一列，保留 `row_index`、四個原始特徵、`predicted_species` 與 `confidence`。將 `probabilities` 字典展開為 `prob_setosa`、`prob_versicolor`、`prob_virginica` 等欄位，實際欄位依後端回傳而定。不重新計算機率或執行模型推論。

#### `results_csv(df: pd.DataFrame) -> bytes`

使用 `df.to_csv(index=False).encode("utf-8-sig")` 匯出表格。UTF-8 BOM 有助於試算表軟體識別編碼；不輸出額外的 pandas index，但保留後端提供的 `row_index` 欄位。

#### `request_predictions(backend_url: str, filename: str, content: bytes, timeout: int = 30) -> list[dict[str, Any]]`

移除基底網址尾端斜線，以 `file` 欄位及 `text/csv` MIME type 發送 multipart POST 請求。非 HTTP 200 回應拋出含狀態碼及錯誤內容的 `ValueError`。HTTP 200 時檢查 JSON 是否為字典、`predictions` 是否為清單，以及各筆結果是否為字典且包含八個必要欄位。網路例外由 requests 傳出，交由 `main()` 處理。空清單合法，UI 顯示警告；此驗證尚未逐一檢查欄位值的型態、機率範圍或總和。

### Session State and File Identity

使用 `(uploaded_file.name, hashlib.sha256(uploaded_file.getvalue()).hexdigest())` 作為檔案識別鍵。

| State key | Purpose |
|---|---|
| `prediction_file` | 記錄目前上傳檔名與內容雜湊；無檔案時為 `None` |
| `prediction_results` | 保存最近一次成功且非空的預測 DataFrame |

更換檔名、檔案內容或移除上傳檔案會清除舊結果。重新點擊預測也先清除舊結果，避免失敗時顯示過時資料。下載結果及一般頁面 rerun 可保留目前 session 的結果。這並非跨 session、跨使用者或容器重啟的永久儲存。

```mermaid
---
config:
  htmlLabels: false
  flowchart:
    wrappingWidth: 220
---
flowchart TD
    A["Upload or remove file"] --> B["Compare file identity"]
    B --> C{"Identity changed?"}
    C -->|Yes| D["Clear old results"]
    C -->|No| E["Keep session results"]
    D --> F{"Start prediction?"}
    E --> F
    F -->|Yes| G["Clear old results"]
    G --> H["Request predictions"]
    H -->|Valid nonempty list| I["Save DataFrame in session"]
    H -->|Error or empty list| J["Show error or warning"]
    I --> K["Render and export"]
    F -->|No| L["Render if results exist"]
```

## 環境需求與安裝

### Prerequisites

- Python 3.11（與 Dockerfile 使用的版本一致；本地最低支援版本未另行確認）。
- pip。
- 可連線的 Iris Classification FastAPI 後端。
- Docker（僅容器化執行時需要）。

### Dependencies

| Package | Minimum version | Purpose |
|---|---|---|
| `streamlit` | 1.68.0 | 互動式 Web UI |
| `pandas` | 2.0.0 | 表格、CSV 與資料整理 |
| `plotly` | 5.20.0 | 互動式圖表（Plotly Express） |
| `requests` | 2.31.0 | HTTP API 通訊 |
| `pytest` (development) | 8.0 | 自動化測試 |

執行環境使用 `requirements.txt`；開發環境使用 `requirements-dev.txt`，其中 `-r requirements.txt` 同時安裝執行階段依賴。版本下限依目前設定列出，並非鎖定版本。

### macOS / Linux

在 Frontend Repository 根目錄執行：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 環境變數

| Variable | Default | Description |
|---|---|---|
| `BACKEND_URL` | `http://backend:8000` | 後端 API 基底網址 |

`app.py` 透過 `os.getenv()` 讀取設定，並以 `.rstrip("/")` 移除結尾的斜線。請在啟動 Streamlit 程序前設定正確網址；不應在程式碼中寫死 `localhost`。

| Deployment scenario | Example BACKEND_URL |
|---|---|
| 前後端皆於本機執行 | `http://localhost:8000` |
| Docker Compose 共用網路，後端服務名為 `backend` | `http://backend:8000` |
| Docker Desktop 前端容器連線至主機上的後端 | `http://host.docker.internal:8000` |
| 遠端後端 | 實際可存取的 HTTP 或 HTTPS 基底網址 |

`localhost` 在容器內指向該容器自身，不會指向另一個容器或主機。Docker Desktop 的 `host.docker.internal` 與 Compose 的服務名稱亦不可任意互換。

程式中的其他固定設定：

| Constant | Value | Purpose |
|---|---:|---|
| `HEALTH_TIMEOUT_SECONDS` | 5 | 健康檢查請求逾時設定（秒） |
| `PREDICT_TIMEOUT_SECONDS` | 30 | 預測請求逾時設定（秒） |
| `SPECIES_COLORS` | 品種色碼字典 | 統一圖表的品種配色 |

上述常數不是環境變數；目前須修改程式碼才能變更。

## 本地執行

### Step 1. 啟動後端服務

在 Backend Repository 的已安裝環境中執行（模型 JSON 必須已存在）：

```bash
uvicorn example.api:app --host 0.0.0.0 --port 8000
```

### Step 2. 設定前端後端網址並啟動

另開終端機，在 Frontend Repository 中啟用其虛擬環境。

macOS / Linux：

```bash
export BACKEND_URL=http://localhost:8000
streamlit run app.py --server.address=0.0.0.0 --server.port=8501
```

Windows PowerShell：

```powershell
$env:BACKEND_URL = "http://localhost:8000"
streamlit run app.py --server.address=0.0.0.0 --server.port=8501
```

### Step 3. 開啟網頁

瀏覽 [http://localhost:8501](http://localhost:8501)，確認側邊欄顯示後端連線正常，點擊「下載範例 CSV」，上傳取得的 `iris_sample.csv` 並點擊「開始預測」。確認三筆結果、圖表及信心分數，再點擊「下載預測結果 CSV」。若後端不在本機，請將 `BACKEND_URL` 改為實際服務位址。

## CSV 輸入格式

CSV 必須包含以下四個數值特徵欄位（單位為公分）：

| Column | Description | Type |
|---|---|---|
| `sepal_length` | 花萼長度 | Numeric |
| `sepal_width` | 花萼寬度 | Numeric |
| `petal_length` | 花瓣長度 | Numeric |
| `petal_width` | 花瓣寬度 | Numeric |

### Example

以下即為 `SAMPLE_CSV` 的內容，可透過前端下載為 `iris_sample.csv`（三筆示範資料，並非獨立測試集）。

```csv
sepal_length,sepal_width,petal_length,petal_width
5.1,3.5,1.4,0.2
6.0,2.9,4.5,1.5
6.5,3.0,5.8,2.2
```

可使用 Backend Repository 中的 `tests/data/iris_test_features.csv` 或 `tests/data/iris_test.csv` 進行測試。後者包含 `species` 真實標籤，但推論不需要此欄位，前端也不使用它計算準確率。

前端檔案選擇器限制副檔名為 `.csv`；實際的必要欄位、空資料、缺失值、非數值及非有限數值檢查由後端負責。

## Backend API 串接

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | 檢查後端是否可連線 |
| POST | `/predict` | 上傳 CSV 並取得分類預測 |

### GET `/health`

```bash
curl http://localhost:8000/health
```

預期健康回應範例（HTTP 200）：

```json
{"status": "ok"}
```

### POST `/predict`

前端以 `multipart/form-data` 傳送檔案，表單欄位名稱為 `file`，檔案媒體類型為 `text/csv`。

```python
from frontend_utils import request_predictions

predictions = request_predictions(
    BACKEND_URL, uploaded_file.name, uploaded_file.getvalue(),
    PREDICT_TIMEOUT_SECONDS,
)
```

也可在包含測試 CSV 的目錄中使用 curl（以下為 macOS / Linux 語法）：

```bash
curl -X POST http://localhost:8000/predict \
    -F "file=@iris_test_features.csv;type=text/csv"
```

### Expected Response Format

前端預期 HTTP 200 的 JSON 回應為包含 `predictions` 清單的物件。以下為格式示意，機率與品種並非實際模型執行結果：

```json
{
  "predictions": [
    {
      "row_index": 0,
      "sepal_length": 5.1,
      "sepal_width": 3.5,
      "petal_length": 1.4,
      "petal_width": 0.2,
      "predicted_species": "setosa",
      "confidence": 0.98,
      "probabilities": {
        "setosa": 0.98,
        "versicolor": 0.019,
        "virginica": 0.001
      }
    }
  ]
}
```

| Field | Description |
|---|---|
| `row_index` | 樣本在輸入資料中的零起始位置 |
| Four feature columns | 原始花萼與花瓣長寬 |
| `predicted_species` | 預測機率最高的品種 |
| `confidence` | 該筆樣本的最大類別預測機率 |
| `probabilities` | 各品種的預測機率 |

後端回傳的機率已四捨五入至小數點後四位，因此加總可能與 1 略有差異。

### Error Handling

| Condition | Frontend behavior |
|---|---|
| HTTP 200，含非空預測清單 | 顯示成功訊息、表格與圖表 |
| HTTP 200，`predictions` 為空清單 | 顯示警告 |
| HTTP 422 | 顯示 `HTTP 422: <detail>` |
| 其他非 200 狀態 | 顯示 HTTP 狀態碼及錯誤內容 |
| 網路錯誤或請求逾時 | 顯示 requests 例外訊息 |
| 預測回應 JSON 解析失敗 | 顯示 JSON 格式錯誤 |
| `predictions` 缺少或不是清單 | 顯示回應格式錯誤 |
| 預測項目不是字典或缺必要欄位 | 顯示必要欄位錯誤 |

## 預測結果與視覺化

### Summary Metrics

| Metric | Definition |
|---|---|
| 預測筆數 | 回傳的預測資料列數 $n$ |
| 平均信心分數 | 所有樣本最大預測機率的平均值（百分比顯示） |
| 最多預測品種 | 預測品種的眾數；若有多個眾數，取 pandas `mode()` 回傳的第一個 |

平均信心分數定義為：

$$
\overline{c}=\frac{1}{n}\sum_{i=1}^{n}c_i,\qquad
c_i=\max_{k\in\{1,2,3\}}\widehat{p}_{ik}.
$$

實際前端使用後端回傳的 `confidence` 欄位計算平均值，pandas 預設忽略缺失值；若欄位不存在或全為缺失值則顯示 `N/A`。**信心分數不是分類準確率（Accuracy）**，亦不代表預測必然正確。

### Prediction Table

使用 `st.dataframe()` 呈現原始特徵、預測品種、信心分數及展開後的各品種機率。以下為格式示意：

| row_index | predicted_species | confidence | prob_setosa | prob_versicolor | prob_virginica |
|---:|---|---:|---:|---:|---:|
| 0 | setosa | 0.980 | 0.980 | 0.019 | 0.001 |

實際表格也包含四個原始特徵欄位。

### CSV Export

點擊「下載預測結果 CSV」取得 `iris_predictions.csv`，包含目前表格的原始特徵、預測品種、信心分數與各類別機率。檔案使用 UTF-8 BOM 編碼，保留 `row_index`，不另加 pandas index。下載後結果仍保存在目前 session。

### Bar Chart — Predicted Species Counts

使用 `value_counts()` 統計每個預測品種的樣本數，並以 `px.bar()` 繪製長條圖，顯示各品種的預測分布。此圖反映預測結果，而非真實品種分布。

### Scatter Plot — Petal Length vs. Petal Width

使用 `px.scatter()` 繪製花瓣長度與花瓣寬度的散佈圖，並依預測品種著色。使用者可透過 hover 查看樣本索引、花萼長寬及信心分數。此圖是原始特徵的二維呈現，不是完整四維分類模型的決策邊界。

### Species Color Mapping

| Species | Color | Hex code |
|---|---|---|
| setosa | Blue | `#2E86AB` |
| versicolor | Orange | `#F18F01` |
| virginica | Red | `#C73E1D` |

## Docker 建置與執行

### Dockerfile Configuration

| Instruction | Purpose |
|---|---|
| `FROM python:3.11-slim` | 提供精簡 Python 3.11 執行環境 |
| `WORKDIR /app` | 設定容器工作目錄 |
| `PYTHONDONTWRITEBYTECODE=1` | 不寫入 Python bytecode 快取 |
| `PYTHONUNBUFFERED=1` | 即時輸出 Python 日誌 |
| `STREAMLIT_SERVER_HEADLESS=true` | 以無桌面互動模式執行 Streamlit |
| `BACKEND_URL=http://backend:8000` | 設定預設後端網址，可於執行時覆寫 |
| `COPY requirements.txt ./` | 複製相依套件清單 |
| `RUN pip install --no-cache-dir -r requirements.txt` | 安裝前端相依套件 |
| `COPY app.py frontend_utils.py ./` | 複製 UI 及獨立工具模組 |
| `EXPOSE 8501` | 宣告前端使用的連接埠 |
| `CMD` | 預設啟動 Streamlit，監聽 `0.0.0.0:8501` |

### Build the Image

在 Frontend Repository 根目錄執行：

```bash
docker build -t iris-frontend:v1.0.0 .
```

此處沿用原 README 的 Image tag，並不代表已發布至 Docker Hub。

### Option A: Backend Running on Host (Docker Desktop)

若 FastAPI 已在 Mac 或 Windows 主機的 8000 port 啟動，可執行：

```bash
docker run --rm --name iris-frontend \
    -p 8501:8501 \
    -e BACKEND_URL=http://host.docker.internal:8000 \
    iris-frontend:v1.0.0
```

Linux Docker Engine 若未提供此主機名稱，可能需要額外加上 `--add-host=host.docker.internal:host-gateway`，並確認主機後端的監聽位址及防火牆設定。

### Option B: Frontend and Backend on the Same Docker Network

假設 Backend Image `iris-backend:0.2.0` 已依後端 README 完成建置，且包含預訓練模型 JSON：

```bash
docker network create iris-network

docker run -d --name backend --network iris-network \
    --entrypoint uvicorn iris-backend:0.2.0 \
    example.api:app --host 0.0.0.0 --port 8000

docker run --rm --name iris-frontend --network iris-network \
    -p 8501:8501 \
    -e BACKEND_URL=http://backend:8000 \
    iris-frontend:v1.0.0
```

在瀏覽器開啟 [http://localhost:8501](http://localhost:8501)。後端容器使用名稱 `backend`，可透過共用 Docker 網路被前端解析；此情境不必將後端 port 發布至主機。若後端尚未就緒，可稍後點擊「重新檢查連線」。

結束前端後，可清除本範例建立的後端容器及網路：

```bash
docker stop backend
docker rm backend
docker network rm iris-network
```

### Option C: Docker Compose Integration

若 Backend Repository 的 `compose.yaml` 已設定前後端服務，請在包含該 Compose 檔案的目錄執行：

```bash
docker compose up --build
```

依後端文件所述，前端透過 `BACKEND_URL=http://backend:8000` 連線，並等待後端健康檢查成功。Compose 的實際 build context、Image 名稱與 port mapping 以該檔案為準。

```bash
docker compose ps
docker compose logs -f frontend
docker compose down
```

## 測試與持續整合

### Local Unit Tests

在前端儲存庫根目錄、已啟用的虛擬環境中執行：

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

測試檔案為 `tests/test_frontend_utils.py`。目前八個測試函式（其中一個參數化為兩個 HTTP 狀態），共九個測試案例：

| Test | Verification |
|---|---|
| `test_sample_csv` | 範例 CSV 為 3 × 4，且欄位名稱正確 |
| `test_flatten_predictions` | 預測品種與展開後的機率欄位正確 |
| `test_export_roundtrip` | CSV 匯出後重新讀取，DataFrame 與原結果一致 |
| `test_api_contract` | URL 尾端斜線處理、multipart 欄位、檔名、內容及 30 秒 timeout |
| `test_api_errors` | HTTP 422 與 500 均拋出含狀態碼及 detail 的 ValueError |
| `test_invalid_json` | HTTP 200 但 JSON 解析失敗時拋出 ValueError |
| `test_connection_failure` | requests.ConnectionError 可傳遞至呼叫端 |
| `test_missing_predictions` | HTTP 200 但缺少 predictions 時拋出 ValueError |

HTTP 測試使用 `unittest.mock.patch` 替換 `frontend_utils.requests.post`，不需要啟動後端，也不會發出真實 HTTP 請求。這些測試不是完整的前後端 end-to-end 測試；目前未直接測試 Streamlit UI、session state、健康檢查或每一種回應欄位異常。

### GitHub Actions CI

`.github/workflows/frontend-ci.yml` 在 push 與 pull request 時觸發，使用 `ubuntu-latest` 與 Python 3.11，透過 `actions/checkout@v4` 及 `actions/setup-python@v5` 設定環境，安裝 `requirements-dev.txt` 後執行 `python -m pytest -v`。

```mermaid
flowchart LR
    A["Push or PR"] --> B["Python 3.11"]
    B --> C["Install dependencies"]
    C --> D["Run pytest"]
    D --> E["CI result"]
```

目前 CI 設定僅執行 pytest，未設定 lint、coverage 門檻、Docker build 或實際後端整合測試。可在 GitHub Actions 頁面查看各次執行結果。

## 功能驗證與疑難排解

### Manual Verification

| Test case | Expected behavior |
|---|---|
| 開啟前端且後端正常 | 側邊欄顯示連線正常 |
| 未上傳 CSV | 開始預測按鈕停用 |
| 上傳有效 CSV 並開始預測 | 顯示預測筆數、信心分數、表格及兩張圖 |
| 上傳缺少必要欄位或含非數值的 CSV | 後端回傳 HTTP 422 時，前端顯示狀態碼與錯誤內容 |
| 後端停止或網址設定錯誤 | 顯示連線錯誤 |
| 後端回傳空預測清單 | 顯示警告 |
| 下載範例 CSV | 取得 3 筆、4 欄資料 |
| 下載結果 CSV | 檔案內容與畫面表格一致 |
| 同檔案下重新整理 Streamlit 元件 | 同一 session 保留結果 |
| 更換檔名、內容或移除檔案 | 清除舊結果 |
| 重新預測失敗 | 顯示錯誤，不保留舊結果 |

### Container Status and Logs

```bash
docker ps
docker ps -a
docker logs iris-frontend
```

`docker ps` 的 `Up` 代表容器正在執行，不代表後端連線或分類功能已通過驗證。使用 `--rm` 啟動的容器停止後會被移除，無法再使用該容器名稱查閱日誌。

### Common Issues

| Issue | Possible cause and solution |
|---|---|
| 無法開啟 `localhost:8501` | 確認 Streamlit 已啟動，Docker 有設定 `-p 8501:8501` |
| 無法解析 `backend` | 確認前後端位於相同 Docker 網路；本機執行時改用實際後端位址 |
| Connection refused | 確認後端服務已啟動、port 正確且可從前端環境存取 |
| 健康檢查正常但預測失敗 | 檢查 CSV 格式、後端日誌及預訓練模型 JSON 是否存在 |
| HTTP 422 | 依錯誤內容修正欄位名稱、缺失值或其他無效數值 |
| 預測請求逾時 | 檢查網路與後端處理時間；目前請求逾時設定為 30 秒 |
| Port 8501 已被占用 | 改用其他主機 port，例如 `-p 8502:8501`，並開啟 `localhost:8502` |

## 可重現性與限制

### Reproducibility and Maintainability

- **Separation of concerns：** 前端與模型運算分離，能獨立維護 UI 及後端模型。
- **Configurable connectivity：** 透過 `BACKEND_URL` 支援本機、容器網路及遠端服務。
- **Consistent API contract：** 使用固定 CSV 欄位、HTTP endpoint 與預測結果格式。
- **Consistent model inference：** 前端使用後端的預訓練模型，不自行建立或修改模型參數。
- **Testability：** 獨立工具模組及 mock HTTP 測試可在無後端環境驗證主要資料交換邏輯。
- **Continuous integration：** push 與 pull request 自動執行 pytest。
- **Session consistency：** 依檔名與內容雜湊清除過時結果。
- **Containerization：** Dockerfile 統一 Python 基底環境與啟動方式；若需更嚴格的環境重現性，應進一步固定套件版本與基底 Image digest。

### Current Limitations

- 前端必須依賴可存取且符合預期回應格式的後端 API，無法離線進行預測。
- 支援 CSV 上傳、批次預測及結果下載，尚未實作單筆表單輸入或模型切換。
- 預測結果僅保存在目前 Streamlit session，並非永久儲存。
- 回應驗證包含 JSON 結構及必要欄位，但尚未完整驗證各欄位型態、機率合法性或資料值。
- 自動化測試尚未涵蓋完整 UI 與真實後端整合，需另行人工驗證。
- 平均信心分數不是模型準確率；前端未實作基於真實標籤的模型評估。
- 目前提供的程式碼未包含認證或授權機制；若對外公開部署，需另外評估安全、上傳限制及資料保護。

## References

- [pytest Documentation](https://docs.pytest.org/)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Plotly Python Documentation](https://plotly.com/python/)
- [pandas Documentation](https://pandas.pydata.org/docs/)
- [Requests Documentation](https://requests.readthedocs.io/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Docker Documentation](https://docs.docker.com/)
