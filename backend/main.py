"""以图搜图 FastAPI 后端。"""
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .config import ALLOWED_EXT, UPLOAD_DIR, embed_dim
from .db import get_file, insert_image
from .embedder import embed_bytes
from .routers import health
from .vector_store import get_store

app = FastAPI(title="以图搜图", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://192.168.1.12:3000",  # 内网同事访问
        "http://192.168.1.12:8000",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)


def _save_and_index(data: bytes, filename: str, source_label: str) -> dict:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, f"不支持的图片格式: {ext}")

    vec = embed_bytes(data)
    vector_id = get_store().add(vec)

    file_id = insert_image(filename, ext, source_label, vector_id)
    (UPLOAD_DIR / f"{file_id}{ext}").write_bytes(data)
    return {"file_id": file_id, "filename": filename}


@app.post("/api/images/upload")
async def upload_images(
    files: list[UploadFile] = File(...),
    source_label: str = Query(""),
):
    """批量上传图片建立图库。"""
    results = []
    for f in files:
        data = await f.read()
        try:
            results.append(_save_and_index(data, f.filename or "unnamed", source_label))
        except HTTPException:
            raise
        except Exception as e:
            results.append({"file_id": None, "filename": f.filename, "error": str(e)})
    return {"indexed": sum(1 for r in results if r.get("file_id")), "results": results}


@app.post("/api/images/search")
async def search(file: UploadFile = File(...), top_k: int = 12):
    """以图搜图：返回最相似的 top_k 张图。"""
    data = await file.read()
    vec = embed_bytes(data)
    scores, ids = get_store().search(vec, top_k)

    results = []
    # vector_id 与库中存储顺序一一对应；用 SQLite 向量 id 映射回 file_id
    import sqlite3
    from .db import get_conn

    by_vector_id = {
        row[0]: row[1]
        for row in get_conn().execute("SELECT vector_id, file_id FROM images").fetchall()
    }
    for score, vid in zip(scores, ids):
        file_id = by_vector_id.get(vid)
        if file_id:
            results.append({"file_id": file_id, "score": round(score, 4)})
    return {"query_filename": file.filename, "results": results}


@app.post("/api/yiwugo/search")
async def yiwugo_search(file: UploadFile = File(...)):
    """以图搜义乌购同款商品（免登录网页接口）。"""
    data = await file.read()
    from . import yiwugo
    try:
        items = yiwugo.search_by_image(data)
    except Exception as e:
        raise HTTPException(502, f"义乌购搜索失败: {e}")
    return {
        "count": len(items),
        "results": [it.__dict__ for it in items],
    }


# 1688 半自动搜款结果暂存（内存级，重启清空）
_yw1688_results: list[dict] = []
_yw1688_query: str = ""


# 1688 mtop 直连搜索（Cookie 模式）
@app.post("/api/1688/search")
async def search_1688(file: UploadFile = File(...)):
    """上传图片 → 1688 mtop 同款搜索。需先 POST /api/1688/cookie 保存登录 Cookie。"""
    data = await file.read()
    from . import b1688
    try:
        results = b1688.search_by_image(data)
    except RuntimeError as e:
        raise HTTPException(503, str(e))
    except Exception as e:
        raise HTTPException(502, f"1688 搜索失败: {e}")
    return {"count": len(results), "results": results}


@app.post("/api/1688/cookie")
async def save_1688_cookie(request: dict):
    """保存从浏览器复制的 1688 登录 Cookie。body: {"cookie": "..."}"""
    from . import b1688
    ok = b1688.set_cookie(request.get("cookie", ""))
    if not ok:
        raise HTTPException(400, "Cookie 中未找到 _m_h5_tk，请复制完整 Cookie")
    return {"ok": True}


@app.post("/api/1688/results")
async def save_1688_results(payload: dict):
    """浏览器 Agent 抓取 1688 结果后回灌。payload: {query, results:[...]}"""
    global _yw1688_results, _yw1688_query
    _yw1688_results = payload.get("results", [])
    _yw1688_query = payload.get("query", "")
    return {"saved": len(_yw1688_results)}


@app.get("/api/1688/results")
async def get_1688_results():
    return {"query": _yw1688_query, "results": _yw1688_results}


@app.get("/api/images/{file_id}")
async def get_image(file_id: str):
    meta = get_file(file_id)
    if not meta:
        raise HTTPException(404, "图片不存在")
    return {
        "file_id": meta["file_id"],
        "filename": meta["filename"],
        "source_label": meta["source_label"],
        "url": f"/api/images/{meta['file_id']}/raw",
    }


@app.get("/api/images/{file_id}/raw")
async def get_image_raw(file_id: str):
    meta = get_file(file_id)
    if not meta:
        raise HTTPException(404, "图片不存在")
    path = UPLOAD_DIR / f"{meta['file_id']}{meta['ext']}"
    if not path.exists():
        raise HTTPException(404, "文件缺失")
    return FileResponse(path)
