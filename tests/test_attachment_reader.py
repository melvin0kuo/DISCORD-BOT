from types import SimpleNamespace
from unittest.mock import AsyncMock
import io
import asyncio
from functools import wraps
import pytest
from utils.attachment_reader import collect_attachments, build_attachment_parts, extract_document


def run_async(test):
    @wraps(test)
    def run(*args, **kwargs):
        return asyncio.run(test(*args, **kwargs))
    return run


@run_async
async def test_reply_fetches_attachment_and_preserves_question():
    att = SimpleNamespace(filename='note.txt', content_type='text/plain', size=5,
                          read=AsyncMock(return_value=b'hello'))
    target = SimpleNamespace(attachments=[att])
    channel = SimpleNamespace(id=10, fetch_message=AsyncMock(return_value=target))
    message = SimpleNamespace(attachments=[], channel=channel,
        reference=SimpleNamespace(channel_id=10, message_id=20))
    attachments = await collect_attachments(message)
    parts = await build_attachment_parts('請摘要', attachments)
    assert parts[0]['text'] == '請摘要'
    assert 'note.txt' in parts[1]['text'] and 'hello' in parts[1]['text']
    assert '內容已截斷' not in parts[1]['text']
    channel.fetch_message.assert_awaited_once_with(20)


@run_async
async def test_cross_channel_reply_rejected():
    message = SimpleNamespace(attachments=[], channel=SimpleNamespace(id=10),
        reference=SimpleNamespace(channel_id=99, message_id=20))
    with pytest.raises(ValueError, match='同一頻道'):
        await collect_attachments(message)


@run_async
async def test_oversized_file_not_downloaded():
    att = SimpleNamespace(filename='big.txt', size=25*1024*1024, read=AsyncMock())
    parts = await build_attachment_parts('摘要', [att])
    assert '超過' in parts[1]['text']
    att.read.assert_not_awaited()


def test_office_extraction():
    from docx import Document
    from openpyxl import Workbook
    doc = Document(); doc.add_paragraph('文件測試')
    doc.add_table(rows=1, cols=1).cell(0, 0).text = '表格內容'
    data = io.BytesIO(); doc.save(data)
    assert '表格內容' in extract_document('a.docx', data.getvalue())
    book = Workbook(); book.active.append(['姓名', '分數']); book.active.append(['小明', 90])
    data = io.BytesIO(); book.save(data)
    assert '小明' in extract_document('a.xlsx', data.getvalue())


def test_pdf_without_text_is_explicit():
    from pypdf import PdfWriter
    writer = PdfWriter(); writer.add_blank_page(width=100, height=100)
    data = io.BytesIO(); writer.write(data)
    with pytest.raises(ValueError, match='文字'):
        extract_document('a.pdf', data.getvalue())


def test_big5_text_is_not_misread_as_utf16():
    assert extract_document('a.txt', '繁體中文'.encode('big5')) == '繁體中文'


def test_pdf_preserves_truncation_sentinel(monkeypatch):
    import pypdf
    from utils.attachment_reader import MAX_TEXT
    page = SimpleNamespace(extract_text=lambda: '字' * (MAX_TEXT + 100))
    monkeypatch.setattr(pypdf, 'PdfReader', lambda _: SimpleNamespace(is_encrypted=False, pages=[page]))
    assert len(extract_document('a.pdf', b'placeholder')) > MAX_TEXT

def test_spreadsheet_coordinates_preserve_empty_columns():
    from openpyxl import Workbook
    book=Workbook()
    sheet=book.active
    sheet.title="查核表"
    sheet["F27"]=5685
    stream=io.BytesIO()
    book.save(stream)
    extracted=extract_document("a.xlsx",stream.getvalue())
    assert "工作表：查核表" in extracted
    assert "F27" in extracted and "5685" in extracted
    assert "A27" not in extracted


@run_async
async def test_pdf_page_query_uses_exact_source_without_lossy_summary():
    import pymupdf
    pdf=pymupdf.open()
    pdf.new_page().insert_text((25,25),"Unrelated page.")
    pdf.new_page().insert_text((25,25),"The exact amount is 5685.")
    payload=pdf.tobytes()
    pdf.close()
    att=SimpleNamespace(filename="report.pdf",size=len(payload),content_type="application/pdf",read=AsyncMock(return_value=payload))
    summary=AsyncMock(return_value="summary")
    parts=await build_attachment_parts("請告訴我第 2 頁的金額",[att],summarize=summary)
    assert "第 2 頁" in parts[1]["text"] and "5685" in parts[1]["text"]
    assert "Unrelated page" not in parts[1]["text"]
    summary.assert_not_awaited()


@run_async
async def test_sheet_lookup_matches_sheet_and_cell_and_reports_coverage():
    from openpyxl import Workbook
    book=Workbook()
    book.active.title="11月"
    book.active["F27"]=1212
    book.create_sheet("12月")["F27"]=5685
    stream=io.BytesIO()
    book.save(stream)
    payload=stream.getvalue()
    att=SimpleNamespace(filename="sum.xlsx",size=len(payload),content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",read=AsyncMock(return_value=payload))
    parts=await build_attachment_parts("查 12月 的 F27",[att])
    assert "12月" in parts[1]["text"] and "F27" in parts[1]["text"] and "5685" in parts[1]["text"]
    assert "1212" not in parts[1]["text"]
    parts=await build_attachment_parts("查 12月 的 F9000",[att])
    assert "未擷取" in parts[1]["text"]
    assert "5685" not in parts[1]["text"]


@run_async
async def test_same_message_references_refetch_but_do_not_reparse(monkeypatch):
    from utils import attachment_reader as reader
    parser=AsyncMock(return_value="cache me")
    monkeypatch.setattr(reader,"parse_document",parser)
    network=AsyncMock(return_value=b"cache me")
    att=SimpleNamespace(id=256,filename="test.txt",size=8,content_type="text/plain",read=network)
    channel=SimpleNamespace(id=128,fetch_message=AsyncMock(return_value=SimpleNamespace(attachments=[att])))
    reply=SimpleNamespace(id=1000,author=SimpleNamespace(id=999),channel=channel,attachments=[],reference=SimpleNamespace(channel_id=128,message_id=512))
    for _ in range(2):
        bits=await reader.build_attachment_parts("定位",[*(await reader.collect_attachments(reply))])
        assert "cache me" in bits[1]["text"]
    assert channel.fetch_message.await_count==2
    network.assert_awaited_once()
    parser.assert_awaited_once()
    # A different reader must go through the download path again.
    reply.author.id=1001
    await reader.build_attachment_parts("定位",await reader.collect_attachments(reply))
    assert network.await_count==2
    # Cached text must not survive a source that can no longer be fetched.
    channel.fetch_message.side_effect=PermissionError("revoked")
    with pytest.raises(PermissionError):
        await reader.collect_attachments(reply)


@run_async
async def test_reply_without_history_permission_is_not_fetched():
    channel=SimpleNamespace(id=10, fetch_message=AsyncMock(), permissions_for=lambda _: SimpleNamespace(view_channel=True,read_message_history=False))
    message=SimpleNamespace(id=1, author=SimpleNamespace(id=2), guild=object(), attachments=[], channel=channel,
        reference=SimpleNamespace(channel_id=10, message_id=20))
    with pytest.raises(ValueError,match="歷史"):
        await collect_attachments(message)
    channel.fetch_message.assert_not_awaited()


@run_async
async def test_unknown_explicit_sheet_does_not_fall_back_to_other_sheet():
    from openpyxl import Workbook
    from utils import attachment_reader as reader
    book=Workbook()
    book.active.title="現有"
    book.active["F27"]=5685
    data=io.BytesIO()
    book.save(data)
    att=SimpleNamespace(filename="sum.xlsx",size=len(data.getvalue()),content_type="worksheet",read=AsyncMock(return_value=data.getvalue()))
    parts=await reader.build_attachment_parts("查 '不存在'!F27",[att])
    assert "工作表未擷取" in parts[1]['text']
    assert "5685" not in parts[1]['text']
