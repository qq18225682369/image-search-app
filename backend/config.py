"""应用配置。"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
FAISS_INDEX_PATH = DATA_DIR / "faiss.index"
DB_PATH = DATA_DIR / "app.db"

# 嵌入器选择: "phash"(零下载) | "clip"(需下载 ~350MB 权重)
EMBEDDER_BACKEND = "phash"

CLIP_MODEL_NAME = "openai/clip-vit-base-p32"
CLIP_EMBED_DIM = 512
PHASH_DIM = 64  # 8x8 DCT 感知哈希


def embed_dim() -> int:
    return CLIP_EMBED_DIM if EMBEDDER_BACKEND == "clip" else PHASH_DIM
TOP_K = 12

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}

for d in (DATA_DIR, UPLOAD_DIR):
    d.mkdir(parents=True, exist_ok=True)
