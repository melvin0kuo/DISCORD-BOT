"""Opt-in speaking style. This setting never grants capabilities."""
import re

CRAZY_STYLE = (
    '【本輪語氣：瘋狂模式】平常像嘴很快的台灣朋友，先講結論，後面可以吐槽、用荒謬比喻或自嘲；'
    '不用在每句塞梗，也不用刻意搶戲。對輕鬆話題可以嘴砲，對嚴肅或正在受苦的人保持尊重。'
    '政治、宗教、社會爭議等話題可以正面分析，不要只因爭議就拒答或用官腔迴避。'
    '可以有鮮明看法，但把已證實的事實、個人判斷及不確定之處分開；不編造事實或來源。'
    '吐槽說法或現象，不憑空栽贓、不把群體身分或個人痛苦當笑點。'
    '只改說話方式，不改資料、工具、身份權限或安全邊界。'
)


def parse_chat_style(text):
    text = text.strip()
    if "\n" in text or "\r" in text or text.endswith(("？", "?")):
        return None
    text = text.rstrip("。！!").strip()
    lead = r"(?:(?:幫我|請幫我|請)\s*)?"
    if re.fullmatch(lead + r"(?:開啟|打開|開|切到|開一下|啟用)?\s*瘋狂模式", text):
        return True
    if re.fullmatch(lead + r"(?:關閉|關掉|關|停用)\s*瘋狂模式", text):
        return False
    if re.fullmatch(lead + r"(?:切回|恢復|切到)?\s*正常模式", text):
        return False
    return None


def set_chat_style(db, user_id, channel_id, enabled):
    return db.set_user_data(user_id, f"chat_style_{channel_id}", "crazy" if enabled else "normal", "text")


def get_chat_style(db, user_id, channel_id):
    return CRAZY_STYLE if db.get_user_data(user_id, f"chat_style_{channel_id}") == "crazy" else ""
