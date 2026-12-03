"""保险险种与文档状态常量"""


class InsuranceType:
    LIFE = "life"
    CRITICAL = "critical"
    MEDICAL = "medical"
    ACCIDENT = "accident"

    ALL = (LIFE, CRITICAL, MEDICAL, ACCIDENT)
    LABELS = {
        LIFE: "寿险",
        CRITICAL: "重疾",
        MEDICAL: "医疗",
        ACCIDENT: "意外",
    }


class DocumentStatus:
    PENDING = "pending"
    PARSING = "parsing"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    DONE = "done"
    FAILED = "failed"
