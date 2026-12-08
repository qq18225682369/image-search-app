# 以图搜图工作台

上传一张图，在自有图库中找出最相似的图片。

## 技术栈

- **后端**：FastAPI + FAISS 向量检索 + SQLite 元数据
- **嵌入器**：默认 pHash 感知哈希（零模型下载）；可切换 CLIP 语义向量
- **前端**：Next.js + Tailwind 工作台

## 启动

```bash
# 后端 (端口 8000)
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --port 8000

# 前端 (端口 3000)
cd frontend && npm install && npm run dev
```

打开 http://localhost:3000 使用工作台。

## 使用方式

- 拖入 **1 张图** → 以图搜图，返回最相似的图和相似度
- 拖入 **多张图** → 批量入库建索引
- 命令行批量建索引：`python scripts/index_folder.py <图片目录>`

## 切换到 CLIP 语义搜索（可选）

1. `backend/config.py` 中改 `EMBEDDER_BACKEND = "clip"`
2. `pip install torch transformers`（取消 requirements.txt 对应注释）
3. 首次运行自动下载 ~350MB 权重，此后离线可用

> 切换前需删除 `data/faiss.index` 和 `data/app.db`（两种向量不兼容）。
