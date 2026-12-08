# USB 隨身 Agent

放在隨身碟上、插上 Windows 電腦就能用的本地 AI 檔案整理助理。
模型在本機執行，不需要網路、不需要 API key。

## 完整操作流程

從零開始的安裝、啟動、日常使用與常見問題，請看 **[Operation.md](Operation.md)**。內有兩個方案：

- **方案一：USB 隨身版**（llama.cpp，插上 Windows 電腦就能用）
- **方案二：電腦本機版**（Ollama，直接裝在自己的電腦上）

## 目前版本：v0.6.1

- 本地模型（llama.cpp + Qwen 4B GGUF），免安裝
- 檔案整理：列出、讀取、建立資料夾、移動／改名、移到回收區
- 每個動作都先提案、確認後才執行
- `/undo` 復原上一批操作（移動、回收、寫入檔案都能復原）
- 寫程式／改檔案：`write_file`、`edit_file`；寫入前顯示差異並逐項確認，原檔自動備份到 `_backup\`，`.py`／`.json` 會做語法檢查
- 連續對話（同一次執行內有記憶）
- 長期記憶：`remember`／`/remember` 把偏好記在 `data\memory.json`，下次啟動還在；**預設不會送到雲端**；`search_notes` 能搜尋先前存的筆記
- 上網查資料：搜尋（ddgs）、讀網頁、存成 Markdown 筆記
- 雲端備援：預設只用本地；需要你同意才會把對話送到雲端（Groq），並顯示每次回答用了哪個模型
- 執行程式：`run_command` 能執行 Python（`python 檔名.py`、`python -m unittest`）；放入 w64devkit 後也能編譯並執行 C/C++。每次執行都要你確認，有逾時、輸出上限，子程式拿不到你的 API key
- 寫入防護：寫入一律逐項確認（不接受「全部同意」）；agent 無法修改自己的程式、`start.bat`、備份與復原紀錄；`/undo` 不會蓋掉你寫入後自己改過的內容
- 網路安全防護：網路內容只當資料；禁止連到本機與內網；讀過網路內容後，檔案操作一律逐項確認

## USB 結構

```
E:\
├─ start.bat           啟動檔（雙擊）
├─ my-agent\           程式碼（本 repo 管理的部分）
│  ├─ launcher.py      啟動模型、等待就緒、執行 Agent
│  ├─ local_agent.py   Agent 核心
│  ├─ providers.py     模型來源、雲端同意、API key 處理
│  ├─ memory.py        長期記憶
│  ├─ runner.py        受限的指令執行（Python、C/C++）
│  └─ web_tools.py     搜尋、抓網頁、HTML 轉文字
├─ runtime\
│  ├─ llama\           llama.cpp（llama-server.exe）
│  ├─ cc\            （選用）C/C++ 編譯器 w64devkit
│  └─ python\          嵌入式 Python（已安裝 openai 套件）
├─ models\model.gguf   本地模型
├─ notes\              筆記（save_note 存放處，不在版本控制內）
├─ data\               設定、API key 與長期記憶 memory.json（agent 無法讀取，不在版本控制內）
└─ workspace\          預設的整理資料夾
```

`runtime\`、`models\`、`workspace\`、`notes\`、`data\` 不在版本控制內（見 `.gitignore`）。

## 使用方式

1. 插上 USB，雙擊 `start.bat`（也可以把要整理的資料夾拖到 `start.bat` 上）
2. 等模型載入（從 USB 第一次載入約 1～2 分鐘）
3. 選擇要整理的資料夾，直接按 Enter 使用 `workspace`
4. 輸入任務，例如：`列出所有檔案，建議怎麼分類`

指令：`/help` 說明、`/model` 查看或切換模型、`/key` 輸入雲端 key、`/reset` 清除記憶、`/undo` 復原上次整理、`/quit` 離開。

## 安裝搜尋套件（v0.3 起，只需一次）

```
E:\runtime\python\python.exe -m pip install ddgs
```

## 雲端模型（選用）

預設只用本地模型。要啟用雲端備援，到 Groq 取得 API key，再用下列**任一種**方式提供：

1. 啟動後輸入 `/key` 貼上（不會顯示，只存在這次執行的記憶體，最安全）
2. 環境變數 `GROQ_API_KEY`
3. 檔案 `E:\data\keys.env`，內容一行：`GROQ_API_KEY=你的key`（明碼存放，隨身碟遺失就等於 key 外洩；建議放進 VeraCrypt 加密區）

使用規則：

- 本地失敗時，會先問你要不要改用雲端；`/model cloud` 可主動切到雲端（會提醒你哪些內容會被送出）
- 每次回答後會顯示 `[使用模型]`，可以確認資料有沒有離開電腦
- agent 本身無法讀取 `data\` 資料夾，key 不會出現在對話裡

### 改用其他雲端供應商

不一定要用 Groq。任何支援 OpenAI 相容格式的服務都能接，在 `E:\data\keys.env` 寫入（範例，網址與模型名稱請以該服務的文件為準）：

```
AGENT_CLOUD=custom
AGENT_CLOUD_URL=https://服務的網址/v1
AGENT_CLOUD_MODEL=模型名稱
AGENT_CLOUD_KEY=你的key
```

網址必須是 https。也可以不寫 `AGENT_CLOUD_KEY`，啟動後用 `/key` 輸入。想完全停用雲端，寫 `AGENT_CLOUD=off`。

## 長期記憶與筆記搜尋（v0.6）

| 想做的事 | 做法 |
|---|---|
| 讓 agent 記住 | 對話中說「記住：…」，agent 提案、你按 `y` 才寫入 |
| 自己直接加 | `/remember 內容`（不經過模型） |
| 查看／刪除 | `/memory`、`/forget 編號`、`/forget all` |
| 雲端模型是否看得到記憶 | `/memory cloud on|off`，**預設 off** |
| 找之前存的筆記 | 「我之前查過 pathlib，幫我從筆記找」（`search_notes`，關鍵字比對） |

- 每筆最多 200 字、最多 100 筆；每次最多帶入約 1500 字，記憶多時依相關程度挑選
- 含密碼、金鑰、身分證字號、信用卡號格式的內容會被擋下（盡力而為，不保證擋得住所有敏感資訊）
- 模型提議的記憶一定要你確認；讀過網路內容或筆記後，模型不能寫入記憶（先 `/reset`，或自己用 `/remember`）
- 筆記內容來自網路資料，讀取後視同網路內容：之後的檔案操作逐項確認、不能執行指令
- 記憶只當參考資料，不能改變安全規則；確認機制寫在程式裡，不靠模型聽話
- `memory.json` 和 `keys.env` 即使被搬到別的位置，agent 的檔案工具也讀不到、改不了

## 執行程式與 C/C++（v0.5.2）

**Python（不需額外設定）**：`python 檔名.py [參數]`、`python -m unittest [參數]`。

**C/C++（選用）**：把可攜版 GCC（w64devkit）解壓到 `runtime\cc`，使 `runtime\cc\bin\g++.exe` 存在，啟動時會顯示「C/C++：已找到編譯器」。之後可以 `g++ main.cpp -o main.exe` 編譯，再用 `main.exe` 執行。

安全規則（這**不是沙盒**，程式一旦執行，能存取你帳號能存取的檔案與網路）：

- 不經過 shell：沒有 `&&`、管線、重新導向；指令只能是固定格式，路徑不能有空白或引號
- 每次執行都要你確認，畫面會顯示完整指令與程式碼風險提醒（網路、刪檔、執行其他程式等）
- 只能執行工作資料夾內的檔案；agent 自己的程式、備份、回收區都不能執行
- C/C++ 只能用固定的編譯參數；**只能執行這個 agent 自己編譯出的 .exe**，編譯後被改動過就拒絕執行
- 逾時預設 30 秒（最多 120 秒），輸出過多會被終止；程式不能要求鍵盤輸入
- 子程式拿不到環境變數（API key 等），輸出中的已知 key 會被遮成 `***`
- 讀過網路內容後禁止執行指令，需先 `/reset`
- 每次執行都記錄在工作資料夾的 `_agent_runs.jsonl`

## 環境變數（選用）

以下設定除了環境變數，雲端相關的（`AGENT_CLOUD*`）也可以寫在 `data\keys.env`。

| 名稱 | 用途 |
|---|---|
| `AGENT_CTX` | 模型上下文長度，預設 16384（記憶體不足可改 8192） |
| `AGENT_REGION` | 搜尋地區，例如 `tw-tzh`；不設就用套件預設 |
| `AGENT_NOTES_DIR` | 筆記資料夾，預設是 USB 根目錄下的 `notes\` |
| `AGENT_CC_DIR` | C/C++ 編譯器的 `bin` 資料夾，預設找 `runtime\cc\bin` |
| `AGENT_MEMORY_FILE` | 長期記憶檔位置，預設 `data\memory.json` |
| `AGENT_SERVER_ARGS` | 傳給 llama-server 的額外參數 |
| `LOCAL_MODEL` | 本地模型名稱 |
| `GROQ_API_KEY` | Groq 的 API key（也可用 `/key` 或 `data\keys.env`） |
| `AGENT_CLOUD` | `groq`（預設）、`custom`、`off`（完全停用雲端） |
| `AGENT_CLOUD_MODEL` | 覆寫雲端模型名稱，預設 `openai/gpt-oss-120b` |
| `AGENT_CLOUD_URL` / `AGENT_CLOUD_KEY_NAME` | `custom` 時使用，網址必須是 https，且支援 OpenAI 相容格式 |
| `AGENT_KEY_FILE` | key 檔案位置，預設 `data\keys.env` |

## 更新程式

```
cd E:\
git pull
```

## 版本紀錄

- **v0.6.1**：修正直接關掉視窗後模型伺服器（`llama-server.exe`）留在背景、USB 無法退出的問題（Windows Job Object）；啟動時自動清掉上次沒關乾淨的伺服器

- **v0.6.0**：長期記憶（`remember`、`/remember`、`/memory`、`/forget`）、記憶預設不送雲端（`/memory cloud on|off`）、`search_notes` 筆記搜尋、記憶與 key 檔受保護、回答下方顯示帶入了幾筆記憶

- **v0.5.2**：`run_command`：執行 Python（含 unittest）與 C/C++（編譯器為選用）；固定格式指令、逐次確認、逾時與輸出上限、環境變數過濾、輸出遮蔽 key、只能執行自己編譯的 .exe、風險掃描提醒、執行紀錄（內含 v0.5.1 的 Python 執行）

- **v0.5.0**：`write_file`、`edit_file`、差異預覽、自動備份、寫入可 `/undo`、`read_file` 支援 offset、agent 自我保護

- **v0.4.1**：雲端相關設定（`AGENT_CLOUD`、`AGENT_CLOUD_URL`、`AGENT_CLOUD_MODEL`、`AGENT_CLOUD_KEY_NAME`）也可以寫在 `data\keys.env`，不必設環境變數

- **v0.4.0**：雲端備援與模型切換（`/model`、`/key`）、雲端使用需經同意、顯示使用的模型、`data\` 保護

- **v0.3.1**：啟動第一時間顯示版本與網路連線狀態（利用模型載入的等待時間檢查）

- **v0.3.0**：web_search、fetch_page、save_note；網路內容安全防護；上下文預設改為 16384

- **v0.2.0**：USB 版啟動器、繁體中文介面、選擇資料夾、連續對話、移動／回收／復原
- **v0.1.0**：本地模型加讀檔工具的最小原型

## 規劃中

