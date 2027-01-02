# Discord 機器人用戶資料管理系統 v2.0

## 功能概述

本系統為 Discord 機器人提供了完整的用戶資料管理功能，包括用戶記憶、標籤、自定義資料和 AI 對話整合。支援透過斜線指令手動管理用戶資料，並且 LLM 回應會自動使用用戶的個人化資訊。

## 功能特色

### 🗃️ 資料庫架構
- **users**: 用戶基本資訊表
- **user_data**: 用戶自定義資料表（鍵值對形式）
- **user_tags**: 用戶標籤表
- **user_interactions**: 用戶互動記錄表

### 📊 資料類型支援
- **text**: 文字資料（預設）
- **int**: 整數
- **float**: 浮點數
- **bool**: 布林值
- **json**: JSON 物件/陣列

## 斜線指令清單

### 基本資料管理

#### `/用戶_設置資料`
設置用戶的自定義資料
- **user**: 目標用戶（可選，預設為自己）
- **key**: 資料鍵名
- **value**: 資料值
- **data_type**: 資料類型（text/int/float/bool/json）

**範例**:
```
/用戶_設置資料 key:生日 value:1990-01-01 data_type:text
/用戶_設置資料 key:年齡 value:25 data_type:int
/用戶_設置資料 key:是VIP value:true data_type:bool
```

#### `/用戶_查看資料`
查看用戶的資料
- **user**: 目標用戶（可選）
- **key**: 特定資料鍵名（可選，留空顯示所有）

#### `/用戶_刪除資料`
刪除用戶的資料
- **key**: 要刪除的資料鍵名
- **user**: 目標用戶（可選）

### 標籤管理

#### `/用戶_新增標籤`
為用戶新增標籤
- **tag_name**: 標籤名稱
- **tag_value**: 標籤值（可選）
- **user**: 目標用戶（可選）

**範例**:
```
/用戶_新增標籤 tag_name:VIP會員
/用戶_新增標籤 tag_name:等級 tag_value:黃金
```

#### `/用戶_查看標籤`
查看用戶的所有標籤
- **user**: 目標用戶（可選）

#### `/用戶_移除標籤`
移除用戶的標籤
- **tag_name**: 要移除的標籤名稱
- **user**: 目標用戶（可選）

### 進階功能

#### `/用戶_完整資訊`
查看用戶的完整資訊（包括基本資訊、資料、標籤等）
- **user**: 目標用戶（可選）

#### `/用戶_搜尋`
搜尋用戶
- **query**: 搜尋關鍵字
- **search_type**: 搜尋類型（用戶名/標籤/資料）

### 記憶管理

#### `/用戶_設置記憶`
設置用戶的個人記憶
- **memory**: 記憶內容
- **user**: 目標用戶（可選）

#### `/用戶_查看記憶`
查看用戶的個人記憶
- **user**: 目標用戶（可選）

#### `/用戶_清除記憶`
清除用戶的個人記憶
- **user**: 目標用戶（可選）

#### `/用戶_記憶歷史`
查看用戶記憶的操作歷史
- **user**: 目標用戶（可選）

#### `/用戶_資料庫統計`
顯示資料庫統計資訊（僅管理員可用）

## 權限控制

### 用戶權限
- 可以管理自己的資料和標籤
- 可以查看其他用戶的公開資料
- 可以搜尋用戶

### 管理員權限
- 可以管理任何用戶的資料和標籤
- 可以查看資料庫統計資訊
- 擁有所有用戶功能

## 自動功能

### 成員加入/更新
- 新成員加入時自動建立用戶記錄
- 成員資訊更新時自動同步到資料庫
- 自動記錄用戶互動歷史

## 資料安全

### 資料持久化
- 使用 SQLite 資料庫確保資料持久保存
- 支援事務處理，確保資料一致性
- 自動建立索引提升查詢效能

### 錯誤處理
- 完整的異常處理機制
- 詳細的日誌記錄
- 用戶友好的錯誤提示

## 使用範例

### 情境1：設置用戶基本資料
```
管理員為用戶設置生日：
/用戶_設置資料 user:@小明 key:生日 value:1995-03-15 data_type:text

設置用戶等級：
/用戶_設置資料 user:@小明 key:等級 value:10 data_type:int

設置VIP狀態：
/用戶_設置資料 user:@小明 key:是VIP value:true data_type:bool
```

### 情境2：標籤管理
```
為用戶添加角色標籤：
/用戶_新增標籤 user:@小明 tag_name:管理員

添加帶值的標籤：
/用戶_新增標籤 user:@小明 tag_name:部門 tag_value:技術部

查看用戶所有標籤：
/用戶_查看標籤 user:@小明
```

### 情境3：記憶管理
```
設置個人記憶：
/用戶_設置記憶 memory:我喜歡喝咖啡，最愛拿鐵

查看個人記憶：
/用戶_查看記憶

為其他用戶設置記憶（管理員）：
/用戶_設置記憶 user:@小明 memory:小明喜歡編程，專精Python

查看記憶歷史：
/用戶_記憶歷史 user:@小明
```

### 情境4：資料查詢
```
查看用戶完整資訊：
/用戶_完整資訊 user:@小明

搜尋特定標籤的用戶：
/用戶_搜尋 query:VIP search_type:標籤

搜尋用戶名：
/用戶_搜尋 query:小明 search_type:用戶名
```

## AI 對話整合

### 自動用戶上下文
- **智慧記憶**: AI 回應時會自動使用用戶的個人記憶、標籤和重要資料
- **提及用戶**: 當對話中提及其他用戶時，AI 會獲取被提及用戶的資訊
- **互動記錄**: 所有對話都會自動記錄到用戶互動歷史

### 個人化回應
AI 會根據以下資訊提供個人化回應：
- **個人記憶**: 用戶設置的記憶內容
- **用戶標籤**: 身份、角色、特殊屬性
- **個人資料**: 喜好、興趣、職業、年齡等重要資訊

### 範例對話
```
用戶：你好！
AI：你好！我記得你喜歡喝咖啡，今天想來杯拿鐵嗎？

用戶：介紹一下 @小明
AI：小明是我們的程式設計師，他專精Python開發，目前是技術部的管理員。

用戶：推薦一些學習資源
AI：基於你的編程興趣和Python專長，我推薦...
```

## 技術細節

### 資料庫表格結構

#### users 表
```sql
CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    username TEXT NOT NULL,
    display_name TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active INTEGER DEFAULT 1
);
```

#### user_data 表
```sql
CREATE TABLE user_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    data_key TEXT NOT NULL,
    data_value TEXT,
    data_type TEXT DEFAULT 'text',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, data_key)
);
```

#### user_tags 表
```sql
CREATE TABLE user_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    tag_name TEXT NOT NULL,
    tag_value TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, tag_name)
);
```

#### user_interactions 表
```sql
CREATE TABLE user_interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    interaction_type TEXT NOT NULL,
    content TEXT,
    metadata TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### API 使用

#### 在其他 cogs 中使用用戶資料庫
```python
from utils.user_database import user_db

# 設置用戶資料
user_db.set_user_data("123456789", "points", 100, "int")

# 獲取用戶資料
points = user_db.get_user_data("123456789", "points")

# 新增標籤
user_db.add_user_tag("123456789", "active_user")

# 記錄互動
user_db.log_interaction("123456789", "command_use", "help")
```

## 常見問題

### Q: 如何批量匯入用戶資料？
A: 目前需要透過斜線指令逐一設置，未來可以考慮新增批量匯入功能。

### Q: 資料庫檔案在哪裡？
A: 預設在機器人根目錄的 `user_memory.db` 檔案。

### Q: 如何備份用戶資料？
A: 直接複製 `user_memory.db` 檔案即可備份所有用戶資料。

### Q: 支援多少用戶？
A: SQLite 理論上可以支援數百萬用戶，實際限制取決於伺服器硬體。

### Q: 如何重置所有用戶資料？
A: 刪除 `user_memory.db` 檔案，機器人會在下次啟動時重新建立空的資料庫。

## 更新日誌

### v2.0.0 (2024-11-17)
- ✅ 完整的用戶資料管理系統
- ✅ 支援多種資料類型
- ✅ 標籤系統
- ✅ 互動記錄
- ✅ 權限控制
- ✅ 搜尋功能
- ✅ 自動用戶同步
- ✅ 資料庫統計
- 🆕 個人記憶管理系統
- 🆕 記憶歷史追蹤
- 🆕 LLM 與用戶資料庫深度整合
- 🆕 智慧個人化 AI 回應
- 🆕 自動互動記錄和分析
- 🆕 用戶上下文智能獲取

### v1.0.0 (2024-11-17)
- ✅ 基礎用戶資料管理
- ✅ 斜線指令支援

## 開發者資訊

- **主要檔案**: `utils/user_database.py`, `cogs/user_management.py`
- **資料庫**: SQLite (`user_memory.db`)
- **相依性**: 使用 Python 內建 sqlite3 模組
- **日誌**: 所有操作都會記錄到機器人日誌系統

---

## 新功能亮點

### 🧠 智慧記憶系統
- **個人記憶**: 每個用戶都可以設置獨特的個人記憶
- **記憶歷史**: 完整追蹤記憶的設置和修改記錄
- **自動整合**: AI 對話時自動使用用戶記憶提供個人化回應

### 🤖 LLM 深度整合
- **上下文感知**: AI 自動獲取用戶的完整資訊上下文
- **互動記錄**: 每次對話都會記錄到用戶的互動歷史
- **用戶同步**: 新用戶或用戶資訊更新時自動同步到資料庫

### 📊 增強分析
- **互動統計**: 詳細的用戶互動數據分析
- **記憶追蹤**: 記憶操作的完整歷史記錄
- **資料洞察**: 豐富的用戶行為數據

---

**注意**: 本系統已完全整合到機器人中，使用 `!help` 可以查看所有可用指令。LLM 對話時會自動使用用戶的個人化資訊，提供更好的對話體驗。