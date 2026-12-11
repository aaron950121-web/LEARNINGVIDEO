# 逐步學習 v0.1
可在專案資料夾的 PowerShell 執行 `powershell -ExecutionPolicy Bypass -File .\start.ps1`，自動安裝相依套件並啟動前後端。關閉時按 Ctrl+C；後端會一併停止。

金鑰只需填入自己電腦的 `backend/.env`，不要貼到聊天或上傳分享。沒有金鑰仍可使用示範模式。

Windows / VS Code：開啟本資料夾，建立兩個 PowerShell 終端機。

後端：
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```
前端（另一個終端機，從專案根目錄開始）：
```powershell
cd frontend
npm install
npm run dev
```
瀏覽 http://localhost:5173 。需 Python 3.10+、Node.js 20+。

## 真實 YouTube 資料
在 Google Cloud Console 啟用 YouTube Data API v3，建立受限 API key，填入 backend/.env 的 YOUTUBE_API_KEY= 後重啟後端。不要提交 .env。未設定時使用七部既有示範影片。真實模式使用 search.list 與 videos.list、nextPageToken；分類基於標題及描述的規則估計，語言是搜尋偏好而非嚴格保證。影片可否嵌入仍依 YouTube 限制。API 配額耗盡會顯示錯誤。

## 已知限制
單一使用者本地 SQLite 原型，無登入、無真正協同過濾或 LLM 分析。首頁目前預設第一個興趣領域，可切換其他領域或搜尋任意主題；難度回饋已儲存但尚未用於排序。完成為手動標記，累積時間為影片長度而非實際觀看時間。API 分頁排序限已載入影片。建議後續加入多領域混合推薦、快取、使用者驗證與正式部署。不要公開部署目前無驗證的 profile API。
