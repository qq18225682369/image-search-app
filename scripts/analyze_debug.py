"""看真实卡片的 class 写法。"""
import re

html = open("data/yw_debug2.html", encoding="utf-8").read()
i = html.find("product/detail")
print(html[max(0, i - 400):i + 600])
