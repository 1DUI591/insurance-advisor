"""通过后端上传接口批量导入演示条款

前置：后端已启动（默认 http://localhost:8000），数据库与 Milvus 可用。
运行：backend/.venv/Scripts/python.exe scripts/upload_demo_clauses.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEMO_DIR = PROJECT_ROOT / "demo_data"
API_URL = "http://localhost:8000/api/documents"


def main() -> None:
    manifest_path = DEMO_DIR / "clauses_manifest.json"
    if not manifest_path.exists():
        sys.exit("未找到 clauses_manifest.json，请先运行 generate_demo_clauses.py")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    with httpx.Client(timeout=120) as client:
        for item in manifest:
            file_path = DEMO_DIR / item["file"]
            if not file_path.exists():
                print(f"跳过（文件不存在）: {file_path}")
                continue
            with file_path.open("rb") as file_handle:
                files = {"file": (file_path.name, file_handle, "application/pdf")}
                data = {
                    "insurance_type": item["insurance_type"],
                    "product_name": item["product_name"],
                    "clause_no": item["clause_no"],
                    "clause_version": item["clause_version"],
                    "effective_date": item["effective_date"],
                    "is_active": str(item["is_active"]).lower(),
                }
                resp = client.post(API_URL, files=files, data=data)
            print(f"{item['file']}: HTTP {resp.status_code} {resp.text[:200]}")


if __name__ == "__main__":
    main()
