"use client";
import { Fragment, useEffect, useState } from "react";
import { api } from "@/lib/api";

const STATUS_LABELS = {
  hot: "Calificat",
  warm: "Interesat",
  new: "Nou",
  contacted: "Contactat",
};

const STATUS_FILTERS = [
  { id: "all",       label: "Toate" },
  { id: "new",       label: "Nou" },
  { id: "contacted", label: "Contactat" },
  { id: "hot",       label: "Calificat" },
  { id: "warm",      label: "Interesat" },
];

const SOURCE_FILTERS = [
  { id: "all",        label: "Toate" },
  { id: "manual",     label: "Adăugat manual" },
  { id: "csv_import", label: "Import CSV" },
  { id: "meta_ads",   label: "Meta Ads" },
  { id: "crm_import", label: "CRM agenție" },
];

const PRIORITY_FILTERS = [
  { id: "all",    label: "Toate" },
  { id: "high",   label: "Înaltă" },
  { id: "medium", label: "Medie" },
  { id: "low",    label: "Scăzută" },
];

const STATUS_BADGE_COLORS = {
  hot:       { background: "rgba(16,185,129,0.15)", color: "#34d399" },
  warm:      { background: "rgba(245,158,11,0.15)",  color: "#fbbf24" },
  new:       { background: "rgba(59,130,246,0.15)",  color: "#60a5fa" },
};

function priorityInfo(score, muted, inputBg) {
  if (score >= 70) return { id: "high",   label: "Prioritate Înaltă", style: { background: "rgba(16,185,129,0.15)", color: "#34d399" } };
  if (score >= 40) return { id: "medium", label: "Prioritate Medie",  style: { background: "rgba(245,158,11,0.15)",  color: "#fbbf24" } };
  return              { id: "low",    label: "Prioritate Scăzută", style: { background: inputBg, color: muted } };
}

function statusBadgeStyle(status, muted, inputBg) {
  return STATUS_BADGE_COLORS[status] || { background: inputBg, color: muted };
}

function LeadDetail({ lead, th }) {
  return (
    <tr style={{ background: th.card, borderBottom: th.rowBorder }}>
      <td colSpan={6} className="px-6 py-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <p style={{ color: th.muted }} className="text-xs font-semibold uppercase tracking-wider mb-2">Ce caută</p>
            <p style={{ color: th.text }} className="text-sm">{lead.what_they_want || "—"}</p>
          </div>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <p style={{ color: th.muted }} className="text-xs font-semibold uppercase tracking-wider mb-1">Buget</p>
              <p style={{ color: th.text }}>{lead.budget ? `€${lead.budget.toLocaleString()}` : "—"}</p>
            </div>
            <div>
              <p style={{ color: th.muted }} className="text-xs font-semibold uppercase tracking-wider mb-1">Locație</p>
              <p style={{ color: th.text }}>{lead.location || "—"}</p>
            </div>
            <div>
              <p style={{ color: th.muted }} className="text-xs font-semibold uppercase tracking-wider mb-1">Tip</p>
              <p style={{ color: th.text }}>{lead.lead_type === "renter" ? "Chiriaș" : "Cumpărător"}</p>
            </div>
            <div>
              <p style={{ color: th.muted }} className="text-xs font-semibold uppercase tracking-wider mb-1">Înregistrat</p>
              <p style={{ color: th.text }}>{lead.created_at ? new Date(lead.created_at).toLocaleDateString("ro-RO") : "—"}</p>
            </div>
          </div>
        </div>
      </td>
    </tr>
  );
}

function AddLeadModal({ th, onClose, onSaved }) {
  const [form, setForm] = useState({
    name: "", phone: "", what_they_want: "", budget: 0,
    location: "", lead_type: "buyer", source: "manual",
  });
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);

  function set(k, v) { setForm((f) => ({ ...f, [k]: v })); }

  async function save() {
    if (!form.what_they_want.trim()) { alert("Completează ce caută lead-ul."); return; }
    if (!consent) { alert("Confirmă temeiul legal de contact."); return; }
    setBusy(true);
    try {
      await api.addLead({ ...form, budget: Number(form.budget) || 0, consent_confirmed: consent });
      onSaved();
      onClose();
    } catch (e) { alert("Eroare: " + e.message); }
    finally { setBusy(false); }
  }

  const inputStyle = { background: th.inputBg, border: th.inputBorder, color: th.text, borderRadius: "10px", padding: "10px 12px", fontSize: "0.875rem", width: "100%", outline: "none" };

  return (
    <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.6)", zIndex: 100 }} className="flex items-center justify-center p-4" onClick={onClose}>
      <div style={{ background: th.card, border: th.cardBorder, borderRadius: "20px", padding: "28px", width: "100%", maxWidth: "520px" }} onClick={(e) => e.stopPropagation()}>
        <h3 style={{ color: th.text }} className="text-xl font-bold mb-5">Adaugă lead</h3>
        <div className="grid grid-cols-2 gap-4 mb-4">
          <input style={inputStyle} placeholder="Nume" value={form.name} onChange={(e) => set("name", e.target.value)} />
          <input style={inputStyle} placeholder="Telefon (07xx...)" value={form.phone} onChange={(e) => set("phone", e.target.value)} />
          <input style={inputStyle} placeholder="Buget (EUR)" type="number" value={form.budget} onChange={(e) => set("budget", e.target.value)} />
          <input style={inputStyle} placeholder="Locație" value={form.location} onChange={(e) => set("location", e.target.value)} />
          <select style={inputStyle} value={form.lead_type} onChange={(e) => set("lead_type", e.target.value)}>
            <option value="buyer">Cumpărător</option>
            <option value="renter">Chiriaș</option>
          </select>
          <select style={inputStyle} value={form.source} onChange={(e) => set("source", e.target.value)}>
            <option value="manual">Adăugat manual</option>
            <option value="crm_import">Din CRM-ul agenției</option>
          </select>
        </div>
        <textarea style={{ ...inputStyle, resize: "none", marginBottom: "16px" }} rows={3}
          placeholder="Ce caută? (ex: apartament 2 camere, zona Lipovei, max 100.000€)"
          value={form.what_they_want} onChange={(e) => set("what_they_want", e.target.value)} />
        <label className="flex items-start gap-2 mb-5 cursor-pointer">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-1" />
          <span style={{ color: th.muted }} className="text-xs">
            Confirm că această persoană și-a dat acordul să fie contactată sau că există
            o relație/temei legal pentru contact (client existent, cerere directă etc.).
          </span>
        </label>
        <div className="flex justify-end gap-3">
          <button onClick={onClose} style={{ color: th.muted, background: "transparent", border: "none", cursor: "pointer" }} className="text-sm px-4 py-2">Anulează</button>
          <button onClick={save} disabled={busy}
            style={{ background: "#2563eb", color: "white", border: "none", cursor: "pointer", borderRadius: "10px", padding: "10px 24px", fontSize: "0.875rem", fontWeight: 600, opacity: busy ? 0.6 : 1 }}>
            {busy ? "..." : "Salvează lead"}
          </button>
        </div>
      </div>
    </div>
  );
}

function parseLeadsCSV(textContent) {
  const lines = textContent.split(/\r?\n/).filter((l) => l.trim());
  if (lines.length < 2) return [];
  const headers = lines[0].split(",").map((h) => h.trim().toLowerCase());
  return lines.slice(1).map((line) => {
    const cols = line.split(",").map((c) => c.trim());
    const row = {};
    headers.forEach((h, i) => { row[h] = cols[i] || ""; });
    return {
      name: row.name || row.nume || "",
      phone: row.phone || row.telefon || "",
      what_they_want: row.what_they_want || row.cerinta || row["ce cauta"] || "",
      budget: Number(row.budget || row.buget || 0) || 0,
      location: row.location || row.locatie || "",
      lead_type: (row.lead_type || row.tip || "buyer") === "renter" ? "renter" : "buyer",
    };
  });
}

export default function LeadsPage() {
  const [leads, setLeads] = useState([]);
  const [filter, setFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [sourceFilter, setSourceFilter] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [expandedId, setExpandedId] = useState(null);
  const [isDark, setIsDark] = useState(true);
  const [showAdd, setShowAdd] = useState(false);
  const [importing, setImporting] = useState(false);

  useEffect(() => {
    const check = () => setIsDark(!document.documentElement.classList.contains("light"));
    check();
    const obs = new MutationObserver(check);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    return () => obs.disconnect();
  }, []);

  useEffect(() => {
    setLoading(true);
    api.leads(filter).then(setLeads).finally(() => setLoading(false));
  }, [filter]);

  const th = {
    bg:          isDark ? "#0a0a0f" : "#f8f9fc",
    card:        isDark ? "#111118" : "#ffffff",
    cardBorder:  isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)",
    text:        isDark ? "#f1f1f9" : "#0d0d1a",
    muted:       isDark ? "#9898b8" : "#555578",
    rowBorder:   isDark ? "1px solid rgba(255,255,255,0.05)" : "1px solid rgba(0,0,0,0.06)",
    inputBg:     isDark ? "#111118" : "#f0f2f8",
    inputBorder: isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)",
  };

  const filteredLeads = leads.filter((l) => {
    if (search.trim()) {
      const q = search.trim().toLowerCase();
      const hay = `${l.phone || ""} ${l.name || ""} ${l.what_they_want || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    if (sourceFilter !== "all" && !(l.source || "").toLowerCase().includes(sourceFilter)) return false;
    if (priorityFilter !== "all" && priorityInfo(l.score, th.muted, th.inputBg).id !== priorityFilter) return false;
    return true;
  });

  function reload() {
    setLoading(true);
    api.leads(filter).then(setLeads).finally(() => setLoading(false));
  }

  async function handleCSVFile(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    const parsed = parseLeadsCSV(await file.text());
    if (parsed.length === 0) { alert("CSV gol sau format nerecunoscut. Coloane așteptate: name,phone,what_they_want,budget,location,lead_type"); return; }
    const confirmed = confirm(
      `Import ${parsed.length} lead-uri.\n\nConfirmi că agenția are temei legal ` +
      `(consimțământ sau relație existentă) pentru contactarea TUTUROR persoanelor din listă?`
    );
    if (!confirmed) return;
    setImporting(true);
    try {
      const r = await api.importLeadsCSV(parsed, true);
      alert(`Importate: ${r.imported}${r.errors?.length ? ` · Erori: ${r.errors.length}` : ""}`);
      reload();
    } catch (err) { alert("Eroare: " + err.message); }
    finally { setImporting(false); }
  }

  return (
    <div className="flex flex-col gap-6">
      {showAdd && <AddLeadModal th={th} onClose={() => setShowAdd(false)} onSaved={reload} />}
      <div className="flex items-start justify-between flex-wrap gap-4">
        <div>
          <h2 style={{ color: th.text }} className="text-headline-lg font-bold tracking-tight">Gestionare Leads</h2>
          <p style={{ color: th.muted }} className="text-body-lg mt-1">
            Lead-uri din surse cu consimțământ: formulare ads, CRM-ul agenției sau adăugate manual.
          </p>
        </div>
        <div className="flex gap-3">
          <label
            style={{ background: th.inputBg, color: th.text, border: th.inputBorder, borderRadius: "10px", padding: "10px 18px", fontSize: "0.8rem", fontWeight: 600, cursor: "pointer", opacity: importing ? 0.6 : 1 }}
            className="flex items-center gap-2">
            <span className="material-symbols-outlined text-[18px]">upload_file</span>
            {importing ? "Se importă..." : "Import CSV"}
            <input type="file" accept=".csv,text/csv" className="hidden" onChange={handleCSVFile} disabled={importing} />
          </label>
          <button onClick={() => setShowAdd(true)}
            style={{ background: "#2563eb", color: "white", border: "none", cursor: "pointer", borderRadius: "10px", padding: "10px 18px", fontSize: "0.8rem", fontWeight: 600 }}
            className="flex items-center gap-2">
            <span className="material-symbols-outlined text-[18px]">person_add</span>
            Adaugă lead
          </button>
        </div>
      </div>

      {/* Filter bar */}
      <div className="sticky top-0 z-30 flex flex-col gap-4 py-3" style={{ background: th.bg }}>
        <div className="flex items-center rounded-lg px-3 py-2.5 w-full max-w-md"
          style={{ background: th.inputBg, border: th.inputBorder }}>
          <span className="material-symbols-outlined text-sm mr-2" style={{ color: th.muted }}>search</span>
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="bg-transparent border-none text-sm focus:ring-0 w-full p-0"
            style={{ color: th.text }}
            placeholder="Caută după număr, nume sau ce caută..."
          />
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex gap-2 flex-wrap">
            {STATUS_FILTERS.map((f) => (
              <button
                key={f.id}
                onClick={() => setFilter(f.id)}
                style={
                  filter === f.id
                    ? { background: "#2563eb", color: "white", border: "none" }
                    : { background: th.inputBg, color: th.muted, border: th.inputBorder }
                }
                className="px-4 py-1.5 rounded-lg text-xs font-semibold transition-colors cursor-pointer"
              >
                {f.label}
              </button>
            ))}
          </div>

          <select
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors cursor-pointer"
            style={{ background: th.inputBg, color: th.muted, border: th.inputBorder }}
          >
            {SOURCE_FILTERS.map((s) => (
              <option key={s.id} value={s.id}>Sursă: {s.label}</option>
            ))}
          </select>

          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors cursor-pointer"
            style={{ background: th.inputBg, color: th.muted, border: th.inputBorder }}
          >
            {PRIORITY_FILTERS.map((p) => (
              <option key={p.id} value={p.id}>Prioritate: {p.label}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Table */}
      <div style={{ background: th.card, border: th.cardBorder }} className="rounded-xl overflow-hidden">
        {loading ? (
          <div style={{ color: th.muted }} className="p-8 text-center text-sm">Se încarcă...</div>
        ) : filteredLeads.length === 0 ? (
          <div style={{ color: th.muted }} className="p-8 text-center text-sm">Niciun lead găsit.</div>
        ) : (
          <table className="w-full text-left">
            <thead>
              <tr style={{ borderBottom: th.rowBorder }}>
                {["Lead", "Caută", "Telefon", "Prioritate", "Sursă", "Status"].map((h) => (
                  <th key={h} style={{ color: th.muted }} className="px-6 py-4 text-xs font-semibold uppercase tracking-wider">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filteredLeads.map((l) => {
                const priority = priorityInfo(l.score, th.muted, th.inputBg);
                const badgeStyle = statusBadgeStyle(l.status, th.muted, th.inputBg);
                return (
                  <Fragment key={l.id}>
                    <tr
                      onClick={() => setExpandedId(expandedId === l.id ? null : l.id)}
                      style={{ borderBottom: th.rowBorder, cursor: "pointer" }}
                      className="transition-colors hover:opacity-80"
                    >
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0"
                            style={{ background: "rgba(37,99,235,0.2)", color: "#2563eb" }}>
                            {(l.name || `#${l.id}`).slice(0, 2).toUpperCase()}
                          </div>
                          <span style={{ color: th.text }} className="text-base">#{l.id}</span>
                          <span className={`material-symbols-outlined text-[18px] transition-transform ${expandedId === l.id ? "rotate-180" : ""}`}
                            style={{ color: th.muted }}>
                            expand_more
                          </span>
                        </div>
                      </td>
                      <td style={{ color: th.muted }} className="px-6 py-4 text-base max-w-xs truncate">
                        {(l.what_they_want || "").slice(0, 50)}
                      </td>
                      <td style={{ color: th.text }} className="px-6 py-4 text-base">{l.phone || "—"}</td>
                      <td className="px-6 py-4">
                        <span style={{ ...priority.style, padding: "4px 10px", borderRadius: "6px", fontSize: "0.75rem", fontWeight: 600 }}>
                          {priority.label}
                        </span>
                      </td>
                      <td style={{ color: th.muted }} className="px-6 py-4 text-base">{l.source}</td>
                      <td className="px-6 py-4">
                        <span style={{ ...badgeStyle, padding: "4px 10px", borderRadius: "6px", fontSize: "0.75rem", fontWeight: 600 }}>
                          {STATUS_LABELS[l.status] || l.status}
                        </span>
                      </td>
                    </tr>
                    {expandedId === l.id && <LeadDetail lead={l} th={th} />}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
