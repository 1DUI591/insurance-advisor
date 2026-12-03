"""结构感知切分：按条款结构切出父块，再在父块内滑窗切出子块

父子块设计：
- 父块 = 完整的条款条目/章节（保留语义完整性），存 PostgreSQL
- 子块 = 父块内固定长度 + overlap 的窗口，向量化入 Milvus，负责召回
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
# 仅“第X条/章/节”作为条款边界；“一、二、”等为条内子项，不切分
_CLAUSE_RE = re.compile(r"^(第[一二三四五六七八九十百千零〇\d]+[条章节])\s*(.*)$")

_PRODUCT_RE = re.compile(r"产品名称[:：]\s*(\S[^\n]*)")
_CLAUSE_NO_RE = re.compile(r"(?:条款编号|条款号)[:：]\s*([A-Za-z0-9\-]+)")
_VERSION_RE = re.compile(r"版本(?:号)?[:：]\s*([^\s\n]+)")
_DATE_RE = re.compile(r"生效日期[:：]\s*(\d{4})[年\-/](\d{1,2})[月\-/](\d{1,2})日?")


@dataclass
class ParentChunk:
    """父块：一条完整条款/章节"""

    index: int
    heading: str
    content: str
    children: list[str] = field(default_factory=list)


def _is_boundary(line: str) -> tuple[bool, str]:
    """判断一行是否为章节/条款边界，返回 (是否边界, 标题)"""
    heading_match = _HEADING_RE.match(line)
    if heading_match:
        return True, heading_match.group(2).strip()
    clause_match = _CLAUSE_RE.match(line)
    if clause_match:
        return True, clause_match.group(0).strip()
    return False, ""


def _split_sections(markdown: str) -> list[tuple[str, str]]:
    """按标题/条款边界切分为 (标题, 内容) 段"""
    sections: list[tuple[str, str]] = []
    heading = ""
    buffer: list[str] = []

    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        is_boundary, new_heading = _is_boundary(line)
        if is_boundary:
            if any(item.strip() for item in buffer):
                sections.append((heading, "\n".join(buffer).strip()))
            heading = new_heading
            buffer = [line]
        else:
            buffer.append(line)

    if any(item.strip() for item in buffer):
        sections.append((heading, "\n".join(buffer).strip()))

    # 丢弃过短的噪声块（页眉页脚、孤立标点等）
    return [(title, text) for title, text in sections if len(text.strip()) >= 20]


def _split_long_section(
    heading: str, content: str, max_size: int
) -> list[tuple[str, str]]:
    """超长章节按段落聚合拆分为多个父块，避免父块过大"""
    if len(content) <= max_size:
        return [(heading, content)]

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", content) if p.strip()]
    parts: list[str] = []
    buffer: list[str] = []
    size = 0

    for paragraph in paragraphs:
        if buffer and size + len(paragraph) > max_size:
            parts.append("\n\n".join(buffer))
            buffer = []
            size = 0
        buffer.append(paragraph)
        size += len(paragraph)

    if buffer:
        parts.append("\n\n".join(buffer))
    return [(heading, part) for part in parts]


def _split_children(content: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """父块内滑窗切子块"""
    if len(content) <= chunk_size:
        return [content]

    step = max(1, chunk_size - chunk_overlap)
    children: list[str] = []
    start = 0
    while start < len(content):
        end = min(start + chunk_size, len(content))
        piece = content[start:end].strip()
        if piece:
            children.append(piece)
        if end >= len(content):
            break
        start += step
    return children


def split_document(
    markdown: str,
    chunk_size: int = 400,
    chunk_overlap: int = 80,
    max_parent_size: int = 1800,
) -> list[ParentChunk]:
    """将解析后的条款文本切分为父子块列表"""
    parents: list[ParentChunk] = []
    index = 0
    for heading, content in _split_sections(markdown):
        for _, part in _split_long_section(heading, content, max_parent_size):
            children = _split_children(part, chunk_size, chunk_overlap)
            parents.append(
                ParentChunk(index=index, heading=heading, content=part, children=children)
            )
            index += 1
    return parents


def extract_metadata(markdown: str) -> dict:
    """从条款文本提取元数据；缺失字段返回 None，由上传表单补全"""
    metadata: dict = {
        "product_name": None,
        "clause_no": None,
        "clause_version": None,
        "effective_date": None,
    }

    if match := _PRODUCT_RE.search(markdown):
        metadata["product_name"] = match.group(1).strip()
    if match := _CLAUSE_NO_RE.search(markdown):
        metadata["clause_no"] = match.group(1).strip()
    if match := _VERSION_RE.search(markdown):
        metadata["clause_version"] = match.group(1).strip()
    if match := _DATE_RE.search(markdown):
        year, month, day = (int(item) for item in match.groups())
        try:
            metadata["effective_date"] = date(year, month, day)
        except ValueError:
            metadata["effective_date"] = None

    return metadata
