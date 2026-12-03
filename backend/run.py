"""后端启动入口

Windows 默认 ProactorEventLoop 不支持 psycopg 异步连接（LangGraph Checkpointer 依赖），
且 uvicorn 0.36+ 在 Windows 非 subprocess 模式下会强制使用 ProactorEventLoop，
因此这里手动创建 SelectorEventLoop 运行 uvicorn Server。
"""

import asyncio
import sys

import uvicorn


def main() -> None:
    config = uvicorn.Config("app.main:app", host="127.0.0.1", port=8000, loop="asyncio")
    server = uvicorn.Server(config)

    if sys.platform == "win32":
        loop = asyncio.SelectorEventLoop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(server.serve())
    else:
        server.run()


if __name__ == "__main__":
    main()
