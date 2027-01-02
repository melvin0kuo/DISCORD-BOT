<div align="center">

<img src="docs/assets/yuanyuanzhuang-hero.png" width="100%" alt="《明日方舟：終末地》的祀立於山嵐與暖色燈籠映照的緣緣莊前" />

# 祀・緣緣莊

**《明日方舟：終末地》祀主題 · Discord Bot**

**會聊天、懂文件，也陪你的伺服器聽音樂。**

在緣緣莊聊聊、翻翻文件，或到語音頻道聽祀朗讀。

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Discord](https://img.shields.io/badge/discord.py-2.7%2B-5865F2?logo=discord&logoColor=white)](https://discordpy.readthedocs.io/)
[![Platform](https://img.shields.io/badge/Setup-Windows_x64-20594B)](#快速開始)
[![License](https://img.shields.io/badge/License-MIT-20594B)](LICENSE)

[**快速開始**](#快速開始) · [**語音與人設**](docs/voice-and-personas.md) · [**功能文件**](docs/features.md) · [**回報問題**](https://github.com/melvin0kuo/DISCORD-BOT/issues)

</div>

---

## 專案介紹

「祀・緣緣莊」是以《明日方舟：終末地》角色「祀」為主題的同人 Discord Bot。你可以提及 Bot 聊天、回覆附件請它整理內容，或加入語音後點歌。對話支援 **Gemini** 和 **LM Studio**，Windows 使用者可透過瀏覽器工作台逐步部署。

專案目前主要使用 **祀**，也保留原有的 **呱呱** 人設。新安裝預設為呱呱。Bot 擁有者可以用 `/persona` 預覽並切換；要啟用祀，請先依[人設設定指南](docs/voice-and-personas.md#人設切換)準備本機檔案。

![部署工作台教學預覽：安裝獨立環境](docs/assets/setup-01-environment.png)

> 部署截圖取自本專案的工作台，使用空白金鑰的示範環境。

## 功能亮點

| 功能 | 使用情境 | 試著操作 |
| :--- | :--- | :--- |
| **💬 AI 對話** | 在頻道、回覆或私訊中聊天；切換本機／雲端模型 | `@祀・緣緣莊 解釋一下這段程式` |
| **📄 文件閱讀** | 讀取文字、PDF、DOCX、XLSX；長文件分段摘要 | 回覆附件：`@祀・緣緣莊 整理重點與截止日期` |
| **🔎 即時搜尋** | Google 結果優先、DuckDuckGo 備援，附來源 | `@祀・緣緣莊 台北車站午餐，預算 300 元` |
| **🎵 音樂播放** | 搜尋、佇列、循環與互動面板 | 加入語音後使用 `/play` |
| **🗣️ 語音朗讀** | 手動朗讀、監聽文字頻道、自訂音色 | `/say text:大家好` |
| **🧠 記憶與人設** | 保存對話脈絡；擁有者可預覽與切換人設 | `/查看記憶` · `/persona` |

人物記憶、權限規則與更完整的功能範圍，請見[功能文件](docs/features.md)與[資料與使用限制](docs/usage-notes.md)。

<a id="快速開始"></a>

## 快速開始

**建議入門：Windows 10/11 x64 ＋ Python 3.11／3.12 ＋ Gemini。** 不需準備本機 GPU；模型可用性與額度依自己的供應商帳戶。

![四步部署：取得專案、建立環境、連接服務、確認上線](docs/assets/setup-roadmap.svg)

### 1. 取得專案

[**下載專案 ZIP →**](https://github.com/melvin0kuo/DISCORD-BOT/archive/refs/heads/main.zip) 下載後先**完整解壓縮**，再開啟資料夾。熟悉 Git 也可以：

```bash
git clone https://github.com/melvin0kuo/DISCORD-BOT.git
cd DISCORD-BOT
```

### 2. 建立執行環境

雙擊 **`setup.bat`**，瀏覽器會開啟本機部署工作台。在「環境準備」按 **「建立並安裝環境」**，等待下方紀錄完成。

精靈會建立專案專用的 `.bot-venv`，安裝 `requirements-bot.txt`。缺少 Python 時，啟動器會提供 WinGet 官方套件安裝引導。

### 3. 連接你的服務

| 項目 | 需要準備什麼 | 設定入口 |
| :--- | :--- | :--- |
| **Discord · 必填** | Bot Token；啟用 Message Content 與 Server Members Intent | [Developer Portal](https://discord.com/developers/applications) |
| **對話模型 · 二選一** | Gemini API Key，或 LM Studio 中已下載的工具呼叫模型 | [AI Studio](https://aistudio.google.com/apikey) · [LM Studio](https://lmstudio.ai/download) |
| **搜尋 · 選填** | SerpApi Key；初次可留空使用 DuckDuckGo | [SerpApi](https://serpapi.com/users/sign_up) |
| **音樂環境** | 在「音樂服務」按「準備音樂服務」 | 由工作台下載所需執行工具 |

![Discord 帳號設定教學預覽](docs/assets/setup-02-discord.png)

**把 Bot Token 填在上圖欄位。** 請使用 Bot Token，不是 Client Secret 或個人 Discord Token。完整模型設定與後續畫面見[圖文部署指南](docs/getting-started.md)。

### 4. 檢查並啟動

到「檢查與啟動」依序操作：

1. 按 **「儲存並檢查連線」**，從紀錄複製 Bot 邀請網址。
2. 邀請到你可管理的伺服器，確認文字與語音頻道權限。
3. 按 **「啟動機器人」**，到 Discord 確認 Bot 實際上線。
4. 先測聊天，再加入語音頻道測試音樂或朗讀。

```text
@Bot 你好
/say text:大家好
/play
```

請用 Discord 的提及選單選擇你實際安裝的 Bot。切換至祀後，全域名稱會顯示為「祀・緣緣莊」。

> 「已啟動程序」不等於已登入 Discord。關閉瀏覽器也不會自動停止 Bot；不要同時用精靈與舊腳本啟動同一隻 Bot。

**接下來 → [第一次部署：完整圖文教學](docs/getting-started.md)**

## 選擇你的模型

| | Gemini 雲端 | LM Studio 本機 |
| :--- | :--- | :--- |
| 適合 | 希望較少硬體準備、先快速上線 | 希望自行掌控模型與本機運算 |
| 準備 | API Key、可用模型及額度 | 安裝 LM Studio，自行下載並載入模型 |
| 硬體 | 不需本機 GPU | 依模型與 context 準備 RAM／VRAM |
| 語義記憶 | 依既有 Gemini 路徑與 API 可用性 | 載入 `text-embedding-nomic-embed-text-v1.5` |
| 圖片／掃描文件 | 需要所選模型支援視覺 | 需要載入支援視覺的聊天模型 |

本機對話不消耗 Gemini 對話額度；搜尋、線上音源與 Edge TTS 仍需網路。

## 常用指令

| 用途 | 指令 |
| :--- | :--- |
| 播放／佇列 | `/play` · `/queue` |
| 暫停／繼續／換歌 | `/pause` · `/resume` · `/skip` |
| 音量／循環／推薦 | `/volume` · `/loop` · `/autoplay` |
| 停止／離開音樂 | `/stop` · `/leave` |
| 朗讀／查看設定 | `/say text:大家好` · `/tts show` |
| 監聽目前文字頻道 | `/tts configure watch:True`，需管理伺服器權限 |
| 離開朗讀／人設預覽 | `/tts leave` · `/persona`（人設限 Bot 擁有者） |

音樂和朗讀共用同一伺服器的語音連線：切換前先用 `/leave` 或 `/tts leave` 離開目前服務。自然語言點歌需直接提及 Bot，並與 Bot 位於同一語音頻道。

<a id="語音朗讀"></a>
<a id="人設切換"></a>

**語音與外觀 → [監聽頻道、白名單、本機 GPT-SoVITS 與人設切換](docs/voice-and-personas.md)**

## 系統架構

```mermaid
flowchart TD
    Discord[Discord 訊息與附件] --> Bot[祀・緣緣莊 · discord.py]
    Bot --> Model[Gemini / LM Studio]
    Model --> Search[Google / DuckDuckGo]
    Bot <--> Memory[SQLite / 語義記憶]
    Bot --> Music[Lavalink 音樂服務]
    Bot --> TTS[Edge TTS / 本機 GPT-SoVITS]
    Music --> Voice[Discord 語音頻道]
    TTS --> Voice
```

`main.py` 是入口；`cogs/` 放 Discord 功能，`utils/` 放模型、搜尋與音樂服務。`scripts/deployment/wizard.py` 搭配同目錄的 `ui/` 提供本機部署工作台。

入口、資料夾用途及舊指令的對照請見[專案目錄](docs/project-layout.md)。

## 常見問題

| 遇到的情況 | 先檢查這裡 |
| :--- | :--- |
| 雙擊後沒有開啟 | Python 3.11／3.12 是否可用；在終端執行 `python -m scripts.deployment.wizard` 查看訊息 |
| Bot 沒有回應 | Token、兩項 Intent、頻道權限與實際 Discord 上線狀態 |
| AI 出現 429 | Gemini 帳戶額度與模型可用性；本機模式確認 LM Studio 已載入模型 |
| 加入語音但沒聲音 | 是否被靜音、連線／說話權限，以及是否安裝完整語音依賴 |
| 已存金鑰卻顯示空白 | 正常：精靈不回傳已存金鑰，留空會保留原設定 |

已有環境更新後，先關閉舊 Bot，再用同一個 Python 更新套件：

```powershell
.\.bot-venv\Scripts\python.exe -m pip install -r requirements-bot.txt
```

[更多排解方式 →](docs/getting-started.md#常見問題)

## 文件導覽

| 文件 | 內容 |
| :--- | :--- |
| [第一次部署](docs/getting-started.md) | 四組介面截圖、逐步設定、上線檢查與疑難排解 |
| [完整功能](docs/features.md) | 功能範圍、行為與設定 |
| [語音朗讀與人設](docs/voice-and-personas.md) | 監聽、白名單、本機音色與外觀切換 |
| [資料、權限與限制](docs/usage-notes.md) | 本機資料、生成額度、人物記憶與音源限制 |

金鑰保存在本機 `.env`；精靈僅監聽 `127.0.0.1`。不要上傳 `.env`、資料庫或日誌。Windows x64 是一鍵流程的主要平台，Linux／macOS 需手動準備環境。

## 開發與驗證

```bash
python -m pip install -r requirements-bot.txt
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check main.py config.py scripts/deployment cogs utils tests --select F821,F823,E9
```

自動測試使用暫存資料與替代服務，不需要真實金鑰。修正問題或新增功能時，請在 Issue／PR 描述重現步驟、環境與已移除機密資訊的錯誤訊息。

## 授權

本專案採用 [MIT License](LICENSE)，由 [melvin0kuo](https://github.com/melvin0kuo) 維護。

<div align="center">

**讓你的伺服器，多一位好夥伴。**

[開始部署](#快速開始) · [回報問題](https://github.com/melvin0kuo/DISCORD-BOT/issues) · [瀏覽原始碼](https://github.com/melvin0kuo/DISCORD-BOT)

</div>
