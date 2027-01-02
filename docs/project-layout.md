# 專案目錄與入口

請從專案根目錄執行下列指令。Windows 批次檔會自行切換到專案根目錄。

| 位置 | 用途與入口 |
|---|---|
| `main.py`、`config.py` | Bot 入口和環境設定。Bot 從根目錄的 `.env` 載入設定，依功能載入 `cogs/`。 |
| `setup.bat`、`scripts/setup.ps1` | Windows 安裝入口。PowerShell 選擇 Python 後執行 `python -m scripts.deployment.wizard`。 |
| `scripts/deployment/` | 部署精靈、網頁 `ui/`、Lavalink 和 LM Studio 的服務準備工具。 |
| `start_with_lavalink.bat` | 已設定環境的啟動入口。依序準備音樂服務、LM Studio，再執行 `main.py`。 |
| `bot_launcher.bat` | 啟動選單。背景模式會使用 `start_bot_with_logging.bat`，紀錄寫入 `bot_log.txt`。 |
| `cogs/`、`utils/` | Discord 指令、語音與事件處理，以及模型、資料庫、音樂和搜尋等共用服務。 |
| `Lavalink/` | 本機音樂節點的設定、執行檔與插件。 |
| `tests/` | 由根目錄執行 `python -m pytest`。 |
| `scripts/diagnostics/` | 手動診斷。用 `python -m scripts.diagnostics.check_config` 查看設定摘要，或用 `python -m scripts.diagnostics.check_discord` 測試登入。 |
| `scripts/legacy/` | 舊版模型實驗、安裝工具及備份。部署工作台與 Bot 不會執行這些檔案。 |
| `lavamusic/`、`triton/` | 舊版相關專案的 Git 子模組。一般安裝無須初始化。 |
| `docs/assets/`、`docs/archive/` | 文件圖片和歷史維護資料。現行部署步驟以 [第一次部署指南](getting-started.md) 為準。 |

常用入口與設定詳見 [Bot 功能](features.md)、[語音朗讀與人設](voice-and-personas.md)、[對話記憶](guides/conversation-memory.md)及[用戶管理](guides/user-management.md)。

先前直接執行的 `setup_wizard.py`、`setup_local_lavalink.py` 和 `setup_local_lmstudio.py`，現在分別用 `python -m scripts.deployment.wizard`、`python -m scripts.deployment.lavalink` 和 `python -m scripts.deployment.lmstudio` 啟動。若已有排程引用舊的 Python 檔案，請改用新的模組入口。根目錄的 `setup.bat` 與 `start_with_lavalink.bat` 可照常使用。
