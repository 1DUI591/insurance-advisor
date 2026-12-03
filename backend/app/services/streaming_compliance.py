"""SSE 流式输出的合规过滤：按句校验，逐句放行

- 完整句子通过规则检测后才输出；
- 软性绝对化表述在输出前确定性替换；
- 命中硬性禁语立即停止输出，由最终合规节点改写/阻断并通过 replace 事件纠正。
禁语均为短词且不含句读符号，因此不会跨句拼接。
"""

from __future__ import annotations

import re

from app.agents.compliance.rules import has_hard_banned, sanitize_soft_phrases

_SENTENCE_END = re.compile(r"[。！？!?；;\n]")


class StreamingComplianceFilter:
    def __init__(self) -> None:
        self._pending = ""
        self.violated = False

    def feed(self, text: str) -> str:
        """接收生成片段，返回可安全输出的完整句子内容"""
        if not text or self.violated:
            return ""

        self._pending += text
        output: list[str] = []
        while True:
            match = _SENTENCE_END.search(self._pending)
            if match is None:
                break
            sentence = self._pending[: match.end()]
            self._pending = self._pending[match.end() :]
            sanitized = sanitize_soft_phrases(sentence)
            if has_hard_banned(sanitized):
                self.violated = True
                return "".join(output)
            output.append(sanitized)
        return "".join(output)

    def flush(self) -> str:
        """生成结束时输出剩余内容；已违规时不再输出"""
        if self.violated:
            self._pending = ""
            return ""
        remaining = sanitize_soft_phrases(self._pending)
        self._pending = ""
        if has_hard_banned(remaining):
            self.violated = True
            return ""
        return remaining
