"""义乌购搜图集成测试 v3：用一张符合约束的合成杯子图。"""
import sys
from io import BytesIO

from PIL import Image, ImageDraw

sys.path.insert(0, ".")
from backend.yiwugo import search_by_image  # noqa: E402

# 造一张 500x500 的"杯子"风格图（符合 200-1024px 约束）
img = Image.new("RGB", (500, 500), (245, 240, 235))
d = ImageDraw.Draw(img)
d.ellipse([150, 120, 350, 380], fill=(120, 80, 60), outline=(90, 60, 40), width=8)
d.rectangle([140, 200, 160, 320], fill=(120, 80, 60))  # 把手
buf = BytesIO()
img.save(buf, format="PNG")
data = buf.getvalue()

items = search_by_image(data)
print(f"解析到 {len(items)} 条结果")
for it in items[:8]:
    print(f"- {it.title[:36]} | {it.price} | {it.moq} | {it.shop[:16]} | {it.address[:24]}")
print("详情链接样例:", items[0].detail_url if items else "无")
print("图片链接样例:", items[0].image_url[:80] if items else "无")
