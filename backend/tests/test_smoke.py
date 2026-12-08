"""后端冒烟测试：pHash 上传 → 检索全链路。"""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
from PIL import Image

from backend.embedder import embed_bytes
from backend.main import _save_and_index, app
from backend.vector_store import get_store
from fastapi.testclient import TestClient


def make_png(color: tuple, size=(64, 64)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


def test_embedder_dim_and_norm():
    v = embed_bytes(make_png((255, 0, 0)))
    assert len(v) == 64
    assert set(v) <= {0.0, 1.0}  # pHash 输出 0/1 指纹


def test_search_returns_self_top1():
    client = TestClient(app)
    data = make_png((0, 200, 0))
    r = client.post(
        "/api/images/upload",
        files=[("files", ("green.png", data, "image/png"))],
    )
    assert r.status_code == 200, r.text
    assert r.json()["indexed"] == 1
    fid = r.json()["results"][0]["file_id"]

    r2 = client.post("/api/images/search", files={"file": ("q.png", data, "image/png")})
    assert r2.status_code == 200, r2.text
    results = r2.json()["results"]
    assert results, "检索结果为空"
    assert results[0]["file_id"] == fid
    assert results[0]["score"] > 0.99


def test_different_images_higher_distance():
    client = TestClient(app)
    a = make_png((255, 255, 255), (80, 80))
    b = make_png((10, 10, 10), (100, 100))
    ra = client.post("/api/images/upload", files=[("files", ("a.png", a, "image/png"))])
    fa = ra.json()["results"][0]["file_id"]
    r = client.post("/api/images/search", files={"file": ("q.png", b, "image/png")})
    scores = {x["file_id"]: x["score"] for x in r.json()["results"]}
    assert scores[fa] < 0.99  # 黑白图相似度应低于自身匹配
