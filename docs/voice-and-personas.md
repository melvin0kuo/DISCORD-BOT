# 祀・緣緣莊的語音朗讀與人設設定

[← 回專案首頁](../readme.md) · [第一次部署](getting-started.md)

## 語音朗讀

安裝完成後即可用 Edge TTS 測試朗讀，需要網路。**在指定文字頻道打字就自動朗讀**的設定步驟如下：

1. 用有「管理伺服器」權限的帳號，到要監聽的文字頻道執行 `/tts configure watch:True`。
2. 加入語音頻道，到剛設定的文字頻道直接打字，Bot 會加入並朗讀。處理該則訊息時會先嘗試加 ✅。
3. 用 `/tts show` 確認監聽頻道及伺服器開關。若開關已關閉，在語音頻道內執行 `/tts toggle enabled:True`。若語音條件符合，Bot 會加入並打招呼。

| 用途 | Discord 指令 |
|---|---|
| 手動朗讀 | `/say text:大家好` 或 `!say 大家好` |
| 查看設定 | `/tts show` |
| 開啟／關閉本伺服器朗讀 | `/tts toggle enabled:True` 或 `/tts toggle enabled:False` |
| 加入／移除目前文字頻道的監聽 | `/tts configure watch:True` 或 `watch:False` |
| 開啟提及朗讀 | `/tts configure mention:True`，之後輸入 `@Bot 朗讀 大家好` |
| 新增／移除白名單成員 | `/tts configure member:@某人 allow:True` 或 `allow:False` |
| 啟用／停用白名單限制 | `/tts configure restricted:True` 或 `restricted:False` |
| 固定語音頻道／跟隨發訊息者 | `/tts configure voice:頻道名稱` 或 `/tts configure follow:True` |
| 先唸作者名字、調整字數 | `/tts configure read_name:True max_chars:200` |
| 跳過這句／停止朗讀並離開 | `/tts skip` · `/tts leave` |

設定按伺服器保存。`toggle` 和 `configure` 需要「管理伺服器」權限。啟用白名單時，Bot 擁有者及有「管理伺服器」權限的成員也能觸發。固定語音頻道後，發訊息的人須加入該頻道。關閉總開關會停止朗讀並清空佇列；正常離開前會說再見。閒置五分鐘會自動離開。

同一伺服器的音樂和朗讀共用一個語音連線。要從音樂切到朗讀，先用 `/leave`；要從朗讀切到音樂，先用 `/tts leave`。

若 Bot 能進語音頻道但沒有聲音，先確認它沒有被伺服器靜音，且在該頻道有「說話」權限。若日誌顯示 Discord 語音加密未就緒，請用 Bot 的 Python 重新安裝 `requirements-bot.txt` 後重啟。目前依賴已指定 `davey>=0.1.6,<0.2`。

### 選用本機 GPT-SoVITS 音色

1. 依 [GPT-SoVITS 安裝說明](https://github.com/RVC-Boss/GPT-SoVITS) 準備環境與權重。使用該環境的 Python，在 GPT-SoVITS 資料夾啟動 API：

   ```powershell
   python api_v2.py -a 127.0.0.1 -p 9880 -c GPT_SoVITS/configs/tts_infer.yaml
   ```

   自訂權重由 GPT-SoVITS 的推論設定載入，Bot 會呼叫本機的 `/tts` API。
2. 用自己的錄音或獲授權的音訊準備參考 WAV，以及對應的逐字稿。在 Bot 根目錄的 `.env` 設定下列欄位。音檔路徑需要能被 GPT-SoVITS 服務讀取。

   ```dotenv
   TTS_REF_AUDIO="C:/voices/reference.wav"
   TTS_PROMPT_TEXT="填入參考音訊實際說的內容"
   TTS_PROMPT_LANG=ja
   ```

3. 將 `ja` 改成參考音訊的語言（如 `zh` 或 `en`），重啟 Bot，再用 `/say` 測試。

專案 ZIP 提供 Bot 接入程式。GPT-SoVITS、音訊及訓練權重需另外準備。未配置本機音色或本機合成失敗時，Bot 會把朗讀文字交給 Edge TTS。

## 人設切換

只有 **Discord Bot 擁有者**可以使用 `/persona`。直接執行會顯示目前人設；選擇 `character` 後會先預覽，按「確認全域切換」才生效。變更會套用到 Bot 所在的全部伺服器，伺服器內單獨設定的暱稱會保留。

- **呱呱**是新安裝的預設人設。從「祀」切回時會恢復切換前備份的名稱與頭貼。
- **祀**是本專案目前主要使用的《明日方舟：終末地》主題人設。切換後的全域名稱是「祀・緣緣莊」。請在 Bot 專案根目錄準備下列本機檔案，文字需為 UTF-8、最多 6,000 字元，頭貼需為 2 MiB 以內的 JPEG。

  ```text
  .runtime/personas/
  ├── si.txt   # 人設文字
  └── si.jpg   # 你有權使用的頭貼
  ```

  例如可在 `si.txt` 寫上「你是祀，使用自然的台灣繁體中文，語氣俐落，先回答對方的問題。」放好檔案後用 `/persona` 選「祀」並確認。保存該資料夾的 `state.json`，裡面有目前人設與恢復原外觀需要的備份。

人設決定聊天風格與 Bot 外觀。朗讀音色由 Edge TTS 或本機 GPT-SoVITS 設定決定。

