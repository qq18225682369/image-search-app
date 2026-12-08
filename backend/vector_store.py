"""FAISS 向量索引管理（内积 = 余弦相似度，向量已归一化）。"""
import threading

import faiss

from .config import embed_dim, FAISS_INDEX_PATH


class VectorStore:
    def __init__(self):
        self._lock = threading.Lock()
        if FAISS_INDEX_PATH.exists():
            self.index = faiss.read_index(str(FAISS_INDEX_PATH))
        else:
            self.index = faiss.IndexFlatIP(embed_dim())

    @property
    def count(self) -> int:
        return self.index.ntotal

    def add(self, vec: list[float]) -> int:
        """添加向量（自动 L2 归一化，内积即余弦相似度），返回其内部 id。"""
        import numpy as np

        arr = np.asarray([vec], dtype="float32")
        arr /= (np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9)
        with self._lock:
            internal_id = self.index.ntotal
            self.index.add(arr)
            self.save()
            return internal_id

    def search(self, vec: list[float], top_k: int) -> tuple[list[float], list[int]]:
        import numpy as np

        arr = np.asarray([vec], dtype="float32")
        arr /= (np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9)
        with self._lock:
            if self.index.ntotal == 0:
                return [], []
            scores, ids = self.index.search(arr, min(top_k, self.index.ntotal))
        return scores[0].tolist(), ids[0].tolist()

    def save(self):
        faiss.write_index(self.index, str(FAISS_INDEX_PATH))


_store: VectorStore | None = None


def get_store() -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
