"""扫描本地目录批量建索引。用法: python scripts/index_folder.py <目录>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.config import ALLOWED_EXT  # noqa: E402
from backend.embedder import get_embedder  # noqa: E402
from backend.main import _save_and_index  # noqa: E402


def main():
    if len(sys.argv) < 2:
        print("用法: python scripts/index_folder.py <图片目录>")
        sys.exit(1)
    folder = Path(sys.argv[1])
    files = [p for p in folder.iterdir() if p.suffix.lower() in ALLOWED_EXT]
    print(f"发现 {len(files)} 张图片，开始建索引...")
    ok = 0
    embedder = get_embedder()
    for i, p in enumerate(files, 1):
        try:
            _save_and_index(p.read_bytes(), p.name, source_label=folder.name)
            ok += 1
            if i % 20 == 0:
                print(f"  进度 {i}/{len(files)}")
        except Exception as e:
            print(f"  跳过 {p.name}: {e}")
    print(f"完成: 成功 {ok}/{len(files)}")


if __name__ == "__main__":
    main()
