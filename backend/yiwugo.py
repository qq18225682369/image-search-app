"""义乌购(img.yiwugo.com)以图搜图接入。

浏览器实测流程（2026-12，免登录）：
- POST https://img.yiwugo.com/search.html?cpage=1&imageRetrievalMethod=fg_clip2
- Content-Type: application/x-www-form-urlencoded
- 表单字段 file = 图片原始字节的 base64（requests quote_plus 自动把 = 编码为 %3D）
- 图片约束：200-1024px、仅 jpg/png、<=2MB、去掉 EXIF 旋转
- 结果：POST 响应即结果页 HTML，价格拆在两个 <font> 里
注意：非官方接口，字段可能随网站改版变化。
"""
import base64
import re
from dataclasses import dataclass
from io import BytesIO

import httpx
from PIL import Image

SEARCH_URL = "https://img.yiwugo.com/search.html"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


@dataclass
class YiwugoItem:
    title: str
    price: str
    moq: str  # 起购量
    shop: str
    address: str
    detail_url: str
    image_url: str


def _preprocess(data: bytes) -> bytes:
    """约束预处理：去 EXIF 旋转、最长边压到 800px、转 JPEG。"""
    img = Image.open(BytesIO(data)).convert("RGB")
    w, h = img.size
    scale = 800 / max(w, h)
    if scale < 1:
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def search_by_image(image_bytes: bytes) -> list[YiwugoItem]:
    """上传图片搜索义乌购同款，返回解析后的商品列表。"""
    payload = _preprocess(image_bytes)
    b64 = base64.b64encode(payload).decode()
    r = httpx.post(
        f"{SEARCH_URL}?cpage=1&imageRetrievalMethod=fg_clip2",
        data={"code": b64},  # 实测字段名是 code（页面 imgFormInput），非 file
        headers={
            "Referer": SEARCH_URL,
            "Origin": "https://img.yiwugo.com",
            "User-Agent": UA,
        },
        timeout=60,
        follow_redirects=True,
    )
    r.raise_for_status()
    if "product/detail" not in r.text:
        # 调试：保存异常响应
        import pathlib
        pathlib.Path("data").mkdir(exist_ok=True)
        pathlib.Path("data/yw_debug.html").write_text(r.text, encoding="utf-8")
    return parse_results(r.text)


def parse_results(html: str) -> list[YiwugoItem]:
    """按实测卡片结构解析：div.pro_list_product_img 为一个商品卡片。"""
    items: list[YiwugoItem] = []
    blocks = re.split(r'<div class="pro_list_product_img\s*"', html)
    for block in blocks[1:]:
        id_m = re.search(r"product/detail/(\d+)\.html", block)
        if not id_m:
            continue
        title_m = re.search(r'class="product_a"[^>]*title="([^"]+)"', block)
        img_m = re.search(r'<img[^>]*src="(http[^"]+)"', block)
        # 价格：span.price 的文本内容（8.50 元 / 价格联系商家）
        price_block_m = re.search(r'<span class="price">(.*?)</span>', block, re.S)
        price = ""
        if price_block_m:
            text = re.sub(r"<[^>]+>", "", price_block_m.group(1)).strip()
            price = text if text else ""
        moq_m = re.search(r"(\d+)\s*([个件只包盒支]*)起购", block)
        shop_m = re.search(r'/hu/[^"]+\.html"[^>]*title="([^"]+)"|/hu/[^"]+\.html"[^>]*>([^<]+)<', block)
        addr_m = re.search(r"(义乌国际商贸城[^<]{2,40}|浙江[^<]{5,40})", block)
        items.append(YiwugoItem(
            title=(title_m.group(1) if title_m else "").strip(),
            price=price,
            moq=f"{moq_m.group(1)}{moq_m.group(2)}起购" if moq_m else "",
            shop=(shop_m.group(1) or shop_m.group(2) or "").strip() if shop_m else "",
            address=addr_m.group(1).strip() if addr_m else "",
            detail_url=f"https://www.yiwugo.com/product/detail/{id_m.group(1)}.html",
            image_url=(img_m.group(1).replace("http://", "https://") if img_m else ""),
        ))
    # 按商品 id 去重
    seen: set[str] = set()
    unique = []
    for it in items:
        if it.detail_url not in seen:
            seen.add(it.detail_url)
            unique.append(it)
    return unique
