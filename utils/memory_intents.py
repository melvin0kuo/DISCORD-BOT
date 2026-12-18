"""A narrow, high-precision natural language shortcut for explicit memory actions."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class MemoryIntent:
    action: str
    key: str = ""
    value: str = ""

_KEY = r"(?P<key>[^，,。！!？?：:=\r\n]{1,60}?)"
_VALUE = r"(?P<value>[^\r\n]{1,600})"
_LEAD = r"(?:(?:麻煩|請|幫我|請幫我)\s*)?"
_ASK = (
    rf"(?:你)?記得\s*我的?{_KEY}\s*嗎",
    rf"我(?:的)?{_KEY}\s*(?:是什麼|是甚麼|是什麽)",
)
_WRITE = (
    rf"{_LEAD}記住\s*[，,：:]?\s*我(?:的)?{_KEY}\s*(?:是|為|=|：|:)\s*{_VALUE}",
    rf"(?:{_LEAD}(?:把)?|更正(?:一下)?[，,:：]?\s*)我(?:的)?{_KEY}\s*(?:改成|改為|更正為)\s*{_VALUE}",
)

def parse_memory_intent(text: str):
    raw = text.strip()
    if not raw or "\n" in raw or "\r" in raw or raw.startswith((">", "'", '"', "「", "『", "“", chr(96))):
        return None
    text = raw.rstrip("。！!？?").strip()
    for expression in _ASK:
        if match := re.fullmatch(expression,text):
            key = match['key'].strip()
            if key:
                return MemoryIntent("get",key)
    if raw.endswith(("？","?")):
        return None
    for expression in _WRITE:
        if match := re.fullmatch(expression,text):
            key,value = match['key'].strip(),match['value'].strip()
            if key and value and not value.endswith(("什麼","甚麼","什麽","好嗎","可以嗎","嗎")):
                return MemoryIntent("set",key,value)
    if match := re.fullmatch(rf"{_LEAD}(?:忘記|刪除)\s*我的{_KEY}",text):
        key = match['key'].strip()
        if key and not key.endswith(("是什麼","是甚麼","是什麽","嗎","好嗎","可以嗎")):
            return MemoryIntent("forget",key)
    if re.fullmatch(rf"{_LEAD}(?:清空|清除)(?:這個|本|這個頻道的|本頻道的|我在這個頻道的)(?:所有)?記憶",text):
        return MemoryIntent("confirm_clear")
    return None
