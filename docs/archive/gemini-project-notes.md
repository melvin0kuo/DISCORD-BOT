# 呱呱 Discord Bot 專案指南

## 專案概述
「呱呱」是一個基於 `discord.py` 開發的多功能 Discord 機器人，整合了 AI 對話（Gemini & LM Studio）、高品質音樂播放（Lavalink）以及完整的用戶管理與記憶系統。

### 核心技術棧
- **語言:** Python 3.10+
- **Discord 庫:** `discord.py` 2.7.1+
- **AI 引擎:**
  - **雲端:** Google Gemini 2.0 Flash (預設)
  - **本地:** LM Studio (支援動態模型載入與卸載)
- **音樂系統:** `wavelink` (Lavalink 4.2.2 客戶端)
- **資料庫:** SQLite (用於用戶資料、標籤、對話記憶與向量檢索)

---

## 快速啟動與運行

### 1. 環境設定
1. 複製 `.env_fill` 為 `.env` 並填入必要資訊：
   - `DISCORD_TOKEN`: 機器人 Token
   - `GEMINI_API_KEY`: Google AI 密鑰
2. 安裝依賴：
   ```bash
   pip install -r requirements.txt
   ```
3. 確保已安裝 Java 17+ 以運行 Lavalink。

### 2. 啟動機器人
- **Windows (一鍵啟動):** 執行 `start_with_lavalink.bat`。
- **手動啟動:**
  1. 啟動 Lavalink: `cd Lavalink && java -jar Lavalink.jar`
  2. 啟動機器人: `python main.py`

### 3. 開發模式
在 `.env` 中設置 `DEV_MODE=True` 可啟用 **熱重載** 功能。當修改 `cogs/` 或 `utils/` 中的代碼時，機器人會自動重新載入，無需重啟。

---

## 核心功能模組

### 🤖 AI 對話 (`cogs/conversation.py`)
- 支援 Gemini 與 本地 LM Studio 雙後端。
- 具備 Prompt Injection 安全防護機制。
- **Function Calling (網路功能):**
  - 機器人現在具備自動上網的能力。
  - **工具列表:**
    - `search_web`: 進行網路搜尋 (DuckDuckGo)。
    - `scrape_web`: 抓取特定網頁的純文字內容。
  - **後端支援:**
    - **Gemini:** 使用官方原生 Tool Calling，支援自動執行。
    - **LM Studio:** 使用自定義多輪迴圈 (Multi-turn loop) 模擬 OpenAI Tool Calling，需配合支援 Function Calling 的模型使用。
- **LM Studio 整合特性:**
  - 自動偵測 LM Studio 當前載入的模型。
  - 使用 `!list_local_models` 查看所有可用模型。
  - 使用 `!load_local_model <model_id>` 動態切換與載入本地模型。

### 🎵 音樂播放 (`cogs/music.py`)
- 基於 Lavalink 提供高品質音訊串流。
- 支援智能伺服器切換（自動選擇延遲最低的節點）。
- 提供完整的播放列表、循環、隨機與歷史紀錄功能。

### 🧠 記憶與用戶管理
- **對話記憶 (`utils/conversation_memory.py`):** 持久化對話脈絡，支援摘要與洞察生成。
- **用戶資料庫 (`utils/user_database.py`):** 存儲用戶偏好、標籤與個人記憶。

---

## 開發慣例與規範

### 1. 代碼風格
- 遵循 PEP 8 規範。
- 使用 `logging` 進行日誌記錄，避免直接使用 `print`。
- 異步操作務必使用 `async/await`。

### 2. 新增功能
- **指令:** 優先使用 `hybrid_command` 以同時支援斜線指令與前綴指令。
- **擴展:** 新功能應封裝在 `cogs/` 目錄下的獨立類別中。
- **工具:** 通用邏輯應放置於 `utils/` 目錄。

### 3. 配置管理
- 所有敏感資訊與可調參數應定義在 `config.py` 並從 `.env` 讀取。
- 修改配置後可使用 `!reload_config` 即時套用。

---

## 常見維護指令 (僅限擁有者)
- `!sync_commands`: 同步斜線指令至 Discord。
- `!full_reload`: 完整重新載入配置與所有模組。
- `!llm_info`: 查看當前 AI 後端狀態。
- `!lavalink_status`: 查看音訊伺服器狀態。
