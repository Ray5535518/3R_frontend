# Iris Classification Prediction System — Frontend

**3R Final Project | Streamlit Web Application**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Visualization-Plotly-3F4F75?logo=plotly&logoColor=white)
![Docker](https://img.shields.io/badge/Deployment-Docker-2496ED?logo=docker&logoColor=white)

本專案為 3R 課程 Final Project 的前端儲存庫，使用 Streamlit 建立鳶尾花（Iris）分類預測系統的互動式網頁介面。使用者可上傳 CSV 檔案，透過 HTTP API 將資料送至 FastAPI 後端，並以摘要指標、表格及互動式圖表呈現預測結果。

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
- [功能驗證與疑難排解](#功能驗證與疑難排解)
- [可重現性與限制](#可重現性與限制)

## 主要功能

- **Backend Health Check：** 顯示後端 API 位址與即時查詢的連線狀態，支援手動重新檢查。
- **CSV File Upload：** 上傳包含四個鳶尾花數值特徵的 CSV 檔案。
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
    A[User] --> B[Streamlit UI]
    B --> C[Upload CSV]
    B --> D[GET /health]
    C --> E[POST /predict]
    D --> F[FastAPI backend]
    E --> F
    F --> G[Validate features]
    G --> H[Pretrained model]
    H --> I[JSON predictions]
    I --> J[Results DataFrame]
    J --> K[Summary and table]
    J --> L[Plotly charts]
    F --> M[Health status]
    M --> B
```

前端在 Python 程序中使用 `requests` 發送 HTTP 請求。瀏覽器與 Streamlit 服務互動，不需直接連線至後端 API。後端使用已儲存的 StandardScaler 與 Logistic Regression 模型參數進行推論；前端不重新訓練模型，也不需要自行載入模型 JSON。

| Component | Responsibility |
|---|---|
| Streamlit | 網頁介面、檔案上傳、操作按鈕與結果呈現 |
| requests | HTTP 請求、CSV multipart 上傳與回應處理 |
| pandas | 將預測結果轉換為 DataFrame |
| Plotly Express | 互動式長條圖與散佈圖 |
| FastAPI backend | 資料驗證、模型推論及 JSON 回應（獨立儲存庫） |

## 專案結構

以下列出目前提供或由 Dockerfile 引用的主要檔案：

```text
.
├── app.py             # Streamlit 介面、API 通訊與結果視覺化
├── requirements.txt   # Python 相依套件
├── Dockerfile         # 前端容器建置與啟動設定
└── README.md          # 專案文件與使用說明
```

## 核心函式說明

所有前端核心函式均位於 `app.py`。

| Function | Description |
|---|---|
| `check_backend_health(backend_url)` | 呼叫健康檢查 API，回傳連線狀態與訊息 |
| `extract_error_detail(response)` | 從 API 回應擷取可讀的錯誤內容 |
| `build_results_dataframe(predictions)` | 將巢狀 JSON 預測資料整理為表格 |
| `render_sidebar(backend_url)` | 顯示後端狀態、重新檢查按鈕及 CSV 欄位規格 |
| `render_visualizations(results_df)` | 呈現摘要指標、完整結果及互動式圖表 |
| `main()` | 初始化頁面並控制上傳、預測及結果呈現流程 |

### 1. `check_backend_health(backend_url)`

**Signature**

```python
def check_backend_health(backend_url: str) -> tuple[bool, str]:
```

向 `${backend_url}/health` 發送 GET 請求，逾時設定為 5 秒。

- HTTP 200 且可正常解析預期的 JSON 物件：回傳 `(True, message)`，訊息包含 `status`（若未提供則預設為 `ok`）。
- 非 HTTP 200：回傳 `(False, message)`，顯示 HTTP 狀態碼。
- 請求失敗或 JSON 解析失敗：回傳錯誤訊息。

目前判斷成功的主要依據是 HTTP 200 與 JSON 解析，而非嚴格驗證 `status == "ok"`。健康檢查成功亦不代表模型推論必然成功。

### 2. `extract_error_detail(response)`

```python
def extract_error_detail(response: requests.Response) -> str:
```

優先擷取 JSON 物件中的 `detail` 欄位；若無法取得，則使用原始回應文字，最後以 HTTP 狀態碼作為替代訊息。此函式用於 HTTP 422 與其他非成功回應，讓使用者理解錯誤原因。

### 3. `build_results_dataframe(predictions)`

```python
def build_results_dataframe(predictions: list[dict[str, Any]]) -> pd.DataFrame:
```

將後端的預測結果清單轉換為 pandas DataFrame，每筆預測對應一列。保留 `row_index`、四個輸入特徵、`predicted_species` 與 `confidence`，並將巢狀 `probabilities` 字典展開為 `prob_setosa`、`prob_versicolor`、`prob_virginica` 等欄位（實際欄位依後端回傳的類別而定）。

此函式負責資料格式轉換，不執行模型推論或重新計算機率。

### 4. `render_sidebar(backend_url)`

```python
def render_sidebar(backend_url: str) -> None:
```

建立 Streamlit 側邊欄，顯示目前的 `BACKEND_URL`、健康檢查結果及四個必要特徵欄位。使用者點擊「重新檢查連線」時，透過 `st.rerun()` 重新執行頁面。健康檢查也會隨頁面執行而觸發，並非背景持續監控。

### 5. `render_visualizations(results_df)`

```python
def render_visualizations(results_df: pd.DataFrame) -> None:
```

根據整理後的 DataFrame 建立三項摘要指標、完整預測表格及兩張 Plotly 圖表。圖表以 `predicted_species` 區分類別，散佈圖的 hover 資訊包含樣本索引、花萼長寬及信心分數。此函式預期收到符合後端資料格式的非空結果。

### 6. `main()`

```python
def main() -> None:
```

前端的主要入口函式，設定寬版頁面、呼叫側邊欄、建立 CSV 上傳元件及預測按鈕。未上傳檔案時，預測按鈕停用；點擊後，使用 multipart/form-data 向後端發送 CSV，等待最多設定的 30 秒請求逾時，並依回應狀態顯示結果或錯誤訊息。

```mermaid
---
config:
  htmlLabels: false
  flowchart:
    wrappingWidth: 200
---
flowchart TD
    A[Upload CSV] --> B[Start prediction]
    B --> C[POST /predict]
    C --> D{HTTP status}
    D -->|200| E[Read predictions]
    D -->|422| F[Validation error]
    D -->|Other| G[Backend error]
    E --> H{Nonempty results?}
    H -->|Yes| I[Build DataFrame]
    H -->|No| J[Show warning]
    I --> K[Render results]
    C -.-> L[Connection error]
    E -.-> M[JSON parse error]
```

## 環境需求與安裝

### Prerequisites

- Python 3.11（與 Dockerfile 使用的版本一致；本地最低支援版本未另行確認）。
- pip。
- 可連線的 Iris Classification FastAPI 後端。
- Docker（僅容器化執行時需要）。

### Dependencies

| Package | Purpose |
|---|---|
| `streamlit` | 互動式 Web UI |
| `pandas` | 表格與資料整理 |
| `plotly` | 互動式圖表（Plotly Express） |
| `requests` | HTTP API 通訊 |

實際安裝版本與其他相依套件以儲存庫的 `requirements.txt` 為準。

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

瀏覽 [http://localhost:8501](http://localhost:8501)，確認側邊欄顯示後端連線正常，選擇 CSV 檔案並點擊「開始預測」。若後端不在本機，請將 `BACKEND_URL` 改為實際服務位址。

## CSV 輸入格式

CSV 必須包含以下四個數值特徵欄位（單位為公分）：

| Column | Description | Type |
|---|---|---|
| `sepal_length` | 花萼長度 | Numeric |
| `sepal_width` | 花萼寬度 | Numeric |
| `petal_length` | 花瓣長度 | Numeric |
| `petal_width` | 花瓣寬度 | Numeric |

### Example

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
response = requests.post(
    f"{BACKEND_URL}/predict",
    files={"file": (uploaded_file.name, uploaded_file.getvalue(), "text/csv")},
    timeout=PREDICT_TIMEOUT_SECONDS,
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
| HTTP 200，無預測結果 | 顯示警告 |
| HTTP 422 | 顯示資料驗證失敗及後端錯誤內容 |
| 其他非 200 狀態 | 顯示 HTTP 狀態碼及錯誤內容 |
| 網路錯誤或請求逾時 | 提示檢查後端服務及網路設定 |
| 預測回應 JSON 解析失敗 | 顯示 JSON 格式錯誤 |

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
| `COPY app.py ./` | 複製前端程式碼 |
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

## 功能驗證與疑難排解

### Manual Verification

| Test case | Expected behavior |
|---|---|
| 開啟前端且後端正常 | 側邊欄顯示連線正常 |
| 未上傳 CSV | 開始預測按鈕停用 |
| 上傳有效 CSV 並開始預測 | 顯示預測筆數、信心分數、表格及兩張圖 |
| 上傳缺少必要欄位或含非數值的 CSV | 後端回傳 HTTP 422 時，前端顯示驗證失敗 |
| 後端停止或網址設定錯誤 | 顯示連線錯誤 |
| 後端回傳空預測清單 | 顯示警告 |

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
- **Containerization：** Dockerfile 統一 Python 基底環境與啟動方式；若需更嚴格的環境重現性，應進一步固定套件版本與基底 Image digest。

### Current Limitations

- 前端必須依賴可存取且符合預期回應格式的後端 API，無法離線進行預測。
- 目前只提供 CSV 上傳及批次預測，未實作單筆表單輸入、結果下載或模型切換。
- 目前沒有使用 `st.session_state` 保存預測結果；頁面重新執行後，結果可能需要重新產生。
- 前端假設成功回應符合預期 JSON schema，尚未完整驗證所有回應型態與必要欄位。
- 平均信心分數不是模型準確率；前端未實作基於真實標籤的模型評估。
- 目前提供的程式碼未包含認證或授權機制；若對外公開部署，需另外評估安全、上傳限制及資料保護。

## References

- [Streamlit Documentation](https://docs.streamlit.io/)
- [Plotly Python Documentation](https://plotly.com/python/)
- [pandas Documentation](https://pandas.pydata.org/docs/)
- [Requests Documentation](https://requests.readthedocs.io/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Docker Documentation](https://docs.docker.com/)
