"""ORM 模型包：集中导入，确保建表时全部注册"""

from app.models.base import Base
from app.models.chat_session import ChatSession
from app.models.customer_profile import CustomerProfile
from app.models.document import Document, DocumentStatus
from app.models.document_status import InsuranceType
from app.models.message import Message
from app.models.order import Order
from app.models.parent_chunk import ParentChunk
from app.models.premium_rate import PremiumRate
from app.models.product import Product
from app.models.user import User

__all__ = [
    "Base",
    "ChatSession",
    "CustomerProfile",
    "Document",
    "DocumentStatus",
    "InsuranceType",
    "Message",
    "Order",
    "ParentChunk",
    "PremiumRate",
    "Product",
    "User",
]
