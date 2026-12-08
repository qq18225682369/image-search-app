"""图像向量化：pHash（默认，零下载）/ CLIP（可选，配置切换）。"""
from io import BytesIO

import numpy as np
from PIL import Image

from .config import CLIP_MODEL_NAME, EMBEDDER_BACKEND, PHASH_DIM

_allowed = ("phash", "clip")
if EMBEDDER_BACKEND not in _allowed:
    raise ValueError(f"EMBEDDER_BACKEND 必须是 {_allowed} 之一")


class PhashEmbedder:
    """感知哈希：0 依赖模型下载，适合查重/找同图。"""

    dim = PHASH_DIM

    def embed(self, img: Image.Image) -> list[float]:
        # 经典 pHash: 缩到 32x32 灰度 → DCT → 取左上 8x8 低频 → 与中值比大小
        img = img.convert("L").resize((32, 32), Image.LANCZOS)
        px = np.asarray(img, dtype="float64")
        dct = _dct2(px)
        low = dct[:8, :8].flatten()
        med = np.median(low[1:])  # 排除 DC 分量
        return (low > med).astype("float32").tolist()


class ClipEmbedder:
    """CLIP 语义向量：首次使用时自动下载权重 (~350MB)。"""

    dim = 512

    def __init__(self):
        import torch
        from transformers import CLIPModel, CLIPProcessor

        self._torch = torch
        self.model = CLIPModel.from_pretrained(CLIP_MODEL_NAME)
        self.processor = CLIPProcessor.from_pretrained(CLIP_MODEL_NAME)
        self.model.eval()

    def embed(self, img: Image.Image) -> list[float]:
        inputs = self.processor(images=img.convert("RGB"), return_tensors="pt")
        with self._torch.no_grad():
            feat = self.model.get_image_features(**inputs)
        return self._torch.nn.functional.normalize(feat, dim=-1)[0].tolist()


def _dct2(a: np.ndarray) -> np.ndarray:
    """纯 numpy 的 2D DCT-II（正交归一），避免引入 scipy。"""
    n = a.shape[0]
    # DCT-II 矩阵
    k = np.arange(n)[:, None]
    i = np.arange(n)[None, :]
    mat = np.cos(np.pi * (2 * i + 1) * k / (2 * n)) * np.sqrt(2 / n)
    mat[0, :] /= np.sqrt(2)
    return mat @ a @ mat.T


_embedder = None


def get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = ClipEmbedder() if EMBEDDER_BACKEND == "clip" else PhashEmbedder()
    return _embedder


def embed_bytes(data: bytes) -> list[float]:
    img = Image.open(BytesIO(data))
    return get_embedder().embed(img)
