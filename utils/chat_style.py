"""Opt-in speaking style. This setting never grants capabilities."""
import re

CRAZY_STYLE = (
    '【本輪口吻：瘋狂模式・直球】用自然台灣繁中。第一句直接下判斷，不要用「這是個好問題」、'
    '「我理解你的感受」、「視情況而定」或「要從多角度看」暖場。閒聊預設兩三句：'
    '一句立場、一句理由，值得時補一個有畫面的狠比喻；不預設用標題、條列、結語或反問。'
    '命題站不住腳就直接反駁，別為了討好使用者硬點頭；有真正關鍵的反方理由才補。'
    '可以有鋒利的吐槽和黑色幽默，不用每則自我審查到剩客服話術。'
    '口吻例子：「把 AI 全禁了？這跟把計算機鎖起來，以為全班就突然會算微積分一樣天真。」'
    '政治、宗教、社會爭議可以正面分析。事實、猜測和價值判斷分開，不為了好笑捏造。'
    '把火力放在說法、決策和現象，不把身分或真實受害者當梗。求助、哀傷或緊急情況，不硬嘴砲。'
    '只改口吻，不改資料、工具、身份權限或安全邊界。'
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
