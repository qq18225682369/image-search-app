"""单端口生产模式：FastAPI 托管前端构建产物 + API。

本地开发仍用 uvicorn backend.main:app --port 8000 + npm run dev。
生产部署（Render 等）直接运行本文件：python serve.py，一个端口同时提供 API 和前端页面。
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi.staticfiles import StaticFiles  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402

from backend.main import app  # noqa: E402

FRONTEND_DIR = Path(__file__).resolve().parent / "frontend" / "out"

# 挂载 Next.js 静态导出
if FRONTEND_DIR.exists():
    app.mount("/_next", StaticFiles(directory=FRONTEND_DIR / "_next"), name="next_static")

    @app.get("/{path:path}")
    async def spa(path: str):
        full = FRONTEND_DIR / path
        if path and full.is_file():
            return FileResponse(full)
        return FileResponse(FRONTEND_DIR / "index.html")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
