"""FastAPI 应用入口"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.agents.checkpointer import close_checkpointer, init_checkpointer
from app.agents.graph import get_compiled_graph, reset_compiled_graph
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.models.base import Base, engine
from app.rag.store import VectorStore
from app.routers import auth, chat, documents, health, orders, products, sessions
from app.services.seed_service import seed_premium_rates, seed_products

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 数据库：校验/创建表结构并写入演示费率；暂不可用时允许启动
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            # 轻量迁移：为既有库补充 user_id 列（新库由 create_all 直接建好）
            if engine.dialect.name == "postgresql":
                await conn.execute(
                    text("ALTER TABLE sessions ADD COLUMN IF NOT EXISTS user_id INTEGER")
                )
                await conn.execute(
                    text("ALTER TABLE orders ADD COLUMN IF NOT EXISTS user_id INTEGER")
                )
                await conn.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS ix_sessions_user_id ON sessions (user_id)"
                    )
                )
                await conn.execute(
                    text("CREATE INDEX IF NOT EXISTS ix_orders_user_id ON orders (user_id)")
                )
        await seed_premium_rates()
        await seed_products()
        logger.info("数据库表结构校验完成")
    except Exception:
        logger.warning("数据库连接失败，跳过建表（请确认 docker compose 已启动）", exc_info=True)

    # LangGraph Checkpointer（PostgreSQL 长期记忆）
    try:
        await init_checkpointer()
        reset_compiled_graph()
        get_compiled_graph()
    except Exception:
        logger.warning("Checkpointer 初始化失败，会话长期记忆不可用", exc_info=True)

    # Milvus 四个险种 Collection
    try:
        await asyncio.to_thread(VectorStore().ensure_collections)
        logger.info("Milvus Collection 校验完成")
    except Exception:
        logger.warning("Milvus 初始化失败（请确认 docker compose 已启动）", exc_info=True)

    yield

    try:
        await close_checkpointer()
    except Exception:
        logger.warning("Checkpointer 关闭失败", exc_info=True)
    await engine.dispose()


settings = get_settings()

app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(sessions.router)
app.include_router(chat.router)
app.include_router(products.router)
app.include_router(orders.router)
