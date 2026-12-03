"""子块 ID 生成"""

import uuid


def new_child_id() -> str:
    return uuid.uuid4().hex
