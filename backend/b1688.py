"""1688 mtop 以图搜图接入（半自动 Cookie 模式）。

用户从已登录浏览器复制一次 Cookie 存入 data/1688_cookie.txt，之后后端全自动：
1. 上传图片 → imageId（mtop POST）
2. imageOfferSearchService 搜索 → 解析商品列表
签名：sign = md5(token & t & appKey & data)，token 取 _m_h5_tk 前半段。
"""
import base64
import hashlib
import json
import re
import time
from io import BytesIO
from pathlib import Path

import httpx
from PIL import Image

from .config import DATA_DIR

COOKIE_FILE = DATA_DIR / "1688_cookie.txt"
APP_KEY = "12574478"
API = "mtop.relationrecommend.wirelessrecommend.recommend"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/152.0.0.0 Safari/537.36"
REFERER = "https://air.1688.com/kapp/1688-search/pc-image-search/"

_token: str = ""
_cookies: str = ""


def set_cookie(cookie_str: str):
    """保存 Cookie 并提取 mtop token。"""
    global _token, _cookies
    _cookies = cookie_str.strip()
    COOKIE_FILE.write_text(_cookies, encoding="utf-8")
    m = re.search(r"_m_h5_tk=([^_;]+)", _cookies)
    _token = m.group(1) if m else ""
    # token 过期后 mtop 会下发新 _m_h5_tk，从响应里刷新
    return bool(_token)


def load_cookie() -> bool:
    global _token, _cookies
    if COOKIE_FILE.exists():
        return set_cookie(COOKIE_FILE.read_text(encoding="utf-8"))
    return False


def _sign(t: str, data: str) -> str:
    return hashlib.md5(f"{_token}&{t}&{APP_KEY}&{data}".encode()).hexdigest()


def _mtop_call(client: httpx.Client, data_obj: dict, method: str = "GET") -> dict:
    """带两段式 token 重试的 mtop 调用。"""
    global _token
    t = str(int(time.time() * 1000))
    data = json.dumps(data_obj, separators=(",", ":"), ensure_ascii=False)
    params = {
        "jsv": "2.7.2", "appKey": APP_KEY, "t": t,
        "sign": _sign(t, data), "api": API, "v": "2.0",
        "type": "originaljson", "timeout": "20000",
    }
    headers = {"Referer": REFERER, "User-Agent": UA, "Cookie": _cookies}
    if method == "GET":
        params["data"] = data
        r = client.get("https://h5api.m.1688.com/h5/" + API + "/2.0/", params=params, headers=headers)
    else:
        r = client.post(
            "https://h5api.m.1688.com/h5/" + API + "/2.0/",
            params=params, headers=headers,
            content=httpx.urlencode({"data": data}),
            headers_extra={"Content-Type": "application/x-www-form-urlencoded"},
        )
    # token 过期：刷新 token 后重试一次
    if "FAIL_SYS_TOKEN_EXOIRED" in r.text or "令牌过期" in r.text:
        m = re.search(r"_m_h5_tk=([^_;]+)", r.headers.get("set-cookie", ""))
        if m:
            _token = m.group(1)
            t = str(int(time.time() * 1000))
            params["t"] = t
            params["sign"] = _sign(t, data)
            if method == "GET":
                params["data"] = data
                r = client.get("https://h5api.m.1688.com/h5/" + API + "/2.0/", params=params, headers=headers)
            else:
                r = client.post(
                    "https://h5api.m.1688.com/h5/" + API + "/2.0/",
                    params=params, headers=headers,
                    content=httpx.urlencode({"data": data}),
                )
    return r.json()


def _preprocess(data: bytes) -> bytes:
    img = Image.open(BytesIO(data)).convert("RGB")
    w, h = img.size
    scale = 800 / max(w, h)
    if scale < 1:
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def _get_image_id(client: httpx.Client, image_bytes: bytes) -> str:
    """上传图片获取 imageId（mtop POST，base64 放 params）。"""
    b64 = base64.b64encode(_preprocess(image_bytes)).decode()
    data_obj = {
        "appId": 32517,
        "params": json.dumps({"imageBase64": b64}, separators=(",", ":")),
    }
    j = _mtop_call(client, data_obj, method="POST")
    return (j.get("data", {}).get("data", {}) or {}).get("imageId", "")


def search_by_image(image_bytes: bytes) -> list[dict]:
    """主入口：图片 → 1688 同款列表。"""
    global _cookies
    if not _cookies and not load_cookie():
        raise RuntimeError("未配置 1688 Cookie：请先按说明保存 Cookie")

    with httpx.Client(timeout=60, follow_redirects=True) as c:
        image_id = _get_image_id(c, image_bytes)
        if not image_id:
            raise RuntimeError("上传图片失败（Cookie 可能过期，请重新保存）")

        params_inner = {
            "beginPage": 1, "pageSize": 40,
            "method": "imageOfferSearchService",
            "searchScene": "pcImageSearch", "appName": "pctusou",
            "tab": "imageSearch", "imageId": image_id,
            "imageIdList": image_id,
            "spm": "a26352.b28411319/2508.imagesearch.upload",
            "sortType": "normal",
            "imageSessionId": f"{image_id}#{int(time.time() * 1000)}",
        }
        data_obj = {"appId": 32517, "params": json.dumps(params_inner, separators=(",", ":"), ensure_ascii=False)}
        j = _mtop_call(c, data_obj, method="GET")

    return parse_offers(j)


def parse_offers(j: dict) -> list[dict]:
    """从 mtop 响应中提取商品列表。1688 字段嵌套深，做多级兜底。"""
    items = []
    text = json.dumps(j, ensure_ascii=False)

    # mtop result 块里找 offer 数组：按常见结构多级兜底
    def walk(node):
        if isinstance(node, dict):
            if ("subject" in node or "title" in node) and ("price" in node or "priceStr" in node):
                items.append(node)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(j.get("data", {}).get("result", []))
    out = []
    for it in items:
        out.append({
            "title": it.get("subject") or it.get("title", ""),
            "price": str(it.get("priceStr") or it.get("price", "")).strip(),
            "moq": it.get("moq") or it.get("tradeQuantity", ""),
            "sales": it.get("saleCount") or it.get("soldCount", ""),
            "supplier": it.get("companyName") or it.get("seller", ""),
            "shop_url": it.get("shopUrl") or (f"https://detail.1688.com/offer/{it.get('offerId','')}.html" if it.get("offerId") else ""),
            "image_url": it.get("image") or it.get("picUrl", ""),
            "detail_url": f"https://detail.1688.com/offer/{it.get('offerId','')}.html" if it.get("offerId") else "",
        })
    if not out:
        # 兜底：把原始 JSON �下来供排查
        Path(DATA_DIR / "1688_debug.json").write_text(text[:50000], encoding="utf-8")
    return out
