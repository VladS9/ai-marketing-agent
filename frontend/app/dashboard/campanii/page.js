"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";

const PROPERTY_TYPES = [
  { id: "apartament", label: "Apartament" },
  { id: "casa",       label: "Casă" },
  { id: "garsoniera", label: "Garsonieră" },
  { id: "teren",      label: "Teren" },
];

const EMPTY_FORM = { title: "", property_type: "apartament", rooms: "", sqm: "", price: "", location: "", description: "" };

function parseCSVLine(line) {
  const result = [];
  let current = "";
  let inQuotes = false;
  for (const ch of line) {
    if (ch === '"') { inQuotes = !inQuotes; }
    else if (ch === "," && !inQuotes) { result.push(current.trim()); current = ""; }
    else { current += ch; }
  }
  result.push(current.trim());
  return result;
}

function Banner({ banner, onClose }) {
  if (!banner) return null;
  const ok = banner.type === "success";
  return (
    <div style={{
      background: ok ? "rgba(16,185,129,0.12)" : "rgba(239,68,68,0.12)",
      border: `1px solid ${ok ? "rgba(16,185,129,0.35)" : "rgba(239,68,68,0.35)"}`,
      borderRadius: "12px", padding: "14px 16px",
      display: "flex", alignItems: "center", gap: "12px",
    }}>
      <span className="material-symbols-outlined" style={{ color: ok ? "#34d399" : "#f87171", fontSize: "20px", flexShrink: 0 }}>
        {ok ? "check_circle" : "error"}
      </span>
      <span style={{ color: ok ? "#34d399" : "#f87171", fontSize: "0.875rem", flex: 1 }}>
        {banner.message}
      </span>
      <button onClick={onClose} style={{ background: "none", border: "none", cursor: "pointer", color: ok ? "#34d399" : "#f87171", flexShrink: 0 }}>
        <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>close</span>
      </button>
    </div>
  );
}

function CampaignDetail({ campaign, th }) {
  const items = [
    { label: "Leads găsiți",  value: campaign.leads_found || 0 },
    { label: "Mesaje trimise", value: campaign.messages_sent || 0 },
    { label: "Dată lansare",  value: campaign.started_at ? new Date(campaign.started_at).toLocaleString("ro-RO") : "—" },
    { label: "Status",        value: campaign.status === "completed" ? "Finalizat" : "Activ" },
  ];
  return (
    <div style={{ borderTop: th.rowBorder }} className="px-5 py-5 grid grid-cols-2 md:grid-cols-4 gap-5">
      {items.map((it) => (
        <div key={it.label}>
          <p style={{ color: th.muted }} className="text-xs font-semibold uppercase tracking-wider mb-1">{it.label}</p>
          <p style={{ color: th.text }} className="text-sm font-semibold">{it.value}</p>
        </div>
      ))}
    </div>
  );
}

export default function CampaniiPage() {
  const [properties, setProperties]               = useState([]);
  const [campaigns, setCampaigns]                 = useState([]);
  const [loading, setLoading]                     = useState(true);
  const [launching, setLaunching]                 = useState(null);
  const [expandedCampaignId, setExpandedCampaignId] = useState(null);
  const [form, setForm]                           = useState(EMPTY_FORM);
  const [savingProperty, setSavingProperty]       = useState(false);
  const [isDark, setIsDark]                       = useState(true);
  const [banner, setBanner]                       = useState(null);
  const [propBanner, setPropBanner]               = useState(null);
  const [wizardOpen, setWizardOpen]               = useState(false);
  const [wizardStep, setWizardStep]               = useState(1);
  const [wizardSelected, setWizardSelected]       = useState(null);
  const [importLinkOpen, setImportLinkOpen]       = useState(false);
  const [importLinkUrl, setImportLinkUrl]         = useState("");
  const [importLinkLoading, setImportLinkLoading] = useState(false);
  const [importCsvLoading, setImportCsvLoading]   = useState(false);

  const formRef    = useRef(null);
  const csvInputRef = useRef(null);

  useEffect(() => {
    const check = () => setIsDark(!document.documentElement.classList.contains("light"));
    check();
    const obs = new MutationObserver(check);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    return () => obs.disconnect();
  }, []);

  useEffect(() => {
    if (!banner) return;
    const t = setTimeout(() => setBanner(null), 5000);
    return () => clearTimeout(t);
  }, [banner]);

  useEffect(() => {
    if (!propBanner) return;
    const t = setTimeout(() => setPropBanner(null), 5000);
    return () => clearTimeout(t);
  }, [propBanner]);

  function load() {
    Promise.all([api.properties(), api.campaigns()])
      .then(([p, c]) => { setProperties(p); setCampaigns(c); })
      .finally(() => setLoading(false));
  }
  useEffect(load, []);

  async function launch(propertyId) {
    setLaunching(propertyId);
    try {
      const r = await api.launchCampaign(propertyId, 5);
      setBanner({ type: "success", message: `Campanie lansată! ${r.prepared} mesaje pregătite. Mergi la Aprobare Mesaje.` });
      setWizardOpen(false);
      setTimeout(() => load(), 500);
    } catch (e) {
      setBanner({ type: "error", message: "Eroare: " + e.message });
    } finally { setLaunching(null); }
  }

  async function handleAddProperty(e) {
    e.preventDefault();
    setSavingProperty(true);
    try {
      await api.addProperty({
        ...form,
        rooms: Number(form.rooms) || 0,
        sqm:   Number(form.sqm)   || 0,
        price: Number(form.price) || 0,
      });
      setForm(EMPTY_FORM);
      load();
      setPropBanner({ type: "success", message: "Proprietate adăugată cu succes!" });
    } catch (e) {
      setPropBanner({ type: "error", message: "Eroare: " + e.message });
    } finally { setSavingProperty(false); }
  }

  async function handleImportLink(e) {
    e.preventDefault();
    setImportLinkLoading(true);
    try {
      const data = await api.importFromLink(importLinkUrl);
      setForm({
        title:         data.title        || "",
        property_type: data.property_type || "apartament",
        rooms:         data.rooms  ? String(data.rooms)  : "",
        sqm:           data.sqm    ? String(data.sqm)    : "",
        price:         data.price  ? String(data.price)  : "",
        location:      data.location     || "",
        description:   data.description  || "",
      });
      setImportLinkOpen(false);
      setImportLinkUrl("");
      formRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
      setPropBanner({ type: "success", message: "Date extrase! Verifică formularul și completează câmpurile lipsă." });
    } catch (e) {
      setPropBanner({ type: "error", message: "Import eșuat: " + e.message });
    } finally { setImportLinkLoading(false); }
  }

  async function handleImportCsv(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setImportCsvLoading(true);
    try {
      const raw = await file.text();
      const lines = raw.trim().split("\n").filter(Boolean);
      if (lines.length < 2) throw new Error("Fișier CSV gol");
      const headers = parseCSVLine(lines[0]).map(h => h.toLowerCase());
      const props = lines.slice(1).map(line => {
        const vals = parseCSVLine(line);
        const obj = {};
        headers.forEach((h, i) => { obj[h] = vals[i] || ""; });
        return {
          title:         obj.title         || "",
          property_type: obj.property_type || "apartament",
          rooms:         parseInt(obj.rooms)  || 0,
          sqm:           parseInt(obj.sqm)    || 0,
          price:         parseInt(obj.price)  || 0,
          location:      obj.location      || "",
          description:   obj.description   || "",
        };
      }).filter(p => p.title);
      if (!props.length) throw new Error("Nicio proprietate validă în CSV");
      const result = await api.importFromCSV(props);
      setPropBanner({ type: "success", message: `${result.imported} proprietăți importate cu succes!` });
      load();
    } catch (e) {
      setPropBanner({ type: "error", message: "Eroare CSV: " + e.message });
    } finally {
      setImportCsvLoading(false);
      if (csvInputRef.current) csvInputRef.current.value = "";
    }
  }

  const th = {
    bg:          isDark ? "#0a0a0f" : "#f8f9fc",
    card:        isDark ? "#111118" : "#ffffff",
    cardBorder:  isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)",
    text:        isDark ? "#f1f1f9" : "#0d0d1a",
    muted:       isDark ? "#9898b8" : "#555578",
    rowBorder:   isDark ? "1px solid rgba(255,255,255,0.05)" : "1px solid rgba(0,0,0,0.06)",
    inputBg:     isDark ? "#111118" : "#f0f2f8",
    inputBorder: isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)",
    divider:     isDark ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.08)",
  };

  const inputStyle = {
    background: th.inputBg, border: th.inputBorder, color: th.text,
    borderRadius: "8px", padding: "10px 12px", fontSize: "0.875rem", width: "100%", outline: "none",
  };
  const labelStyle = { color: th.muted, fontSize: "0.75rem", fontWeight: 600, marginBottom: "6px", display: "block" };

  if (loading) return <div style={{ color: th.muted }} className="text-sm">Se încarcă...</div>;

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 style={{ color: th.text }} className="text-headline-lg font-bold tracking-tight">Campanii</h2>
          <p style={{ color: th.muted }} className="text-body-lg mt-1">Lansează campanii pentru proprietăți și vezi istoricul.</p>
        </div>
        <button
          onClick={() => { setWizardOpen(true); setWizardStep(1); setWizardSelected(null); }}
          style={{ background: "#2563eb", color: "white", border: "none", cursor: "pointer" }}
          className="px-6 py-3 rounded-xl text-sm font-bold hover:opacity-90 transition-opacity flex items-center gap-2 whitespace-nowrap"
        >
          <span className="material-symbols-outlined text-[20px]">add_circle</span>
          Campanie Nouă
        </button>
      </div>

      {banner && <Banner banner={banner} onClose={() => setBanner(null)} />}

      {/* Lansare */}
      <section>
        <h3 style={{ color: th.text, borderBottom: `1px solid ${th.divider}`, paddingBottom: "12px", marginBottom: "16px", fontSize: "1.25rem", fontWeight: 600 }}>
          Lansează campanie nouă
        </h3>
        {properties.length === 0 ? (
          <div style={{ background: th.card, border: th.cardBorder, color: th.muted }} className="rounded-xl p-8 text-center text-sm">
            Nu există proprietăți active.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
            {properties.map((p) => (
              <div key={p.id} style={{ background: th.card, border: th.cardBorder }} className="rounded-xl p-5">
                <div className="flex items-start justify-between mb-3">
                  <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: "rgba(37,99,235,0.15)" }}>
                    <span className="material-symbols-outlined" style={{ color: "#2563eb" }}>home</span>
                  </div>
                  <span style={{ color: th.muted }} className="text-xs font-semibold">{p.property_type}</span>
                </div>
                <h4 style={{ color: th.text }} className="text-base font-semibold mb-1 truncate">{p.title}</h4>
                <p style={{ color: th.muted }} className="text-sm mb-4">
                  €{(p.price || 0).toLocaleString()} • {p.location}
                </p>
                <div style={{ color: th.muted }} className="flex items-center justify-between text-xs mb-4">
                  <span>{p.leads_found} leads</span>
                  <span>{p.interested_leads} interesați</span>
                </div>
                <button
                  onClick={() => launch(p.id)}
                  disabled={launching === p.id}
                  style={{ background: "#2563eb", color: "white", border: "none", cursor: "pointer", opacity: launching === p.id ? 0.6 : 1 }}
                  className="w-full py-2.5 rounded-lg text-sm font-semibold hover:opacity-90 transition-opacity flex items-center justify-center gap-2"
                >
                  <span className="material-symbols-outlined text-[18px]">rocket_launch</span>
                  {launching === p.id ? "Se rulează..." : "Lansează Campanie"}
                </button>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Istoric */}
      <section>
        <h3 style={{ color: th.text, borderBottom: `1px solid ${th.divider}`, paddingBottom: "12px", marginBottom: "16px", fontSize: "1.25rem", fontWeight: 600 }}>
          Istoric campanii
        </h3>
        {campaigns.length === 0 ? (
          <div style={{ background: th.card, border: th.cardBorder, color: th.muted }} className="rounded-xl p-8 text-center text-sm">
            Nicio campanie rulată încă.
          </div>
        ) : (
          <div className="flex flex-col gap-3">
            {campaigns.map((c) => {
              const expanded = expandedCampaignId === c.id;
              return (
                <div key={c.id} style={{ background: th.card, border: th.cardBorder }} className="rounded-xl overflow-hidden">
                  <div
                    onClick={() => setExpandedCampaignId(expanded ? null : c.id)}
                    className="p-5 flex items-center gap-5 cursor-pointer transition-opacity hover:opacity-80"
                  >
                    <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: th.inputBg }}>
                      <span className="material-symbols-outlined" style={{ color: th.muted }}>home</span>
                    </div>
                    <div className="flex-1 min-w-0">
                      <div style={{ color: th.text }} className="text-sm font-semibold truncate">
                        {c.property_title || "Proprietate"} · {c.property_location || ""}
                      </div>
                      <div style={{ color: th.muted }} className="text-xs mt-0.5">
                        {c.started_at ? new Date(c.started_at).toLocaleString("ro-RO") : ""} · {c.campaign_type}
                      </div>
                    </div>
                    <div className="flex gap-6 text-center">
                      {[
                        { val: c.leads_found || 0,      lbl: "Leads" },
                        { val: c.messages_sent || 0,    lbl: "Mesaje" },
                        { val: c.interested_leads || 0, lbl: "Interesați" },
                      ].map(({ val, lbl }) => (
                        <div key={lbl}>
                          <div style={{ color: th.text }} className="text-lg font-bold">{val}</div>
                          <div style={{ color: th.muted }} className="text-[10px] uppercase">{lbl}</div>
                        </div>
                      ))}
                    </div>
                    <span style={
                      c.status === "completed"
                        ? { background: "rgba(16,185,129,0.15)", color: "#34d399", padding: "4px 12px", borderRadius: "6px", fontSize: "0.75rem", fontWeight: 600 }
                        : { background: "rgba(37,99,235,0.15)",  color: "#2563eb",  padding: "4px 12px", borderRadius: "6px", fontSize: "0.75rem", fontWeight: 600 }
                    }>
                      {c.status === "completed" ? "Finalizat" : "Activ"}
                    </span>
                    <span className={`material-symbols-outlined transition-transform ${expanded ? "rotate-180" : ""}`} style={{ color: th.muted }}>
                      expand_more
                    </span>
                  </div>
                  {expanded && <CampaignDetail campaign={c} th={th} />}
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Adaugă proprietate */}
      <section ref={formRef}>
        <div className="flex items-center justify-between gap-4" style={{ borderBottom: `1px solid ${th.divider}`, paddingBottom: "12px", marginBottom: "16px" }}>
          <h3 style={{ color: th.text, fontSize: "1.25rem", fontWeight: 600 }}>Adaugă proprietate nouă</h3>
          <div className="flex items-center gap-2 flex-wrap">
            <button
              onClick={() => setImportLinkOpen(!importLinkOpen)}
              style={{ background: th.inputBg, color: th.muted, border: th.inputBorder, cursor: "pointer", borderRadius: "10px", padding: "8px 14px", fontSize: "0.8rem", fontWeight: 600 }}
              className="flex items-center gap-1.5 hover:opacity-80 transition-opacity"
            >
              <span className="material-symbols-outlined text-[16px]">link</span>
              Import din link
            </button>
            <button
              onClick={() => csvInputRef.current?.click()}
              disabled={importCsvLoading}
              style={{ background: th.inputBg, color: th.muted, border: th.inputBorder, cursor: "pointer", borderRadius: "10px", padding: "8px 14px", fontSize: "0.8rem", fontWeight: 600, opacity: importCsvLoading ? 0.6 : 1 }}
              className="flex items-center gap-1.5 hover:opacity-80 transition-opacity"
            >
              <span className="material-symbols-outlined text-[16px]">upload_file</span>
              {importCsvLoading ? "Se importă..." : "Import CSV"}
            </button>
            <input ref={csvInputRef} type="file" accept=".csv" className="hidden" onChange={handleImportCsv} />
          </div>
        </div>

        {importLinkOpen && (
          <form onSubmit={handleImportLink}
            style={{ background: th.inputBg, border: th.inputBorder, borderRadius: "12px", padding: "12px 16px", marginBottom: "16px" }}
            className="flex items-center gap-3"
          >
            <span className="material-symbols-outlined" style={{ color: th.muted, fontSize: "20px", flexShrink: 0 }}>link</span>
            <input
              required
              type="url"
              value={importLinkUrl}
              onChange={e => setImportLinkUrl(e.target.value)}
              placeholder="Paste link imobiliare.ro sau OLX..."
              style={{ background: "transparent", border: "none", color: th.text, fontSize: "0.875rem", outline: "none", flex: 1, minWidth: 0 }}
            />
            <button type="submit" disabled={importLinkLoading}
              style={{ background: "#2563eb", color: "white", border: "none", cursor: "pointer", borderRadius: "8px", padding: "8px 16px", fontSize: "0.8rem", fontWeight: 600, opacity: importLinkLoading ? 0.6 : 1, whiteSpace: "nowrap", flexShrink: 0 }}>
              {importLinkLoading ? "Se extrage..." : "Extrage date"}
            </button>
            <button type="button" onClick={() => { setImportLinkOpen(false); setImportLinkUrl(""); }}
              style={{ background: "none", border: "none", cursor: "pointer", color: th.muted, flexShrink: 0 }}>
              <span className="material-symbols-outlined text-[20px]">close</span>
            </button>
          </form>
        )}

        {propBanner && <div className="mb-4"><Banner banner={propBanner} onClose={() => setPropBanner(null)} /></div>}

        <form onSubmit={handleAddProperty}
          style={{ background: th.card, border: th.cardBorder }}
          className="rounded-xl p-6 grid grid-cols-1 md:grid-cols-2 gap-5">
          {[
            { label: "Titlu",          key: "title",    type: "text",   required: true },
            { label: "Camere",         key: "rooms",    type: "number", required: true },
            { label: "Suprafață (mp)", key: "sqm",      type: "number", required: true },
            { label: "Preț (€)",       key: "price",    type: "number", required: true },
            { label: "Locație",        key: "location", type: "text",   required: true },
          ].map(({ label, key, type, required }) => (
            <div key={key} className="flex flex-col gap-1.5">
              <label style={labelStyle}>{label}</label>
              <input required={required} type={type} min={type === "number" ? 0 : undefined}
                value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                style={inputStyle} />
            </div>
          ))}
          <div className="flex flex-col gap-1.5">
            <label style={labelStyle}>Tip proprietate</label>
            <select value={form.property_type} onChange={(e) => setForm({ ...form, property_type: e.target.value })}
              style={inputStyle}>
              {PROPERTY_TYPES.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
            </select>
          </div>
          <div className="flex flex-col gap-1.5 md:col-span-2">
            <label style={labelStyle}>Descriere</label>
            <textarea rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })}
              style={{ ...inputStyle, resize: "none" }} />
          </div>
          <div className="md:col-span-2 flex justify-end">
            <button type="submit" disabled={savingProperty}
              style={{ background: "#2563eb", color: "white", border: "none", cursor: "pointer", opacity: savingProperty ? 0.6 : 1 }}
              className="px-8 py-2.5 rounded-lg text-sm font-semibold hover:opacity-90 transition-opacity flex items-center gap-2">
              <span className="material-symbols-outlined text-[18px]">add</span>
              {savingProperty ? "Se adaugă..." : "Adaugă"}
            </button>
          </div>
        </form>
      </section>

      {/* Campaign Wizard Modal */}
      {wizardOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4"
          style={{ background: "rgba(0,0,0,0.75)" }}
          onClick={() => setWizardOpen(false)}
        >
          <div
            onClick={e => e.stopPropagation()}
            style={{ background: th.card, border: th.cardBorder, borderRadius: "24px", padding: "32px", width: "640px", maxWidth: "100%", maxHeight: "85vh", overflow: "auto" }}
          >
            {/* Modal header */}
            <div className="flex items-center justify-between mb-2">
              <div>
                <p style={{ color: th.muted, fontSize: "0.75rem", fontWeight: 600 }}>Pas {wizardStep} din 2</p>
                <h3 style={{ color: th.text, fontSize: "1.25rem", fontWeight: 700, marginTop: "4px" }}>
                  {wizardStep === 1 ? "Selectează proprietatea" : "Confirmă și lansează"}
                </h3>
              </div>
              <button onClick={() => setWizardOpen(false)}
                style={{ background: "none", border: "none", cursor: "pointer", color: th.muted }}>
                <span className="material-symbols-outlined text-[24px]">close</span>
              </button>
            </div>

            {/* Step indicator */}
            <div className="flex items-center gap-2 mb-6">
              {[1, 2].map((s) => (
                <div key={s} className="flex items-center gap-2">
                  <div style={{
                    width: "28px", height: "28px", borderRadius: "50%",
                    background: wizardStep >= s ? "#2563eb" : th.inputBg,
                    color: wizardStep >= s ? "white" : th.muted,
                    display: "flex", alignItems: "center", justifyContent: "center",
                    fontSize: "0.75rem", fontWeight: 700,
                  }}>{s}</div>
                  {s < 2 && <div style={{ width: "40px", height: "2px", background: wizardStep > s ? "#2563eb" : th.inputBg }} />}
                </div>
              ))}
            </div>

            {/* Step 1 */}
            {wizardStep === 1 && (
              <>
                {properties.length === 0 ? (
                  <p style={{ color: th.muted, textAlign: "center", padding: "32px 0", fontSize: "0.875rem" }}>
                    Nu există proprietăți active. Adaugă o proprietate mai întâi.
                  </p>
                ) : (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    {properties.map((p) => (
                      <div
                        key={p.id}
                        onClick={() => { setWizardSelected(p); setWizardStep(2); }}
                        style={{ background: th.inputBg, border: th.cardBorder, borderRadius: "16px", padding: "16px", cursor: "pointer" }}
                        className="hover:opacity-80 transition-opacity"
                      >
                        <div className="flex items-center gap-3 mb-2">
                          <div style={{ background: "rgba(37,99,235,0.15)", width: "36px", height: "36px", borderRadius: "10px", display: "flex", alignItems: "center", justifyContent: "center" }}>
                            <span className="material-symbols-outlined text-[18px]" style={{ color: "#2563eb" }}>home</span>
                          </div>
                          <span style={{ color: th.muted, fontSize: "0.75rem", fontWeight: 600 }}>{p.property_type}</span>
                        </div>
                        <h4 style={{ color: th.text, fontWeight: 600, fontSize: "0.9rem", marginBottom: "4px" }} className="truncate">
                          {p.title}
                        </h4>
                        <p style={{ color: th.muted, fontSize: "0.8rem" }}>
                          €{(p.price || 0).toLocaleString()} · {p.location}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
                <div className="flex justify-end mt-6">
                  <button onClick={() => setWizardOpen(false)}
                    style={{ background: "none", border: th.cardBorder, color: th.muted, cursor: "pointer", borderRadius: "12px", padding: "10px 24px", fontSize: "0.875rem", fontWeight: 600 }}>
                    Anulează
                  </button>
                </div>
              </>
            )}

            {/* Step 2 */}
            {wizardStep === 2 && wizardSelected && (
              <>
                <div style={{ background: th.inputBg, border: th.cardBorder, borderRadius: "16px", padding: "20px", marginBottom: "20px" }}>
                  <div className="flex items-center gap-3 mb-4">
                    <div style={{ background: "rgba(37,99,235,0.15)", width: "44px", height: "44px", borderRadius: "12px", display: "flex", alignItems: "center", justifyContent: "center" }}>
                      <span className="material-symbols-outlined text-[22px]" style={{ color: "#2563eb" }}>home</span>
                    </div>
                    <div>
                      <h4 style={{ color: th.text, fontWeight: 700, fontSize: "1rem" }}>{wizardSelected.title}</h4>
                      <p style={{ color: th.muted, fontSize: "0.8rem" }}>{wizardSelected.property_type}</p>
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    {[
                      { label: "Preț",      value: `€${(wizardSelected.price || 0).toLocaleString()}` },
                      { label: "Locație",   value: wizardSelected.location },
                      { label: "Camere",    value: wizardSelected.rooms },
                      { label: "Suprafață", value: `${wizardSelected.sqm} mp` },
                    ].map(({ label, value }) => (
                      <div key={label}>
                        <p style={{ color: th.muted, fontSize: "0.7rem", fontWeight: 600, textTransform: "uppercase", marginBottom: "2px" }}>{label}</p>
                        <p style={{ color: th.text, fontSize: "0.875rem", fontWeight: 600 }}>{value}</p>
                      </div>
                    ))}
                  </div>
                </div>

                <p style={{ color: th.muted, fontSize: "0.875rem", marginBottom: "24px" }}>
                  Sistemul va găsi leads, va scora și va genera mesaje personalizate (max. 5 leads).
                </p>

                <div className="flex items-center justify-between gap-3">
                  <button onClick={() => setWizardStep(1)}
                    style={{ background: "none", border: th.cardBorder, color: th.muted, cursor: "pointer", borderRadius: "12px", padding: "10px 20px", fontSize: "0.875rem", fontWeight: 600 }}
                    className="flex items-center gap-2">
                    <span className="material-symbols-outlined text-[18px]">arrow_back</span>
                    Înapoi
                  </button>
                  <button
                    onClick={() => launch(wizardSelected.id)}
                    disabled={launching === wizardSelected.id}
                    style={{ background: "#2563eb", color: "white", border: "none", cursor: "pointer", borderRadius: "12px", padding: "12px 28px", fontSize: "0.875rem", fontWeight: 700, opacity: launching === wizardSelected.id ? 0.6 : 1 }}
                    className="flex items-center gap-2"
                  >
                    <span className="material-symbols-outlined text-[18px]">rocket_launch</span>
                    {launching === wizardSelected.id ? "Se lansează..." : "Lansează Campanie"}
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
