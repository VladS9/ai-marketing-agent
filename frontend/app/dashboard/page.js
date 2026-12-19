"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getUser } from "@/lib/api";

const statusColors = {
  hot:       { bg: "rgba(239,68,68,0.15)",   text: "#f87171" },
  warm:      { bg: "rgba(245,158,11,0.15)",  text: "#fbbf24" },
  new:       { bg: "rgba(59,130,246,0.15)",  text: "#60a5fa" },
  contacted: { bg: "rgba(16,185,129,0.15)", text: "#34d399" },
};

const statusLabels = {
  hot: "Calificat",
  warm: "Interesat",
  new: "Nou",
  contacted: "Contactat",
};

export default function DashboardPage() {
  const router = useRouter();
  const [stats, setStats] = useState(null);
  const [properties, setProperties] = useState([]);
  const [leads, setLeads] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isDark, setIsDark] = useState(true);

  useEffect(() => {
    const check = () => setIsDark(!document.documentElement.classList.contains("light"));
    check();
    const obs = new MutationObserver(check);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    return () => obs.disconnect();
  }, []);

  useEffect(() => {
    Promise.all([api.stats(), api.properties(), api.leads()])
      .then(([s, p, l]) => {
        setStats(s);
        setProperties(p);
        setLeads(l.slice(0, 5));
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const CARD_BORDER = isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)";
  const ROW_BORDER  = isDark ? "1px solid rgba(255,255,255,0.05)" : "1px solid rgba(0,0,0,0.06)";
  const BG_PAGE     = isDark ? "#0a0a0f" : "#f8f9fc";
  const BG_CARD     = isDark ? "#111118" : "#ffffff";
  const TEXT_PRIMARY   = isDark ? "#f1f1f9" : "#0d0d1a";
  const TEXT_SECONDARY = isDark ? "#9898b8" : "#555578";
  const BAR_TRACK   = isDark ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)";

  if (loading) {
    return (
      <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "60vh" }}>
        <span style={{ color: TEXT_SECONDARY }}>Se încarcă...</span>
      </div>
    );
  }

  const totalPending = stats?.pending_approval || 0;

  const statCards = [
    {
      label: "TOTAL LEADS",
      value: stats.total_leads,
      delta: "+live",
      deltaColor: "#22c55e",
      barW: "75%",
      barC: "#2563eb",
    },
    {
      label: "PENDING APROBARE",
      value: stats.pending_approval,
      delta: totalPending > 0 ? "acțiune necesară" : "ok",
      deltaColor: totalPending > 0 ? "#f59e0b" : "#22c55e",
      barW: `${Math.min(totalPending * 10, 100)}%`,
      barC: "#f59e0b",
    },
    {
      label: "RATĂ CONVERSIE",
      value: `${stats.conversion_rate}%`,
      delta: `+${stats.conversion_rate}%`,
      deltaColor: "#22c55e",
      barW: `${Math.min(stats.conversion_rate * 5, 100)}%`,
      barC: "#22c55e",
    },
  ];

  return (
    <div style={{ background: BG_PAGE, padding: "40px", display: "flex", flexDirection: "column", gap: "40px" }}>

      <div>
        <h2 style={{ fontSize: "2.5rem", fontWeight: 700, color: TEXT_PRIMARY, margin: 0 }}>
          Bună ziua{getUser()?.name ? `, ${getUser().name}` : ""}!
        </h2>
        <p style={{ fontSize: "1rem", color: TEXT_SECONDARY, marginTop: "8px" }}>
          {new Date().toLocaleDateString("ro-RO", {
            weekday: "long", day: "numeric", month: "long", year: "numeric",
          })}
        </p>
      </div>

      {totalPending > 0 && (
        <div style={{ background: "rgba(37,99,235,0.1)", border: "1px solid rgba(37,99,235,0.25)", borderRadius: "16px", padding: "20px 32px", display: "flex", alignItems: "center", gap: "16px" }}>
          <span className="material-symbols-outlined" style={{ color: "#2563eb", fontSize: "22px" }}>
            notifications_active
          </span>
          <div style={{ flex: 1, fontSize: "1rem", color: TEXT_PRIMARY }}>
            <strong>{totalPending} mesaje</strong> așteaptă aprobarea ta
          </div>
          <button
            onClick={() => router.push("/dashboard/aprobare")}
            style={{ background: "#2563eb", color: "white", padding: "10px 24px", borderRadius: "12px", border: "none", fontSize: "0.875rem", fontWeight: 600, cursor: "pointer" }}
          >
            Aprobă acum →
          </button>
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "24px" }}>
        {statCards.map((s) => (
          <div key={s.label} style={{ background: BG_CARD, border: CARD_BORDER, borderRadius: "16px", padding: "32px" }}>
            <p style={{ fontSize: "0.75rem", fontWeight: 600, color: TEXT_SECONDARY, textTransform: "uppercase", letterSpacing: "0.08em", margin: "0 0 16px" }}>
              {s.label}
            </p>
            <h3 style={{ fontSize: "3.75rem", fontWeight: 700, color: TEXT_PRIMARY, lineHeight: 1, margin: 0 }}>
              {s.value}
            </h3>
            <span style={{ fontSize: "0.75rem", color: s.deltaColor, display: "flex", alignItems: "center", gap: "4px", marginTop: "8px" }}>
              <span className="material-symbols-outlined" style={{ fontSize: "14px" }}>trending_up</span>
              {s.delta}
            </span>
            <div style={{ height: "3px", background: BAR_TRACK, borderRadius: "2px", marginTop: "20px" }}>
              <div style={{ height: "100%", borderRadius: "2px", background: s.barC, width: s.barW }} />
            </div>
          </div>
        ))}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "24px" }}>

        {/* Activity card */}
        <div style={{ background: BG_CARD, border: CARD_BORDER, borderRadius: "16px", padding: "32px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "24px" }}>
            <h3 style={{ fontSize: "1.125rem", fontWeight: 600, color: TEXT_PRIMARY, margin: 0 }}>
              Activitate recentă
            </h3>
            <a href="/dashboard/leads" style={{ fontSize: "0.875rem", color: "#2563eb", textDecoration: "none", cursor: "pointer" }}>
              Vezi toate →
            </a>
          </div>
          {leads.length === 0 ? (
            <p style={{ color: TEXT_SECONDARY, textAlign: "center", padding: "24px 0" }}>
              Niciun lead. Lansează o campanie!
            </p>
          ) : (
            leads.map((lead) => {
              const sc = statusColors[lead.status] || statusColors.new;
              return (
                <div key={lead.id} style={{ display: "flex", alignItems: "center", gap: "12px", padding: "16px 0", borderBottom: ROW_BORDER }}>
                  <div style={{ width: "36px", height: "36px", borderRadius: "50%", background: sc.bg, display: "flex", alignItems: "center", justifyContent: "center", fontSize: "11px", fontWeight: 600, color: sc.text, flexShrink: 0 }}>
                    #{lead.id}
                  </div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: "1rem", color: TEXT_PRIMARY, fontWeight: 500, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {(lead.what_they_want || "").slice(0, 45)}
                    </div>
                    <div style={{ fontSize: "0.875rem", color: TEXT_SECONDARY, marginTop: "4px" }}>
                      {lead.source} · {lead.location || "Timișoara"}
                    </div>
                  </div>
                  <span style={{ fontSize: "0.75rem", fontWeight: 600, padding: "4px 10px", borderRadius: "8px", background: sc.bg, color: sc.text, whiteSpace: "nowrap" }}>
                    {statusLabels[lead.status] || "Nou"}
                  </span>
                </div>
              );
            })
          )}
        </div>

        {/* Properties card */}
        <div style={{ background: BG_CARD, border: CARD_BORDER, borderRadius: "16px", padding: "32px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "24px" }}>
            <h3 style={{ fontSize: "1.125rem", fontWeight: 600, color: TEXT_PRIMARY, margin: 0 }}>
              Proprietăți active
            </h3>
            <a href="/dashboard/campanii" style={{ fontSize: "0.875rem", color: "#2563eb", textDecoration: "none", cursor: "pointer" }}>
              Lansează →
            </a>
          </div>
          {properties.length === 0 ? (
            <p style={{ color: TEXT_SECONDARY, textAlign: "center", padding: "24px 0" }}>
              Nicio proprietate. Adaugă una din Campanii.
            </p>
          ) : (
            properties.map((p) => (
              <div key={p.id} style={{ padding: "20px 0", borderBottom: ROW_BORDER }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "6px" }}>
                  <div>
                    <div style={{ fontSize: "1rem", fontWeight: 600, color: TEXT_PRIMARY }}>{p.title}</div>
                    <div style={{ fontSize: "0.875rem", color: TEXT_SECONDARY, marginTop: "2px" }}>{p.location}</div>
                  </div>
                  <div style={{ fontSize: "1rem", fontWeight: 700, color: "#2563eb", marginLeft: "12px", whiteSpace: "nowrap" }}>
                    €{(p.price || 0).toLocaleString()}
                  </div>
                </div>
                <div style={{ display: "flex", gap: "16px", fontSize: "0.875rem", color: TEXT_SECONDARY, margin: "8px 0 10px" }}>
                  <span><span style={{ color: TEXT_PRIMARY, fontWeight: 500 }}>{p.leads_found}</span> leads</span>
                  <span><span style={{ color: TEXT_PRIMARY, fontWeight: 500 }}>{p.interested_leads}</span> interesați</span>
                  <span><span style={{ color: TEXT_PRIMARY, fontWeight: 500 }}>{p.messages_sent}</span> mesaje</span>
                </div>
                <div style={{ height: "3px", background: BAR_TRACK, borderRadius: "2px" }}>
                  <div style={{ height: "100%", background: "#2563eb", borderRadius: "2px", width: `${Math.max(p.progress || 0, 2)}%` }} />
                </div>
              </div>
            ))
          )}
        </div>

      </div>
    </div>
  );
}
