"""文档解析：PDF 优先走 MinerU 服务，不可用时回退 PyPDFLoader；DOCX/PPTX 专用解析"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.core.exceptions import BizException, ErrorCode

logger = logging.getLogger(__name__)

SUPPORTED_FILE_TYPES = ("pdf", "docx", "pptx")


async def parse_document(file_path: Path, file_type: str) -> str:
    """解析文档为带结构层级的 Markdown/文本"""
    file_type = file_type.lower().lstrip(".")

    if file_type == "pdf":
        markdown = await _parse_with_mineru(file_path)
        if markdown:
            return markdown
        logger.info("MinerU 不可用，回退 PyPDFLoader: %s", file_path.name)
        return await asyncio.to_thread(_parse_with_pypdf, file_path)

    if file_type == "docx":
        return await asyncio.to_thread(_parse_with_docx, file_path)

    if file_type == "pptx":
        return await asyncio.to_thread(_parse_with_pptx, file_path)

    raise BizException(ErrorCode.INVALID_FILE_TYPE, f"不支持的文件类型: {file_type}")


async def _parse_with_mineru(file_path: Path) -> str | None:
    """调用 MinerU FastAPI 服务（POST /file_parse），失败返回 None 由调用方回退"""
    settings = get_settings()
    url = f"{settings.mineru_api_url.rstrip('/')}/file_parse"
    headers = (
        {"Authorization": f"Bearer {settings.mineru_api_key}"}
        if settings.mineru_api_key
        else None
    )

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(600.0, connect=5.0)) as client:
            with file_path.open("rb") as file_handle:
                files = {"files": (file_path.name, file_handle, "application/pdf")}
                data = {
                    "backend": "pipeline",
                    "return_md": "true",
                    "return_content_list": "true",
                    "lang_list": "ch",
                    "table_enable": "true",
                    "formula_enable": "false",
                }
                resp = await client.post(url, files=files, data=data, headers=headers)

        if resp.status_code != 200:
            logger.warning("MinerU 返回异常状态 %s: %s", resp.status_code, resp.text[:200])
            return None

        payload = resp.json()
        results = payload.get("results") or {}
        entry = results.get(file_path.name)
        if entry is None and results:
            entry = next(iter(results.values()))
        if not entry:
            logger.warning("MinerU 返回结果为空: %s", file_path.name)
            return None

        return entry.get("md_content") or _content_list_to_text(entry.get("content_list"))
    except Exception:
        logger.warning("MinerU 解析异常，将回退 PyPDFLoader", exc_info=True)
        return None


def _content_list_to_text(content_list: object) -> str:
    """MinerU content_list 兜底转换"""
    if not isinstance(content_list, list):
        return ""
    lines: list[str] = []
    for item in content_list:
        if isinstance(item, dict):
            text = item.get("text") or item.get("content")
            if text:
                lines.append(str(text))
        elif isinstance(item, str):
            lines.append(item)
    return "\n\n".join(lines)


def _parse_with_pypdf(file_path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(file_path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(page.strip() for page in pages if page.strip())


def _parse_with_docx(file_path: Path) -> str:
    from docx import Document as DocxDocument

    document = DocxDocument(str(file_path))
    lines: list[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        style_name = (paragraph.style.name or "").lower()
        if "heading" in style_name:
            level = 1
            for char in style_name:
                if char.isdigit():
                    level = int(char)
                    break
            lines.append(f"{'#' * level} {text}")
        else:
            lines.append(text)
    return "\n\n".join(lines)


def _parse_with_pptx(file_path: Path) -> str:
    from pptx import Presentation

    presentation = Presentation(str(file_path))
    parts: list[str] = []
    for page_no, slide in enumerate(presentation.slides, start=1):
        texts = [
            shape.text.strip()
            for shape in slide.shapes
            if hasattr(shape, "text") and shape.text and shape.text.strip()
        ]
        if texts:
            parts.append(f"## 第 {page_no} 页\n" + "\n".join(texts))
    return "\n\n".join(parts)
