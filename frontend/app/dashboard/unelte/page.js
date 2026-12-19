"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

/*
 * Unealtă manuală: agentul vede o postare pe Facebook (navigare normală,
 * nu scraping), lipește textul aici, AI-ul sugerează un comentariu,
 * agentul îl copiază și îl postează manual.
 */
export default function UneltePage() {
  const [properties, setProperties] = useState([]);
  const [propertyId, setPropertyId] = useState("");
  const [postText, setPostText] = useState("");
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [isDark, setIsDark] = useState(true);

  useEffect(() => {
    const check = () => setIsDark(!document.documentElement.classList.contains("light"));
    check();
    const obs = new MutationObserver(check);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    return () => obs.disconnect();
  }, []);

  useEffect(() => {
    api.properties().then((p) => {
      setProperties(p);
      if (p.length > 0) setPropertyId(String(p[0].id));
    }).catch(() => {});
  }, []);

  const th = {
    card:        isDark ? "#111118" : "#ffffff",
    cardBorder:  isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)",
    text:        isDark ? "#f1f1f9" : "#0d0d1a",
    muted:       isDark ? "#9898b8" : "#555578",
    inputBg:     isDark ? "#111118" : "#f0f2f8",
    inputBorder: isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)",
  };

  const inputStyle = { background: th.inputBg, border: th.inputBorder, color: th.text, borderRadius: "12px", padding: "12px 14px", fontSize: "0.875rem", width: "100%", outline: "none" };

  async function generate() {
    if (!postText.trim() || !propertyId) return;
    setBusy(true);
    setComment("");
    setCopied(false);
    try {
      const r = await api.fbComment(postText, Number(propertyId));
      setComment(r.comment || "");
    } catch (e) { alert("Eroare: " + e.message); }
    finally { setBusy(false); }
  }

  function copy() {
    navigator.clipboard.writeText(comment);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <div className="flex flex-col gap-8 max-w-3xl">
      <div className="pt-2">
        <h2 style={{ color: th.text }} className="text-4xl font-bold tracking-tight">Unelte</h2>
        <p style={{ color: th.muted }} className="text-lg mt-2">Asistență AI pentru acțiuni pe care le faci tu, manual.</p>
      </div>

      <div style={{ background: th.card, border: th.cardBorder, borderRadius: "20px", padding: "28px" }}>
        <h3 style={{ color: th.text }} className="text-lg font-bold mb-1">Generator comentariu Facebook</h3>
        <p style={{ color: th.muted }} className="text-sm mb-6">
          Ai văzut o postare a unui cumpărător? Lipește textul ei mai jos.
          Primești un comentariu sugerat pe care îl postezi tu, manual.
          Nimic nu se colectează sau postează automat.
        </p>

        <label style={{ color: th.muted }} className="text-xs font-semibold uppercase tracking-wider block mb-2">Proprietatea ta</label>
        <select style={{ ...inputStyle, marginBottom: "16px" }} value={propertyId} onChange={(e) => setPropertyId(e.target.value)}>
          {properties.length === 0 && <option value="">— adaugă întâi o proprietate —</option>}
          {properties.map((p) => (
            <option key={p.id} value={p.id}>{p.title} · {p.location} · {p.price?.toLocaleString()} €</option>
          ))}
        </select>

        <label style={{ color: th.muted }} className="text-xs font-semibold uppercase tracking-wider block mb-2">Textul postării (lipit de tine)</label>
        <textarea
          style={{ ...inputStyle, resize: "vertical", marginBottom: "16px" }}
          rows={4}
          placeholder='Ex: "Caut apartament 2 camere în Timișoara, buget max 100.000€..."'
          value={postText}
          onChange={(e) => setPostText(e.target.value)}
        />

        <button onClick={generate} disabled={busy || !postText.trim() || !propertyId}
          style={{ background: "#2563eb", color: "white", border: "none", cursor: "pointer", borderRadius: "12px", padding: "12px 28px", fontSize: "0.875rem", fontWeight: 700, opacity: busy || !postText.trim() ? 0.6 : 1 }}>
          {busy ? "Se generează..." : "Generează comentariu"}
        </button>

        {comment && (
          <div style={{ background: th.inputBg, border: th.inputBorder, borderRadius: "12px", padding: "16px", marginTop: "20px" }}>
            <p style={{ color: th.text }} className="text-sm whitespace-pre-wrap mb-3">{comment}</p>
            <button onClick={copy}
              style={{ background: "transparent", color: "#2563eb", border: "none", cursor: "pointer", fontSize: "0.8rem", fontWeight: 600 }}
              className="flex items-center gap-1.5">
              <span className="material-symbols-outlined text-[16px]">{copied ? "check" : "content_copy"}</span>
              {copied ? "Copiat!" : "Copiază comentariul"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
