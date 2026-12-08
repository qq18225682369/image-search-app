"use client";

import { useCallback, useRef, useState } from "react";

interface SearchHit {
  file_id: string;
  score: number;
}

interface SourceItem {
  title: string;
  price: string;
  moq: string;
  shop: string;
  address: string;
  detail_url: string;
  image_url: string;
}

interface B1688Item {
  title: string;
  price: string;
  moq: string;
  sales: string;
  supplier: string;
  shop_url: string;
  image_url: string;
  detail_url: string;
}

const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function Home() {
  const [queryUrl, setQueryUrl] = useState<string | null>(null);
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [ygItems, setYgItems] = useState<SourceItem[]>([]);
  const [b1688Items, setB1688Items] = useState<B1688Item[]>([]);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [tab, setTab] = useState<"yiwugo" | "1688">("1688");
  const [cookieInput, setCookieInput] = useState(false);
  const [cookieVal, setCookieVal] = useState("");
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const search = useCallback(async (file: File) => {
    setBusy(true);
    setMessage(null);
    setQueryUrl(URL.createObjectURL(file));
    setYgItems([]);
    setB1688Items([]);
    try {
      const fd = new FormData();
      fd.append("file", file);
      // 并行：1688 直连 + 义乌购
      const [r1688, ryg] = await Promise.allSettled([
        fetch(`${API}/api/1688/search`, { method: "POST", body: fd }),
        fetch(`${API}/api/yiwugo/search`, { method: "POST", body: fd }),
      ]);
      if (r1688.status === "fulfilled" && r1688.value.ok) {
        const j = await r1688.value.json();
        setB1688Items(j.results);
        setTab("1688");
      } else if (r1688.status === "fulfilled" && r1688.value.status === 503) {
        const e = await r1688.value.json();
        setMessage(e.detail || "1688 未配置 Cookie");
        setCookieInput(true);
      } else if (r1688.status === "fulfilled") {
        setMessage("1688 搜索失败，请稍后重试");
      }
      if (ryg.status === "fulfilled" && ryg.value.ok) {
        setYgItems((await ryg.value.json()).results);
      }
    } catch (e) {
      setMessage(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }, []);

  const searchYiwugo = useCallback(async (file: File) => {
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`${API}/api/yiwugo/search`, { method: "POST", body: fd });
      if (res.ok) setYgItems((await res.json()).results);
    } catch {
      /* 义乌购失败不影响主流程 */
    }
  }, []);

  const handleFiles = useCallback(
    (files: File[]) => {
      if (files.length === 1) {
        search(files[0]);
        searchYiwugo(files[0]);
      } else if (files.length > 1) {
        setBusy(true);
        setMessage(null);
        const fd = new FormData();
        fd.append("source_label", "");
        for (const f of files) fd.append("files", f);
        fetch(`${API}/api/images/upload`, { method: "POST", body: fd })
          .then((r) => r.json())
          .then((j) => setMessage(`已入库 ${j.indexed} 张图片`))
          .finally(() => setBusy(false));
      }
    },
    [search, searchYiwugo]
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      handleFiles(Array.from(e.dataTransfer.files).filter((f) => f.type.startsWith("image/")));
    },
    [handleFiles]
  );

  const saveCookie = useCallback(async () => {
    setBusy(true);
    try {
      const res = await fetch(`${API}/api/1688/cookie`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cookie: cookieVal }),
      });
      if (res.ok) {
        setCookieInput(false);
        setMessage("✅ Cookie 已保存，重新上传图片即可搜索 1688");
      } else {
        const e = await res.json();
        setMessage(e.detail || "Cookie 保存失败");
      }
    } finally {
      setBusy(false);
    }
  }, [cookieVal]);

  const load1688 = useCallback(() => {
    // 直接打开 1688 官方以图搜图页（已登录浏览器内自行上传查询图）
    window.open("https://air.1688.com/kapp/1688-search/pc-image-search/", "_blank");
  }, []);

  return (
    <div className="min-h-screen bg-[#f5f6f7] text-[#333]">
      {/* 顶栏 */}
      <header className="border-b border-[#e5e6e8] bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3">
          <span className="text-lg font-semibold">搜货工作台</span>
          <span className="text-xs text-gray-400">内部工具</span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-6">
        {/* 上传区 */}
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          onClick={() => inputRef.current?.click()}
          className={`rounded border border-dashed bg-white px-6 py-10 text-center transition-colors ${
            dragging ? "border-[#ff4d00] bg-[#fff7f2]" : "border-gray-300 hover:border-gray-400"
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept="image/*"
            multiple
            hidden
            onChange={(e) => {
              if (e.target.files?.length) handleFiles(Array.from(e.target.files));
              e.target.value = "";
            }}
          />
          {busy ? (
            <p className="text-sm text-gray-500">处理中，请稍候…</p>
          ) : (
            <>
              <p className="text-sm">点击或拖拽图片上传</p>
              <p className="mt-1 text-xs text-gray-400">单张图：搜索同款 · 多张图：批量入库留存</p>
            </>
          )}
        </div>

        {message && <p className="mt-3 rounded bg-[#fffbe6] px-3 py-2 text-sm text-[#ad6800]">{message}</p>}

        {/* 查询图 */}
        {queryUrl && (
          <div className="mt-5 flex items-center gap-4 rounded border border-[#e5e6e8] bg-white p-4">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={queryUrl} alt="查询图" className="h-20 w-20 rounded object-cover" />
            <div>
              <p className="text-sm font-medium">查询图</p>
              <p className="mt-1 text-xs text-gray-400">
                1688 同款需在对话中发起；义乌购结果已自动返回
              </p>
            </div>
          </div>
        )}

        {/* Tab 切换 */}
        {(ygItems.length > 0 || b1688Items.length > 0 || hits.length > 0 || queryUrl) && (
          <div className="mt-5 border-b border-[#e5e6e8]">
            <div className="flex gap-6 text-sm">
              {(
                [
                  ["1688", "1688 同款"],
                  ["yiwugo", "义乌购货源"],
                ] as const
              ).map(([k, label]) => (
                <button
                  key={k}
                  onClick={() => setTab(k)}
                  className={`-mb-px border-b-2 pb-2 ${
                    tab === k ? "border-[#ff4d00] font-medium text-[#ff4d00]" : "border-transparent text-gray-500"
                  }`}
                >
                  {label}
                  {k === "1688" && b1688Items.length > 0 && ` (${b1688Items.length})`}
                  {k === "yiwugo" && ygItems.length > 0 && ` (${ygItems.length})`}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* 1688 Tab */}
        {(tab === "1688" || false) && (
          <section className="mt-4">
            {b1688Items.length === 0 ? (
              <div className="rounded border border-[#e5e6e8] bg-white p-8 text-center">
                {cookieInput ? (
                  <>
                    <p className="text-sm font-medium">首次使用：导入 1688 登录 Cookie</p>
                    <p className="mt-2 text-xs text-gray-500">
                      浏览器打开 1688 并登录 → F12 → Network 刷新 → 任选一条请求 → 复制 Request Headers 里
                      Cookie 的完整值 → 粘贴到下面
                    </p>
                    <textarea
                      value={cookieVal}
                      onChange={(e) => setCookieVal(e.target.value)}
                      placeholder="粘贴 Cookie..."
                      className="mt-3 h-24 w-full max-w-xl rounded border border-gray-300 p-2 text-xs"
                    />
                    <div className="mt-2 flex justify-center gap-2">
                      <button onClick={saveCookie} className="rounded bg-[#ff4d00] px-5 py-1.5 text-sm text-white">
                        保存
                      </button>
                      <button
                        onClick={() => setCookieInput(false)}
                        className="rounded border border-gray-300 px-5 py-1.5 text-sm"
                      >
                        取消
                      </button>
                    </div>
                  </>
                ) : (
                  <>
                    <p className="text-sm">上传查询图后自动搜索 1688 同款</p>
                    <button
                      onClick={() => setCookieInput(true)}
                      className="mt-4 rounded bg-[#ff4d00] px-6 py-2 text-sm text-white hover:bg-[#e64500]"
                    >
                      ⚙️ 配置 1688 Cookie
                    </button>
                  </>
                )}
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {b1688Items.map((it, i) => (
                  <a
                    key={i}
                    href={it.detail_url || it.shop_url}
                    target="_blank"
                    rel="noreferrer"
                    className="flex gap-3 rounded border border-[#e5e6e8] bg-white p-3 hover:border-[#ff4d00]"
                  >
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={it.image_url}
                      alt={it.title}
                      className="h-20 w-20 flex-shrink-0 rounded object-cover"
                      referrerPolicy="no-referrer"
                    />
                    <div className="min-w-0">
                      <p className="line-clamp-2 text-sm">{it.title}</p>
                      <p className="mt-1 font-semibold text-[#ff4d00]">{it.price}</p>
                      <p className="mt-0.5 text-xs text-gray-400">
                        {[it.moq, it.sales, it.supplier].filter(Boolean).join(" · ")}
                      </p>
                    </div>
                  </a>
                ))}
              </div>
            )}
          </section>
        )}

        {/* 义乌购 Tab */}
        {tab === "yiwugo" && (
          <section className="mt-4">
            {ygItems.length === 0 ? (
              <p className="rounded border border-[#e5e6e8] bg-white p-8 text-center text-sm text-gray-400">
                上传查询图后自动返回义乌购结果
              </p>
            ) : (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {ygItems.map((it) => (
                  <a
                    key={it.detail_url}
                    href={it.detail_url}
                    target="_blank"
                    rel="noreferrer"
                    className="flex gap-3 rounded border border-[#e5e6e8] bg-white p-3 hover:border-[#ff4d00]"
                  >
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={it.image_url}
                      alt={it.title}
                      className="h-20 w-20 flex-shrink-0 rounded object-cover"
                      referrerPolicy="no-referrer"
                    />
                    <div className="min-w-0">
                      <p className="line-clamp-2 text-sm">{it.title}</p>
                      <p className="mt-1 font-semibold text-[#ff4d00]">{it.price || "价格联系商家"}</p>
                      <p className="mt-0.5 text-xs text-gray-400">
                        {[it.moq, it.shop].filter(Boolean).join(" · ")}
                      </p>
                      <p className="truncate text-xs text-gray-400">{it.address}</p>
                    </div>
                  </a>
                ))}
              </div>
            )}
          </section>
        )}


      </main>
    </div>
  );
}
