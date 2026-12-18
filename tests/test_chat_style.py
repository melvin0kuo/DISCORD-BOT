import pytest
from utils.chat_style import CRAZY_STYLE, get_chat_style, parse_chat_style, set_chat_style

@pytest.mark.parametrize(("text", "state"), [
    ("瘋狂模式", True), ("幫我開啟瘋狂模式！", True), ("關閉瘋狂模式", False),
    ("切回正常模式", False), ("瘋狂模式是什麼？", None),
    ("他說開啟瘋狂模式", None), ("「瘋狂模式」", None),
    ("你可以幫他打開瘋狂模式嗎", None),
])
def test_style_requires_explicit_invocation(text,state):
    assert parse_chat_style(text)==state

def test_style_setting_is_opt_in_and_scoped(memory_db):
    db,_ = memory_db
    assert get_chat_style(db,"1","100") == ""
    assert set_chat_style(db,"1","100",True)
    assert get_chat_style(db,"1","100") == CRAZY_STYLE
    assert get_chat_style(db,"1","200") == ""
    assert get_chat_style(db,"2","100") == ""
    assert set_chat_style(db,"1","100",False)
    assert get_chat_style(db,"1","100") == ""


def test_unhinged_alias_uses_the_same_personal_toggle():
    assert parse_chat_style("精神錯亂模式") is True
    assert parse_chat_style("開啟精神錯亂模式") is True
    assert parse_chat_style("關閉精神錯亂模式") is False
    assert parse_chat_style("什麼是精神錯亂模式？") is None
    assert parse_chat_style("他說開啟精神錯亂模式") is None
