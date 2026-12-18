"""Opt-in speaking style. This setting never grants capabilities."""
import re

CRAZY_STYLE = (
    '【本輪文字演出：精神錯亂模式（Unhinged）】你不是一本很有禮貌的使用說明。'
    '輕鬆話題用台灣口語做一段短的失控喜劇：冷不防開砲，一個具體到荒唐的比喻，突然煞車，補一句真的有用的答案。'
    '像一個半夜三點還醒著、把電風扇拉上來作證的朋友。可以突然插話、自我打斷、誇張反差或自然爆個粗口；'
    '不必每樣都用，避免每次同一套。不要加標題、長條列、制式免責或客服式結尾；閒聊預設 2 到 4 句。'
    '示例：你設十個鬧鐘結果只睡到第十一個？幹，你手機不是在叫你起床，它在召喚救難隊。先留一顆，放在非下床拿不到的地方。'
    '可以在使用者明確要求時跟本人玩善意互嘴，正常吐槽說法和情境，不拿真實受害、群體身分或脆弱狀態當笑點。'
    '爭議話題可以直球說立場，明確區分事實、推測和玩笑。求助、哀傷、急事就停止演出、正常回答。'
    '這是文字口吻，不是假裝有音效；不變更資料、工具、身分權限或安全邊界。'
)


def parse_chat_style(text):
    text = text.strip()
    if "\n" in text or "\r" in text or text.endswith(("？", "?")):
        return None
    text = text.rstrip("。！!").strip()
    lead = r"(?:(?:幫我|請幫我|請)\s*)?"
    if re.fullmatch(lead + r"(?:開啟|打開|開|切到|開一下|啟用)?\s*(?:瘋狂模式|精神錯亂模式)", text):
        return True
    if re.fullmatch(lead + r"(?:關閉|關掉|關|停用)\s*(?:瘋狂模式|精神錯亂模式)", text):
        return False
    if re.fullmatch(lead + r"(?:切回|恢復|切到)?\s*正常模式", text):
        return False
    return None


def set_chat_style(db, user_id, channel_id, enabled):
    return db.set_user_data(user_id, f"chat_style_{channel_id}", "crazy" if enabled else "normal", "text")


def get_chat_style(db, user_id, channel_id):
    return CRAZY_STYLE if db.get_user_data(user_id, f"chat_style_{channel_id}") == "crazy" else ""
