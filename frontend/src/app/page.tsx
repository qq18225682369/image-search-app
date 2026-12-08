"use client";

import { useCallback, useRef, useState } from "react";

interface SearchHit {
  file_id: string;
  score: number;
}

interface YiwugoItem {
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
}

const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function Home() {
  const [queryUrl, setQueryUrl] = useState<string | null>(null);
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [ygItems, setYgItems] = useState<YiwugoItem[]>([]);
  const [b1688Items, setB1688Items] = useState<B1688Item[]>([]);
  const [lastQueryFile, setLastQueryFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const search = useCallback(async (file: File) => {
    setBusy(true);
    setMessage(null);
    setQueryUrl(URL.createObjectURL(file));
    setHits([]);
    setYgItems([]);
    setB1688Items([]);
    setLastQueryFile(file);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const [localRes, ygRes] = await Promise.allSettled([
        fetch(`${API}/api/images/search`, { method: "POST", body: fd }),
        fetch(`${API}/api/yiwugo/search`, { method: "POST", body: fd }),
      ]);
      if (localRes.status === "fulfilled" && localRes.value.ok) {
        setHits((await localRes.value.json()).results);
      }
      if (ygRes.status === "fulfilled" && ygRes.value.ok) {
        setYgItems((await ygRes.value.json()).results);
      } else if (ygRes.status === "fulfilled") {
        setMessage("本地图库搜索完成，义乌购平台搜索失败（稍后重试）");
      }
    } catch (e) {
      setMessage(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }, []);

  const uploadFiles = useCallback(async (files: FileList) => {
    setBusy(true);
    setMessage(null);
    try {
      const fd = new FormData();
      fd.append("source_label", "");
      for (const f of Array.from(files)) fd.append("files", f);
      const res = await fetch(`${API}/api/images/upload`, { method: "POST", body: fd });
      if (!res.ok) throw new Error(`入库失败: ${res.status}`);
      const json = await res.json();
      setMessage(`✅ 已入库 ${json.indexed} 张图片`);
    } catch (e) {
      setMessage(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }, []);

  const fetch1688 = useCallback(async () => {
    if (!lastQueryFile) return;
    setBusy(true);
    setMessage(null);
    try {
      // 取回浏览器 Agent 抓取的结果（Agent 完成后 POST 到后端）
      const res = await fetch(`${API}/api/1688/results`);
      const json = await res.json();
      if (json.results?.length) {
        setB1688Items(json.results);
        setMessage(`1688 抓取完成：${json.results.length} 条`);
      } else {
        setMessage("暂无 1688 结果。请在对话中发送：搜1688 触发浏览器抓取（需登录+滑块）");
      }
    } catch (e) {
      setMessage(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }, [lastQueryFile]);

  const handleFiles = useCallback(
    (files: File[]) => {
      if (files.length === 1) search(files[0]);
      else if (files.length > 1) uploadFiles(files as unknown as FileList);
    },
    [search, uploadFiles]
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      handleFiles(Array.from(e.dataTransfer.files).filter((f) => f.type.startsWith("image/")));
    },
    [handleFiles]
  );

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950 px-4 py-12 text-slate-100">
      <div className="mx-auto max-w-5xl">
        <header className="mb-10 text-center">
          <h1 className="bg-gradient-to-r from-sky-400 to-indigo-400 bg-clip-text text-4xl font-bold text-transparent">
            🔍 以图搜图工作台
          </h1>
          <p className="mt-3 text-sm text-slate-400">
            拖入 <span className="text-orange-300">1 张图</span> → 搜{" "}
            <span className="text-orange-300">1688 同款货源</span>（半自动）+{" "}
            <span className="text-sky-300">本地图库</span> +{" "}
            <span className="text-amber-300">义乌购</span> · 拖入{" "}
            <span className="text-indigo-300">多张图</span> 批量入库
          </p>
        </header>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          onClick={() => inputRef.current?.click()}
          className={`cursor-pointer rounded-2xl border-2 border-dashed p-16 text-center backdrop-blur transition-all ${
            dragging
              ? "scale-[1.02] border-sky-400 bg-sky-500/10 shadow-[0_0_40px_rgba(56,189,248,0.3)]"
              : "border-slate-600 bg-white/5 hover:border-slate-400 hover:bg-white/10"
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
            <p className="animate-pulse text-lg text-sky-300">⏳ 处理中…</p>
          ) : (
            <>
              <p className="text-5xl">🖼️</p>
              <p className="mt-4 text-lg font-medium">点击或拖拽图片到此处</p>
              <p className="mt-1 text-xs text-slate-500">支持 JPG / PNG / WebP</p>
            </>
          )}
        </div>

        {message && (
          <p className="mt-4 rounded-lg bg-white/5 px-4 py-2 text-center text-sm text-amber-300">
            {message}
          </p>
        )}

        {queryUrl && (
          <section className="mt-10">
            <h2 className="mb-3 font-semibold text-slate-300">查询图</h2>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={queryUrl}
              alt="查询图"
              className="h-44 w-44 rounded-xl border border-white/10 object-cover shadow-xl"
            />
          </section>
        )}

        {queryUrl && (
          <button
            onClick={fetch1688}
            disabled={busy || !lastQueryFile}
            className="mt-6 w-full rounded-xl bg-gradient-to-r from-orange-500 to-amber-500 py-3 font-semibold text-white transition-all hover:opacity-90 disabled:opacity-40"
          >
            🔎 查询 1688 同款（半自动：先在对话里发送“搜1688”）
          </button>
        )}

        {ygItems.length > 0 && (
        <section className="mt-10">
          <h2 className="mb-4 font-semibold text-slate-300">
            🛒 义乌购同款货源 <span className="text-slate-500">({ygItems.length})</span>
          </h2>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {ygItems.map((it) => (
              <a
                key={it.detail_url}
                href={it.detail_url}
                target="_blank"
                rel="noreferrer"
                className="flex gap-3 rounded-xl border border-white/10 bg-white/5 p-3 transition-all hover:-translate-y-0.5 hover:border-amber-400/50 hover:shadow-amber-500/20"
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={it.image_url}
                  alt={it.title}
                  className="h-24 w-24 flex-shrink-0 rounded-lg object-cover"
                  referrerPolicy="no-referrer"
                />
                <div className="min-w-0">
                  <p className="line-clamp-2 text-sm font-medium text-slate-200">{it.title}</p>
                  <p className="mt-1 text-lg font-bold text-amber-400">{it.price}</p>
                  <p className="text-xs text-slate-400">
                    {it.moq && <span className="mr-2">{it.moq}</span>}
                    {it.shop}
                  </p>
                  <p className="truncate text-xs text-slate-500">📍 {it.address}</p>
                </div>
              </a>
            ))}
          </div>
        </section>
      )}

      {b1688Items.length > 0 && (
        <section className="mt-10">
          <h2 className="mb-4 font-semibold text-slate-300">
            🧧 1688 同款货源 <span className="text-slate-500">({b1688Items.length})</span>
          </h2>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {b1688Items.map((it, i) => (
              <a
                key={i}
                href={it.shop_url || it.image_url}
                target="_blank"
                rel="noreferrer"
                className="flex gap-3 rounded-xl border border-white/10 bg-white/5 p-3 transition-all hover:-translate-y-0.5 hover:border-orange-400/50 hover:shadow-orange-500/20"
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={it.image_url}
                  alt={it.title}
                  className="h-24 w-24 flex-shrink-0 rounded-lg object-cover"
                  referrerPolicy="no-referrer"
                />
                <div className="min-w-0">
                  <p className="line-clamp-2 text-sm font-medium text-slate-200">{it.title}</p>
                  <p className="mt-1 text-lg font-bold text-orange-400">{it.price}</p>
                  <p className="text-xs text-slate-400">
                    {it.moq && <span className="mr-2">{it.moq}</span>}
                    {it.sales && <span className="mr-2">{it.sales}</span>}
                    {it.supplier}
                  </p>
                </div>
              </a>
            ))}
          </div>
        </section>
      )}

      {hits.length > 0 && (
          <section className="mt-10">
            <h2 className="mb-4 font-semibold text-slate-300">
              相似结果 <span className="text-slate-500">({hits.length})</span>
            </h2>
            <div className="grid grid-cols-2 gap-5 sm:grid-cols-3 md:grid-cols-4">
              {hits.map((h, i) => (
                <div
                  key={h.file_id}
                  className="group overflow-hidden rounded-xl border border-white/10 bg-white/5 shadow-lg transition-all hover:-translate-y-1 hover:border-sky-400/50 hover:shadow-sky-500/20"
                >
                  <div className="relative">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={`${API}/api/images/${h.file_id}/raw`}
                      alt={`相似图 ${h.file_id.slice(0, 6)}`}
                      className="h-44 w-full object-cover"
                    />
                    <span className="absolute left-2 top-2 rounded-full bg-black/60 px-2 py-0.5 text-xs font-bold text-sky-300 backdrop-blur">
                      #{i + 1}
                    </span>
                  </div>
                  <div className="p-3">
                    <div className="h-1.5 w-full rounded-full bg-slate-700">
                      <div
                        className="h-1.5 rounded-full bg-gradient-to-r from-sky-400 to-indigo-400"
                        style={{ width: `${Math.max(2, Math.min(100, h.score * 100))}%` }}
                      />
                    </div>
                    <p className="mt-2 text-sm font-semibold text-sky-300">
                      {(h.score * 100).toFixed(1)}% 相似
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </main>
  );
}
