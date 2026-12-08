# USB 隨身 Agent 完整操作流程（Operation）

這份文件教你把 agent 裝起來、啟動、日常使用，以及遇到問題怎麼辦。提供**兩個方案**，依你的情況二選一：

| | 方案一：USB 隨身版 | 方案二：電腦本機版 |
|---|---|---|
| 適合 | 想帶著走，插到不同的 Windows 電腦就能用 | 固定在自己的電腦上用 |
| 電腦上要裝什麼 | 不用（Git 只在準備 USB 時用一次） | Git、Python、Ollama |
| 模型引擎 | llama.cpp（放在 USB 裡） | Ollama |
| 啟動方式 | 雙擊 `start.bat` | 在終端機執行 `python my-agent\local_agent.py` |
| 載入模型 | 受 USB 速度影響，第一次約 1～2 分鐘 | 通常很快 |
| 作業系統 | Windows | Windows 為主；Mac／Linux 理論上可行，**未實測** |
| 筆記與設定放哪 | USB 根目錄的 `notes\`、`data\` | 下載下來的專案資料夾裡的 `notes\`、`data\` |

> 想要「可攜」又想要速度？方案一的做法可以原封不動搬到電腦硬碟上（把磁碟機代號換成資料夾路徑），`start.bat` 照樣能用，載入模型會快很多。

**閱讀提示**

- 指令都是在 **PowerShell** 輸入（提示字元像 `PS E:\>`）。
- 文中的 `E:\` 是範例，請換成你實際的磁碟機或資料夾路徑。
- 本文件適用 v0.5.x。每個版本的功能請看 [README.md](README.md)。

---

## 一、先搞清楚：GitHub 上有什麼，沒有什麼

| 在 GitHub 上（用 git 抓） | 不在 GitHub 上（要自己準備） |
|---|---|
| `start.bat` 啟動檔 | 模型檔（約 2.5GB） |
| `my-agent\` 全部程式碼 | llama.cpp 或 Ollama（模型引擎） |
| `README.md`、`Operation.md` | 嵌入式 Python（方案一）或系統 Python（方案二） |
|  | `workspace\`、`notes\`、`data\` 你自己的資料與 API key |

模型、執行環境、API key 和筆記**刻意不放 GitHub**：檔案太大，也避免 key 外洩。

---

# 方案一：USB 隨身版

最後 USB 的樣子：

```
E:\
├─ start.bat            ← 來自 GitHub
├─ README.md            ← 來自 GitHub
├─ Operation.md         ← 來自 GitHub
├─ my-agent\            ← 來自 GitHub
│  ├─ launcher.py
│  ├─ local_agent.py
│  ├─ providers.py
│  ├─ memory.py
│  ├─ runner.py
│  └─ web_tools.py
├─ runtime\
│  ├─ llama\            llama-server.exe 等檔案
│  ├─ python\           python.exe 等檔案
│  └─ cc\               （選用）C/C++ 編譯器
├─ models\model.gguf
├─ workspace\           預設的整理資料夾
├─ notes\               筆記（存筆記時自動產生）
└─ data\               keys.env（雲端 API key，選用）與 memory.json（長期記憶，自動產生）
```

## 1-1　準備 USB

1. 確認是 **USB 3.0 以上**（看外殼或包裝），USB 2.0 載入模型會非常慢。
2. 格式化成 **exFAT**：在檔案總管對磁碟機按右鍵 → 格式化 → 檔案系統選 exFAT → 勾選快速格式化。**格式化會清除所有內容**，請先備份。
3. 確認磁碟機代號（例如 `E:`）。

## 1-2　從 GitHub 抓程式

前提：電腦已安裝 Git。

```powershell
cd E:\
git config --global --add safe.directory E:/
git init -b main
git remote add origin https://github.com/Jeremy-Xxz/usb-agent.git
git fetch --tags
git checkout -t origin/main
```

- 不用 `git clone`，是因為 USB 根目錄常有隱藏的系統資料夾，`clone` 會因為「資料夾不是空的」而失敗。
- 成功後 `E:\` 會出現 `start.bat`、`README.md`、`my-agent\` 等檔案。
- 確認版本：`git describe --tags --always`

## 1-3　建立資料夾

```powershell
mkdir runtime\llama, runtime\python, models, workspace
```

> PowerShell 的 `mkdir` 要用**逗號**分隔多個資料夾，用空格會報錯。

## 1-4　放入 llama.cpp（本地模型引擎）

1. 到 GitHub 搜尋 **ggml-org/llama.cpp**，進入 **Releases** 頁面，打開最新版。
2. 在 Assets 清單找 Windows 的 **cpu-x64** 壓縮檔（檔名大致是 `llama-bXXXX-bin-win-cpu-x64.zip`，版本號與命名可能隨時間改變）。
3. 解壓縮，把裡面**所有檔案**放進 `E:\runtime\llama\`。
4. 確認 `llama-server.exe` 直接在 `E:\runtime\llama\` 底下，**不是**在多一層子資料夾裡。

CPU 版任何 Windows 電腦都能跑。

## 1-5　放入模型

1. 到 **Hugging Face** 搜尋 `Qwen3.5-4B GGUF`（建議選 Qwen 官方或知名量化者發佈的）。
2. 在 Files 分頁找 **Q4_K_M** 的 `.gguf` 檔（約 2.5GB），下載。
3. 放進 `E:\models\`，**改名為 `model.gguf`**。

> 之後想換模型，只要換掉檔案並維持 `model.gguf` 這個名字，不需要改任何程式。選模型時盡量挑支援「工具呼叫（tools）」的，否則 agent 無法正常操作檔案。

**（建議）先單獨測試模型：**

```powershell
& E:\runtime\llama\llama-server.exe -m E:\models\model.gguf --port 8080 --jinja
```

等出現類似 `server is listening` 的訊息後，瀏覽器打開 `http://localhost:8080`，隨便問一句話，能回答就代表引擎和模型都正常。測完在 PowerShell 按 `Ctrl + C` 關閉。

## 1-6　放入嵌入式 Python 並安裝套件

1. 到 python.org 的 Downloads → Windows，選 **3.12 或 3.13**，下載 **Windows embeddable package (64-bit)** 的 zip（太新的版本，有些套件可能還沒有對應的安裝檔）。
2. 解壓縮到 `E:\runtime\python\`，確認 `python.exe` 直接在這個資料夾裡。
3. 在同一個資料夾找到 `python3xx._pth`（xx 依版本而定，例如 `python312._pth`），用記事本開啟，把 `#import site` 前面的 `#` 刪掉，存檔。**沒做這步，後面裝的套件會找不到。**
4. 下載 `get-pip.py`（網址 `https://bootstrap.pypa.io/get-pip.py`，在瀏覽器另存新檔），放進 `E:\runtime\python\`。
5. 在 PowerShell 依序執行：

```powershell
& E:\runtime\python\python.exe E:\runtime\python\get-pip.py
& E:\runtime\python\python.exe -m pip install openai ddgs
```

安裝時出現「scripts are installed in ... which is not on PATH」的警告可以忽略。

6. 驗證：

```powershell
& E:\runtime\python\python.exe -c "import openai; from ddgs import DDGS; print('OK')"
```

看到 `OK` 才算成功。

## 1-7　啟動

雙擊 `E:\start.bat`。正常的畫面像這樣：

```
==============================================
  USB 隨身 Agent  v0.x.x
==============================================
正在啟動本地模型……（從 USB 第一次載入可能需要 1～2 分鐘）
網路連線：已連線
雲端模型：groq 尚未設定 key（需要時輸入 /key；不設定就只用本地）
  載入中… 已等待 12 秒
模型已就緒（耗時 98 秒）。

要整理哪個資料夾？直接按 Enter 使用預設的 E:\workspace
資料夾路徑（可直接把資料夾拖進視窗）：
```

- 按 Enter 就是使用 `E:\workspace`；也可以把資料夾拖進視窗，或直接把資料夾拖到 `start.bat` 圖示上。
- agent **只能存取你選的那個資料夾**。
- 看到「你：」就可以輸入任務了。

---

# 方案二：電腦本機版（Ollama）

不用 USB，直接裝在電腦上。模型由 **Ollama** 負責，agent 程式用系統的 Python 執行。

## 2-1　安裝必要軟體

| 軟體 | 取得方式 | 備註 |
|---|---|---|
| Git | git-scm.com | |
| Python 3.12 或 3.13 | python.org | 安裝時**勾選 Add python.exe to PATH** |
| Ollama | ollama.com | 安裝後會在背景執行 |

確認安裝成功（版本號會不同）：

```powershell
git --version
python --version
ollama --version
```

## 2-2　從 GitHub 抓程式

挑一個放置位置（路徑建議不要有空白），例如 `D:\agent`：

```powershell
git clone https://github.com/Jeremy-Xxz/usb-agent.git D:\agent
cd D:\agent
```

## 2-3　安裝套件

```powershell
python -m pip install openai ddgs
python -c "import openai; from ddgs import DDGS; print('OK')"
```

看到 `OK` 才算成功。

## 2-4　下載模型

到 ollama.com/library 找模型，挑一個**有 tools 標籤**、約 4B 的 Qwen 系列。以 `qwen3:4b` 為例：

```powershell
ollama pull qwen3:4b
ollama list
```

> 模型名稱會隨時間更新，以 `ollama list` 顯示的名稱為準。名稱和預設不同時，執行前先設定：
>
> ```powershell
> $env:LOCAL_MODEL = "你在 ollama list 看到的名稱"
> ```

## 2-5　啟動

```powershell
cd D:\agent
python my-agent\local_agent.py D:\想整理的資料夾
```

最後的資料夾路徑可以省略，省略的話會用目前所在的資料夾。啟動後的畫面、指令和用法與方案一相同。

**（選用）做一個雙擊啟動的檔案：** 在 `D:\agent` 建立 `agent.bat`（注意：這個檔案不會被 Git 追蹤，也不在專案內），內容：

```bat
@echo off
cd /d "%~dp0"
python my-agent\local_agent.py "%~1"
pause
```

## 2-6　Mac／Linux（未實測）

`local_agent.py` 本身沒有綁定 Windows，理論上可以用。差異：指令用 `python3`、路徑用 `/`、啟動時不會有 `start.bat`。因為我沒有在這些系統上實測過，遇到問題請到 Issues 回報。

---

# 共通：日常使用

## 指令

| 指令 | 作用 |
|---|---|
| `/help` | 說明 |
| `/model` | 查看目前用哪個模型 |
| `/model cloud` / `/model local` | 切換雲端／本地 |
| `/key` | 輸入雲端 API key（只存在這次執行的記憶體） |
| `/memory` | 查看長期記憶；`/memory cloud on` / `off` 設定雲端模型是否也看得到記憶 |
| `/remember 內容` | 直接加入一筆長期記憶 |
| `/forget 編號` | 刪除一筆長期記憶（`/forget all` 全部清除） |
| `/reset` | 清除對話記憶，同時解除「已讀取網路內容」的限制 |
| `/undo` | 復原上一批移動、回收、寫入檔案的操作 |
| `/quit` | 離開（方案一會自動關閉模型） |

> 退出 USB 前，請先用 `/quit` 離開。v0.6.1 起，直接按 X 關掉視窗也會自動關閉模型，但還是建議用 `/quit`。

## 任務範例

| 想做的事 | 可以這樣說 |
|---|---|
| 整理檔案 | `列出所有檔案，建議怎麼分類`，確認後再說 `照你的建議整理` |
| 查資料 | `查一下 Python 的 pathlib 怎麼用，附上來源` |
| 存筆記 | `把剛剛查到的重點整理成筆記存起來` |
| 寫程式 | `幫我寫一個 hello.py，印出今天日期` |
| 改程式 | `把 hello.py 裡的 print 改成印兩行` |
| 長期記憶 | `記住：我習慣把截圖放進「螢幕截圖」資料夾` |
| 找舊筆記 | `我之前查過 pathlib，幫我從筆記找` |
| 執行程式 | `執行 hello.py 看結果` |
| C/C++ | `寫一個 C++ 的 hello.cpp，編譯並執行`（需要先放入編譯器，見下一節） |

## 每個動作都會先問你

移動、建立資料夾、存筆記、寫入檔案，畫面會顯示提案，輸入 `y` 才執行：

- `y`：執行
- `n`：拒絕
- `a`：本輪全部同意（**寫入檔案不接受這個選項**，每份差異都要你看過）

每次回答後會顯示 `[使用模型]`，例如 `本地 model` 或 `雲端 groq（…）`，可以確認資料有沒有離開電腦。

---

# 共通：長期記憶與筆記搜尋（v0.6 起）

agent 平常只記得「這一次對話」。**長期記憶**是存在 `data\memory.json` 的簡短條目（一句話一筆），每次對話都會帶入，讓它記得你的偏好。記憶是全域的，不分你整理的是哪個資料夾。

## 怎麼用

| 想做的事 | 做法 |
|---|---|
| 讓 agent 記住 | 對話中說「記住：…」，agent 提案，你按 `y` 才寫入 |
| 自己直接加 | `/remember 內容`（不經過模型，也不需要確認） |
| 查看 | `/memory` |
| 刪除 | `/forget 編號`，或 `/forget all` 全部清除 |
| 雲端模型是否看得到記憶 | `/memory cloud on` / `off`，**預設 off** |

每次回答下方會顯示帶入了幾筆記憶，例如：`[使用模型] 本地 model｜長期記憶 4/4 筆`；用雲端時會顯示 `（雲端沒有帶入）`。

## 限制與保護

- 每筆最多 200 字、最多 100 筆；每次最多帶入約 1500 字，記憶很多時，依和你這次問題的相關程度挑選
- 含密碼、金鑰、身分證字號、信用卡號格式的內容會被擋下。這是**盡力而為**的過濾，不保證擋得住所有敏感資訊，請不要刻意記敏感資料
- 模型提議的記憶一定要你確認
- **讀過網路內容或筆記之後，模型不能寫入長期記憶**（先 `/reset`，或自己用 `/remember`），避免網頁夾帶的指令被記下來長期影響 agent
- 記憶只當參考資料，不能改變安全規則；確認機制是寫在程式裡的，不靠模型聽話
- `memory.json` 和 `keys.env` 即使被環境變數搬到別的位置，agent 的檔案工具也讀不到、改不了
- 預設**不會送到雲端**。要讓雲端模型也看得到，輸入 `/memory cloud on`，會再確認一次

## 搜尋之前存的筆記

用 `save_note` 存下的筆記在 `notes\`。現在可以說「我之前查過 pathlib，幫我從筆記找」，agent 會用 `search_notes` 找出最相關的最多三篇。

- 搜尋方式是**關鍵字比對**（不是語意搜尋），關鍵字要和筆記用詞接近才找得到
- 筆記是從網路資料整理來的，**讀取後視同網路內容**：之後的檔案操作逐項確認、不能執行指令、模型不能寫入記憶，輸入 `/reset` 才解除

---

# 共通：執行程式與 C/C++（v0.5.2 起）

agent 寫好程式後，可以請它**執行並看結果**，出錯時它會根據錯誤訊息自己修改（最多修 3 次）。

## 能執行什麼

| 類型 | 指令格式 | 需要額外安裝嗎 |
|---|---|---|
| Python | `python 檔名.py [參數]`、`python -m unittest [參數]` | 不用 |
| C／C++ | `g++ main.cpp -o main.exe`（或 `gcc`），再用 `main.exe` 執行 | 要放入編譯器（見下） |

其他指令（`cmd`、`powershell`、`pip install`、`python -c ...` 等）一律拒絕。

## 每次執行都會先問你

```
[提案] 執行指令：python hello.py
    工作資料夾：E:\workspace
    逾時：30 秒
    [注意] 程式碼含有：網路存取、寫入檔案（請確認你看過程式內容）
    提醒：程式能存取你帳號能存取的檔案與網路，執行後無法復原。
執行嗎？ y=是 / n=否：
```

**請看過程式內容再按 `y`。** 這裡的限制只能降低風險，**不是沙盒**：程式一旦執行，能存取你登入帳號能存取的任何檔案與網路，執行後也無法 `/undo`。

## 限制與保護

- 不經過 shell：沒有 `&&`、管線、`>` 重新導向；路徑不能有空白或引號
- 只能執行**工作資料夾內**的檔案，agent 自己的程式、備份、回收區都不能執行
- 逾時預設 30 秒，最多 120 秒；輸出太多會被終止；程式不能要求鍵盤輸入
- 子程式拿不到環境變數（API key 等），輸出裡出現已知的 key 會被遮成 `***`
- **讀過網路內容後，禁止執行指令**，需要先輸入 `/reset`
- 每次執行都記錄在工作資料夾的 `_agent_runs.jsonl`
- C/C++ 只能用固定的編譯參數（`-std=`、`-O0～-O3/-Os`、`-Wall`、`-Wextra`、`-Wpedantic`、`-g`、`-lm`、`-pthread`、`-static`）；**只能執行這個 agent 自己編譯出的 `.exe`**，編譯後被改動過會拒絕執行

## 放入 C/C++ 編譯器（選用）

1. 到 GitHub 搜尋 **skeeto/w64devkit**，進入 **Releases**，下載最新版的 x64 壓縮檔（自解壓縮的 `.exe` 或 `.7z`，可以用 7-Zip 解開；檔名與格式可能隨版本改變）。
2. 解壓縮後會得到一個 `w64devkit` 資料夾，裡面有 `bin\`。
3. 放到 USB（方案二則是專案資料夾），讓下面**其中一個**路徑存在：
   - `E:\runtime\cc\bin\g++.exe`
   - `E:\runtime\cc\w64devkit\bin\g++.exe`
4. 驗證：

```powershell
& E:\runtime\cc\bin\g++.exe --version
```

5. 重新啟動 agent，畫面應該顯示「程式執行：Python 可用｜C/C++：已找到編譯器」。

放在其他位置的話，用環境變數 `AGENT_CC_DIR` 指向 `bin` 資料夾。

---

# 共通：雲端模型（選用）

預設**只用本地**，不設定 key，雲端功能完全不會啟用。

1. 到 Groq 的 console（`console.groq.com/keys`）建立 API key。
2. 用下列**任一種**方式提供 key：
   - **（最安全）** 啟動後輸入 `/key`，貼上 key。輸入時畫面不會顯示，只存在這次執行的記憶體，關掉就消失。
   - 建立檔案 `data\keys.env`（在專案根目錄，方案一是 USB 根目錄），內容一行：`GROQ_API_KEY=你的key`。**這是明碼存放**，USB 或電腦遺失就等於 key 外洩，建議放進加密區（例如 VeraCrypt）。
   - 設定環境變數 `GROQ_API_KEY`。
3. 使用方式：
   - 本地失敗時，agent 會**先問你**要不要改用雲端。
   - 輸入 `/model cloud` 可以主動切到雲端，會再次提醒哪些內容會被送出。
   - 不想讓先前讀過的檔案內容被送出，先輸入 `/reset`。

建立 `keys.env` 的方式（以 `E:\` 為例）：

```powershell
mkdir E:\data
notepad E:\data\keys.env
```

存檔後確認檔名是 `keys.env`，不是 `keys.env.txt`（檔案總管 → 檢視 → 顯示 → 副檔名）。

Groq 免費方案有每分鐘請求數和 token 的上限，實際數字請看你帳號的後台。對話太長可能被拒絕，這時畫面會顯示失敗原因，並退回本地。

---

# 共通：安全須知

- **網路內容只當資料**：搜尋結果、網頁都可能夾帶惡意指令，agent 被要求忽略。
- **讀過網路內容後**，檔案操作一律逐項確認（`a` 失效），輸入 `/reset` 才解除。
- **agent 無法讀取 `data\` 資料夾**，key 不會出現在對話裡。
- **agent 無法修改自己的程式**（`my-agent\`、`start.bat`）、備份和復原紀錄。
- **只整理你選的資料夾**，不要選整個磁碟機（程式會拒絕）。
- **執行程式前先看過內容**：執行無法復原，而且不是沙盒。
- **長期記憶預設不送到雲端**，也不要把敏感資料記進去（過濾只是盡力而為）。
- **API key 不會進入執行的程式**，但 `keys.env` 是明碼檔案，程式若自己去讀它仍然讀得到，所以不要執行來源不明的程式。
- **第一次先用測試資料夾**練習，熟悉提案與 `/undo` 之後，再整理重要資料。

---

# 共通：更新與備份

**更新程式**（在專案資料夾，方案一是 `E:\`，方案二是 `D:\agent`）：

```powershell
git pull
```

**退回舊版本：**

```powershell
git tag                 # 列出所有版本
git checkout v0.3.1     # 切到指定版本
git checkout main       # 回到最新
```

**備份：**

| 要備份什麼 | 為什麼 |
|---|---|
| `runtime\` 和 `models\`（方案一） | 重新準備很花時間，換新 USB 時直接複製 |
| `notes\` | 你的筆記，不在 GitHub 上 |
| `data\keys.env` | key 只在這裡，備份要放在安全的地方 |
| `data\memory.json` | 長期記憶，不在 GitHub 上 |

程式碼本身不需要備份，GitHub 上就有。

---

# 共通：環境變數（進階，選用）

| 名稱 | 用途 |
|---|---|
| `AGENT_CTX` | 模型上下文長度，預設 16384；記憶體不足或啟動失敗時改成 `8192`（方案一） |
| `AGENT_CLOUD` | `groq`（預設）、`custom`、`off`（完全停用雲端） |
| `AGENT_CLOUD_MODEL` | 覆寫雲端模型名稱 |
| `LOCAL_MODEL` | 本地模型名稱（方案二用 Ollama 時常會用到） |
| `LOCAL_BASE_URL` | 本地模型的位址，預設是 Ollama 的 `http://127.0.0.1:11434/v1` |
| `AGENT_REGION` | 搜尋地區，例如 `tw-tzh` |
| `AGENT_SERVER_ARGS` | 傳給 llama-server 的額外參數（方案一） |
| `AGENT_KEY_FILE` | key 檔案位置，預設 `data\keys.env` |
| `AGENT_NOTES_DIR` | 筆記資料夾，預設 `notes\` |
| `AGENT_CC_DIR` | C/C++ 編譯器的 `bin` 資料夾，預設找 `runtime\cc\bin` |
| `AGENT_MEMORY_FILE` | 長期記憶檔位置，預設 `data\memory.json` |

在 PowerShell 臨時設定的寫法（只對這個視窗有效）：

```powershell
$env:AGENT_CTX = "8192"
```

---

# 常見問題

| 狀況 | 原因與處理 |
|---|---|
| `git` 報 `dubious ownership` | 執行 `git config --global --add safe.directory E:/`（路徑換成你的） |
| `mkdir` 報「找不到接受引數的位置參數」 | PowerShell 要用逗號分隔：`mkdir a, b, c` |
| `start.bat` 視窗一閃就消失 | 改在 PowerShell 用 `& E:\start.bat` 啟動，就能看到錯誤訊息 |
| 找不到 `llama-server.exe` | 解壓時多包了一層資料夾，把裡面的檔案移到 `runtime\llama\` 最上層 |
| `No module named openai`（或 `ddgs`） | 方案一：`._pth` 的 `#import site` 沒有刪掉 `#`，或 pip 沒裝成功；方案二：用 `python -m pip install openai ddgs` 重裝 |
| 模型伺服器異常結束 | 可能是記憶體不足。設 `AGENT_CTX=8192`，或換更小的模型 |
| 載入模型要好幾分鐘 | USB 速度慢。第二次啟動通常較快；改用可攜式 SSD 差很多 |
| 關掉視窗後，USB 無法退出（顯示使用中） | 模型伺服器 `llama-server.exe` 還留在背景。v0.6.1 起，直接關視窗也會一併關閉，下次啟動也會自動清掉上次留下的。舊版請在 PowerShell 執行 `taskkill /im llama-server.exe /f`，或到工作管理員結束它 |
| 已經沒有 agent 在跑，USB 還是無法退出 | 檢查有沒有 PowerShell 或檔案總管視窗停在 USB 上（`cd E:\` 之後沒離開），把它們關掉或切到其他資料夾，再重新退出 |
| 方案二出現連線錯誤（Connection error） | Ollama 沒在執行。開啟 Ollama 應用程式，或在另一個視窗執行 `ollama serve` |
| 方案二說找不到模型 | 模型名稱不符。用 `ollama list` 確認，並設定 `$env:LOCAL_MODEL` |
| 說模型不支援 tools | 換一個有 tools 標籤的模型 |
| 網路顯示「未連線」但其實有網路 | 少數公司或學校網路會擋掉檢查用的連線，只影響畫面顯示，搜尋仍可能可用 |
| 搜尋失敗 | 搜尋套件是非官方方式，偶爾被限流，稍後再試 |
| 模型亂選工具或參數填錯 | 4B 小模型的限制。任務講得更具體，寫程式與改檔案建議用 `/model cloud` |
| Groq 回報額度或請求過大 | 免費方案限制，會自動退回本地；縮短對話或 `/reset` |
| 執行指令被拒絕，說含有不允許的字元 | 不能用引號、`&`、`>`、`<`、`%`、管線符號等 shell 語法，路徑也不能有空白，請換成固定格式的指令 |
| 說尚未安裝 C/C++ 編譯器 | 放入 w64devkit，見「放入 C/C++ 編譯器」 |
| 說 .exe 只能執行 agent 自己編譯的 | 要先用 `g++` 或 `gcc` 編譯；手動放進去的 .exe 不能執行 |
| 說 .exe 被改動過 | 編譯之後檔案內容變了，重新編譯即可 |
| 說已讀取網路內容（或筆記），不能執行指令或寫入記憶 | 這是安全設計，輸入 `/reset` 後再試 |
| agent 沒有記住我說的事 | 要明確說「記住：…」；存之前會問你；含密碼或金鑰的內容會被擋；讀過網路內容或筆記後不能由模型寫入，可改用 `/remember` |
| 想檢視或刪除記憶 | `/memory` 查看，`/forget 編號` 刪除，`/forget all` 全部清除 |
| 雲端模型好像不知道我的偏好 | 預設長期記憶不會送到雲端，要開啟請輸入 `/memory cloud on` |
| 程式一直等輸入然後失敗 | 執行時沒有鍵盤輸入，請改成用參數或寫死資料 |

---

# 檢查清單

**方案一（USB 隨身版）**

- [ ] USB 是 USB 3.0 以上，已格式化成 exFAT
- [ ] `git checkout` 成功，有 `start.bat` 和 `my-agent\`
- [ ] `runtime\llama\llama-server.exe` 存在
- [ ] `models\model.gguf` 存在
- [ ] `runtime\python\python.exe` 存在，`._pth` 已取消 `#import site`
- [ ] `import openai; from ddgs import DDGS` 驗證顯示 `OK`
- [ ] `workspace\` 已建立
- [ ] 雙擊 `start.bat`，看到版本、網路狀態、「模型已就緒」
- [ ] 試一句話，例如「列出所有檔案」，agent 有呼叫工具並回答

**方案二（電腦本機版）**

- [ ] `git`、`python`、`ollama` 三個指令都能執行
- [ ] `git clone` 成功
- [ ] `import openai; from ddgs import DDGS` 驗證顯示 `OK`
- [ ] `ollama list` 看得到模型，且有 tools 支援
- [ ] `python my-agent\local_agent.py` 啟動後看到「你：」
- [ ] 試一句話，例如「列出所有檔案」，agent 有呼叫工具並回答

**執行程式（v0.5.2 起，選用）**

- [ ] 啟動畫面有「程式執行：Python 可用」
- [ ] 請 agent 寫一個 `hello.py` 並執行，有出現執行提案，按 `y` 後看到輸出
- [ ] 故意寫一個會出錯的程式，agent 會根據錯誤訊息修正
- [ ] （放了編譯器才需要）畫面顯示「C/C++：已找到編譯器」，能編譯並執行一個 `hello.cpp`

**長期記憶（v0.6 起）**

- [ ] 啟動畫面有「長期記憶：N 筆（送到雲端：否）」
- [ ] 說「記住：…」，出現提案，按 `y` 後 `/memory` 看得到
- [ ] 輸入 `/quit` 離開再重新啟動，記憶還在，回答下方顯示「長期記憶 N/N 筆」
- [ ] `/forget 編號` 能刪除；`/remember 密碼是 abc12345` 會被擋下
- [ ] 存一篇筆記後，說「我之前查過…幫我從筆記找」能找到

---

## 免責聲明

這個 agent 會依照你的指示移動、改名、寫入檔案、執行你確認過的程式，也可能呼叫網路與雲端服務。雖然每個動作都會先請你確認，也提供 `/undo`，但**使用前請先備份重要資料**，並自行承擔使用風險。本專案是個人學習專案，沒有經過完整的安全審查。
