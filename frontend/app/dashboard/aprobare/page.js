"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

function FacebookCommentPreview({ message, th }) {
  return (
    <div className="sticky top-8">
      <p style={{ color: th.muted }} className="text-xs font-semibold uppercase tracking-wider mb-4 text-center">
        Preview Facebook
      </p>
      <div style={{ maxWidth: "340px", margin: "0 auto", fontFamily: "-apple-system, Helvetica, Arial, sans-serif", fontSize: "14px" }}>
        {/* Fake post */}
        <div style={{ background: "#fff", borderRadius: "12px 12px 0 0", padding: "12px 14px 10px", border: "1px solid #e4e6eb", borderBottom: "none" }}>
          <div className="flex items-center gap-2 mb-3">
            <div style={{ width: "38px", height: "38px", borderRadius: "50%", background: "#e4e6eb", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
              <span className="material-symbols-outlined" style={{ color: "#8a8d91", fontSize: "20px" }}>person</span>
            </div>
            <div>
              <div style={{ color: "#050505", fontWeight: 600, fontSize: "13px" }}>Ion Popescu</div>
              <div style={{ color: "#65676b", fontSize: "11px" }}>Acum 2 ore · 🌐</div>
            </div>
          </div>
          <p style={{ color: "#050505", fontSize: "13px", lineHeight: "1.4" }}>
            Caut apartament 2 camere în Timișoara, buget max 100.000€. Cine are ceva disponibil? 🏠
          </p>
          <div style={{ color: "#65676b", fontSize: "12px", marginTop: "10px", paddingTop: "8px", borderTop: "1px solid #e4e6eb", display: "flex", gap: "16px" }}>
            <span>👍 Apreciază</span>
            <span>💬 Comentează</span>
            <span>↗ Distribuie</span>
          </div>
        </div>
        {/* Comment */}
        <div style={{ background: "#f0f2f5", borderRadius: "0 0 12px 12px", padding: "10px 14px 14px", border: "1px solid #e4e6eb" }}>
          <div style={{ fontSize: "11px", color: "#65676b", marginBottom: "8px", fontWeight: 600 }}>
            1 comentariu
          </div>
          <div className="flex gap-2">
            <div style={{ width: "32px", height: "32px", borderRadius: "50%", background: "#1877f2", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
              <span style={{ color: "#fff", fontSize: "11px", fontWeight: 700 }}>AI</span>
            </div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ background: "#fff", borderRadius: "18px", padding: "8px 12px", display: "inline-block", maxWidth: "100%" }}>
                <div style={{ fontWeight: 700, color: "#050505", fontSize: "12px", marginBottom: "2px" }}>AI Marketing</div>
                <div style={{ color: "#050505", fontSize: "12px", lineHeight: "1.4", wordBreak: "break-word" }}>
                  {message ? message.slice(0, 200) + (message.length > 200 ? "..." : "") : "Selectează un mesaj pentru preview..."}
                </div>
              </div>
              <div style={{ color: "#65676b", fontSize: "11px", marginTop: "4px", marginLeft: "6px" }}>
                👍 Apreciază · Răspunde · Acum
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function PhonePreview({ message, th }) {
  return (
    <div className="sticky top-8">
      <p style={{ color: th.muted }} className="text-xs font-semibold uppercase tracking-wider mb-4 text-center">
        Preview WhatsApp
      </p>
      <div className="relative w-[260px] h-[500px] bg-black rounded-[36px] border-[6px] border-[#333] shadow-2xl overflow-hidden flex flex-col ring-1 ring-white/10 mx-auto">
        <div className="absolute top-0 inset-x-0 h-5 flex justify-center z-20">
          <div className="w-20 h-4 bg-black rounded-b-xl"></div>
        </div>
        <div className="bg-[#075E54] pt-7 pb-2 px-3 flex items-center gap-2 text-white">
          <span className="material-symbols-outlined text-[18px]">arrow_back</span>
          <div className="w-7 h-7 rounded-full bg-white/20 flex items-center justify-center">
            <span className="material-symbols-outlined text-xs">person</span>
          </div>
          <div className="flex-1">
            <div className="font-semibold text-[13px]">Client</div>
            <div className="text-[10px] text-white/70">online</div>
          </div>
          <span className="material-symbols-outlined text-[18px]">videocam</span>
          <span className="material-symbols-outlined text-[18px]">call</span>
        </div>
        <div className="flex-1 bg-[#E5DDD5] p-3 flex flex-col justify-end gap-2 overflow-hidden">
          <div className="self-end bg-[#DCF8C6] text-[#303030] p-2 rounded-lg rounded-tr-none max-w-[90%] text-[12px] leading-relaxed shadow-sm">
            {message ? message.slice(0, 180) + (message.length > 180 ? "..." : "") : "Selectează un mesaj pentru preview..."}
            <div className="text-[9px] text-gray-400 text-right mt-1 flex justify-end items-center gap-1">
              Preview <span className="material-symbols-outlined text-[11px] text-blue-500">done_all</span>
            </div>
          </div>
        </div>
        <div className="bg-[#f0f0f0] p-2 flex items-center gap-2">
          <div className="flex-1 bg-white rounded-full h-7 px-3 flex items-center text-gray-400 text-[11px]">Type a message</div>
          <div className="w-7 h-7 rounded-full bg-[#128C7E] flex items-center justify-center text-white">
            <span className="material-symbols-outlined text-[14px]">mic</span>
          </div>
        </div>
      </div>
    </div>
  );
}

function MessageCard({ msg, type, onAction, onMarkSent, onDelete, onSelect, isSelected, th }) {
  const [text, setText] = useState(msg.message_text || "");
  const [busy, setBusy] = useState(false);
  const [waOpened, setWaOpened] = useState(false);
  const score = msg.score || 0;

  async function handleAction() {
    setBusy(true);
    try {
      if (type === "whatsapp") {
        // Pas 1: deschide WhatsApp cu mesajul precompletat — trimiterea e manuală
        await onAction(msg.message_id, text);
        setWaOpened(true);
      } else {
        await onAction(msg.message_id, text);
      }
    }
    catch (e) { alert("Eroare: " + e.message); }
    finally { setBusy(false); }
  }

  async function handleMarkSent() {
    setBusy(true);
    try { await onMarkSent(msg.message_id); }
    catch (e) { alert("Eroare: " + e.message); }
    finally { setBusy(false); }
  }

  const scoreBg  = score >= 70 ? "rgba(239,68,68,0.15)"  : "rgba(245,158,11,0.15)";
  const scoreClr = score >= 70 ? "#f87171" : "#fbbf24";

  return (
    <div
      onClick={() => onSelect(text)}
      style={{
        background: th.card,
        border: isSelected ? "1px solid rgba(37,99,235,0.5)" : th.cardBorder,
        borderRadius: "16px", padding: "20px", marginBottom: "16px", cursor: "pointer",
      }}
      className="transition-all"
    >
      <div className="flex justify-between items-start mb-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl flex items-center justify-center text-sm font-bold flex-shrink-0"
            style={{ background: scoreBg, color: scoreClr }}>
            {score}
          </div>
          <div>
            <h5 style={{ color: th.text }} className="text-sm font-semibold">
              Lead #{msg.lead_id} {msg.phone ? `· ${msg.phone}` : "· Fără telefon"}
            </h5>
            <p style={{ color: th.muted }} className="text-xs mt-0.5 max-w-md truncate">
              {(msg.what_they_want || "").slice(0, 80)}
            </p>
          </div>
        </div>
        <span style={
          type === "whatsapp"
            ? { background: "rgba(16,185,129,0.15)", color: "#34d399", padding: "4px 12px", borderRadius: "8px", fontSize: "0.75rem", fontWeight: 700 }
            : { background: "rgba(37,99,235,0.15)",  color: "#2563eb",  padding: "4px 12px", borderRadius: "8px", fontSize: "0.75rem", fontWeight: 700 }
        }>
          {type === "whatsapp" ? "WhatsApp" : "Facebook"}
        </span>
      </div>

      <textarea
        value={text}
        onChange={(e) => { setText(e.target.value); onSelect(e.target.value); }}
        onClick={(e) => e.stopPropagation()}
        rows={3}
        style={{ background: th.inputBg, border: th.inputBorder, color: th.muted, borderRadius: "12px", padding: "16px", fontSize: "0.875rem", resize: "none", width: "100%", marginBottom: "16px", outline: "none" }}
      />

      <div style={{ borderTop: th.rowBorder }} className="flex justify-end gap-3 pt-3" onClick={e => e.stopPropagation()}>
        <button onClick={() => onDelete(msg.message_id)}
          style={{ color: th.muted, background: "transparent", border: "none", cursor: "pointer" }}
          className="text-sm px-4 py-2 rounded-xl transition-opacity hover:opacity-70 flex items-center gap-1.5">
          <span className="material-symbols-outlined text-[16px]">delete</span> Șterge
        </button>
        {type === "facebook" && (
          <button onClick={() => navigator.clipboard.writeText(text)}
            style={{ color: "#2563eb", background: "transparent", border: "none", cursor: "pointer" }}
            className="text-sm px-4 py-2 rounded-xl transition-opacity hover:opacity-70 flex items-center gap-1.5">
            <span className="material-symbols-outlined text-[16px]">content_copy</span> Copiază
          </button>
        )}
        {type === "whatsapp" && waOpened && (
          <button onClick={handleMarkSent} disabled={busy}
            style={{ background: "#10b981", color: "white", border: "none", cursor: "pointer", opacity: busy ? 0.6 : 1, borderRadius: "12px", padding: "8px 24px", fontSize: "0.875rem", fontWeight: 600 }}>
            {busy ? "..." : "Am trimis — marchează"}
          </button>
        )}
        <button onClick={handleAction} disabled={busy}
          style={{ background: "#2563eb", color: "white", border: "none", cursor: "pointer", opacity: busy ? 0.6 : 1, borderRadius: "12px", padding: "8px 24px", fontSize: "0.875rem", fontWeight: 600 }}>
          {busy ? "..." : type === "whatsapp" ? "Deschide în WhatsApp" : "Am postat"}
        </button>
      </div>
    </div>
  );
}

export default function AprobarePage() {
  const [tab, setTab]         = useState("whatsapp");
  const [pending, setPending] = useState({ whatsapp: [], facebook: [] });
  const [sent, setSent]       = useState([]);
  const [loading, setLoading] = useState(true);
  const [preview, setPreview] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [isDark, setIsDark]   = useState(true);

  useEffect(() => {
    const check = () => setIsDark(!document.documentElement.classList.contains("light"));
    check();
    const obs = new MutationObserver(check);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    return () => obs.disconnect();
  }, []);

  function load() {
    Promise.all([api.pendingMessages(), api.sentMessages()])
      .then(([p, s]) => {
        setPending(p);
        setSent(s);
        const first = p.whatsapp?.[0] || p.facebook?.[0];
        if (first) setPreview(first.message_text || "");
      })
      .finally(() => setLoading(false));
  }
  useEffect(load, []);

  async function handleOpenWA(id, text) {
    const r = await api.waLink(id, text);
    if (r.wa_link) window.open(r.wa_link, "_blank", "noopener");
  }
  async function handleMarkSent(id) { await api.markSent(id); load(); }
  async function handlePostFB(id, text) { await api.markPosted(id, text); load(); }
  async function handleDelete(id) { if (confirm("Ștergi mesajul?")) { await api.deleteMessage(id); load(); } }

  const th = {
    bg:          isDark ? "#0a0a0f" : "#f8f9fc",
    card:        isDark ? "#111118" : "#ffffff",
    cardBorder:  isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)",
    text:        isDark ? "#f1f1f9" : "#0d0d1a",
    muted:       isDark ? "#9898b8" : "#555578",
    rowBorder:   isDark ? "1px solid rgba(255,255,255,0.05)" : "1px solid rgba(0,0,0,0.06)",
    inputBg:     isDark ? "#111118" : "#f0f2f8",
    inputBorder: isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)",
    tabBar:      isDark ? "#1a1a24" : "#eef0f7",
  };

  if (loading) return (
    <div style={{ color: th.muted }} className="flex items-center justify-center h-64 text-sm">Se încarcă...</div>
  );

  const tabs = [
    { id: "whatsapp", label: "WhatsApp", count: pending.whatsapp?.length || 0 },
    { id: "facebook", label: "Facebook", count: pending.facebook?.length || 0 },
    { id: "sent",     label: "Trimise",  count: sent?.length || 0 },
  ];

  const emptyCard = (msg) => (
    <div style={{ background: th.card, border: th.cardBorder, color: th.muted }} className="rounded-2xl p-12 text-center text-sm">
      {msg}
    </div>
  );

  return (
    <div className="flex flex-col gap-8">
      <div className="pt-2">
        <h2 style={{ color: th.text }} className="text-4xl font-bold tracking-tight">Aprobare Mesaje</h2>
        <p style={{ color: th.muted }} className="text-lg mt-2">
          Verifică mesajele, apoi trimite-le tu din WhatsApp — butonul deschide conversația cu mesajul precompletat.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Messages */}
        <div className="lg:col-span-8">
          {/* Tab bar */}
          <div style={{ background: th.tabBar }} className="flex gap-1 p-1.5 rounded-2xl w-fit mb-8">
            {tabs.map((t) => (
              <button key={t.id} onClick={() => setTab(t.id)}
                style={
                  tab === t.id
                    ? { background: th.card, color: th.text, border: "none", cursor: "pointer", boxShadow: "0 1px 4px rgba(0,0,0,0.15)" }
                    : { background: "transparent", color: th.muted, border: "none", cursor: "pointer" }
                }
                className="px-5 py-2 rounded-xl text-sm transition-all flex items-center gap-2 font-medium">
                {t.label}
                <span style={
                  t.count > 0
                    ? { background: "rgba(37,99,235,0.2)", color: "#2563eb", padding: "1px 8px", borderRadius: "999px", fontSize: "0.625rem", fontWeight: 700 }
                    : { background: th.inputBg, color: th.muted,   padding: "1px 8px", borderRadius: "999px", fontSize: "0.625rem", fontWeight: 700 }
                }>{t.count}</span>
              </button>
            ))}
          </div>

          {tab === "whatsapp" && (
            pending.whatsapp?.length === 0
              ? emptyCard("Niciun mesaj WhatsApp în așteptare.")
              : pending.whatsapp.map(m => (
                  <MessageCard key={m.message_id} msg={m} type="whatsapp" th={th}
                    onAction={handleOpenWA} onMarkSent={handleMarkSent} onDelete={handleDelete}
                    onSelect={(t) => { setPreview(t); setSelectedId(m.message_id); }}
                    isSelected={selectedId === m.message_id} />
                ))
          )}

          {tab === "facebook" && (
            <div>
              <div style={{ background: "rgba(37,99,235,0.05)", border: "1px solid rgba(37,99,235,0.15)", borderRadius: "16px", padding: "20px", marginBottom: "24px" }}>
                <span style={{ color: th.text }} className="text-sm font-semibold">Cum funcționează: </span>
                <span style={{ color: th.muted }} className="text-sm">
                  Copiezi comentariul → mergi pe postarea lor de Facebook → postezi → ei îți dau numărul → contactezi pe WhatsApp.
                </span>
              </div>
              {pending.facebook?.length === 0
                ? emptyCard("Niciun comentariu Facebook în așteptare.")
                : pending.facebook.map(m => (
                    <MessageCard key={m.message_id} msg={m} type="facebook" th={th}
                      onAction={handlePostFB} onDelete={handleDelete}
                      onSelect={(t) => { setPreview(t); setSelectedId(m.message_id); }}
                      isSelected={selectedId === m.message_id} />
                  ))
              }
            </div>
          )}

          {tab === "sent" && (
            sent?.length === 0
              ? emptyCard("Niciun mesaj trimis încă.")
              : sent.map(m => (
                  <div key={m.message_id} style={{ background: th.card, border: th.cardBorder, borderRadius: "16px", padding: "20px", marginBottom: "12px" }}
                    className="flex items-center gap-4">
                    <span className="material-symbols-outlined text-2xl"
                      style={{ color: m.message_type === "whatsapp" ? "#34d399" : "#2563eb" }}>
                      {m.message_type === "whatsapp" ? "check_circle" : "forum"}
                    </span>
                    <div className="flex-1 min-w-0">
                      <div style={{ color: th.text }} className="text-sm font-semibold">
                        {m.message_type === "whatsapp" ? "WhatsApp" : "Facebook"} · Lead #{m.lead_id}
                      </div>
                      <div style={{ color: th.muted }} className="text-xs truncate mt-0.5">
                        {(m.message_text || "").slice(0, 80)}...
                      </div>
                    </div>
                    <div style={{ color: th.muted }} className="text-xs text-right flex-shrink-0">
                      <div>{m.phone || "—"}</div>
                      <div className="mt-0.5">{m.sent_at ? new Date(m.sent_at).toLocaleDateString("ro-RO") : ""}</div>
                    </div>
                  </div>
                ))
          )}
        </div>

        {/* Preview panel */}
        <div className="lg:col-span-4 hidden lg:block">
          {tab === "whatsapp" && <PhonePreview message={preview} th={th} />}
          {tab === "facebook" && <FacebookCommentPreview message={preview} th={th} />}
        </div>
      </div>
    </div>
  );
}
