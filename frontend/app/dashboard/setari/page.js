"use client";
import { useState, useEffect } from "react";
import { api, getUser } from "@/lib/api";

export default function SetariPage() {
  const [stats, setStats] = useState(null);
  const [isDark, setIsDark] = useState(true);

  const user = getUser();
  const isAdmin = user?.role === "admin";
  const isAdminOrManager = user?.role === "admin" || user?.role === "manager";

  useEffect(() => {
    const check = () => setIsDark(!document.documentElement.classList.contains("light"));
    check();
    const obs = new MutationObserver(check);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    return () => obs.disconnect();
  }, []);

  useEffect(() => {
    api.stats().then(setStats).catch(console.error);
  }, []);

  const th = {
    text:       isDark ? "#f1f1f9" : "#0d0d1a",
    muted:      isDark ? "#9898b8" : "#555578",
    card:       isDark ? "#111118" : "#ffffff",
    cardBorder: isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)",
    rowBorder:  isDark ? "1px solid rgba(255,255,255,0.05)" : "1px solid rgba(0,0,0,0.06)",
    divider:    isDark ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.08)",
  };

  return (
    <div className="flex flex-col gap-10 pt-2">
      <div>
        <h2 style={{ color: th.text }} className="text-4xl font-bold tracking-tight">Setări</h2>
        <p style={{ color: th.muted }} className="text-lg mt-2">Configurare cont și sistem.</p>
      </div>

      {/* Status servicii */}
      {isAdmin && (
        <section>
          <h3 style={{ color: th.text }} className="text-xl font-semibold mb-5 flex items-center gap-2">
            <span className="material-symbols-outlined" style={{ color: "#2563eb" }}>settings_suggest</span>
            Status Servicii
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {[
              { label: "WhatsApp", icon: "smartphone", ok: true, detail: "trimitere manuală via wa.me" },
              { label: "Claude AI", icon: "psychology", ok: true, detail: "claude-sonnet-4-6" },
              { label: "Database", icon: "database", ok: !!stats, detail: "PostgreSQL" },
            ].map((s) => (
              <div key={s.label} style={{ background: th.card, border: th.cardBorder }} className="rounded-2xl p-6 flex items-center gap-4">
                <div className="w-12 h-12 rounded-xl flex items-center justify-center"
                  style={{ background: s.ok ? "rgba(16,185,129,0.12)" : "rgba(239,68,68,0.12)" }}>
                  <span className="material-symbols-outlined text-2xl"
                    style={{ color: s.ok ? "#34d399" : "#f87171" }}>{s.icon}</span>
                </div>
                <div>
                  <div style={{ color: th.text }} className="text-sm font-semibold">{s.label}</div>
                  <div className="text-xs mt-0.5" style={{ color: s.ok ? "#34d399" : "#f87171" }}>
                    {s.ok ? "Online" : "Offline"} · {s.detail}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Profil */}
      <section>
        <h3 style={{ color: th.text }} className="text-xl font-semibold mb-5 flex items-center gap-2">
          <span className="material-symbols-outlined" style={{ color: "#2563eb" }}>manage_accounts</span>
          Profilul meu
        </h3>
        <div style={{ background: th.card, border: th.cardBorder }} className="rounded-2xl p-8">
          <div className="flex items-center gap-5 mb-8">
            <div className="w-16 h-16 rounded-2xl flex items-center justify-center text-white text-2xl font-bold"
              style={{ background: "#2563eb" }}>
              {(user?.name || "U").slice(0, 2).toUpperCase()}
            </div>
            <div>
              <div style={{ color: th.text }} className="text-xl font-semibold">{user?.name || "Administrator"}</div>
              <div style={{ color: th.muted }} className="text-sm mt-0.5">{user?.email}</div>
              <span className="inline-block mt-2 text-xs font-bold uppercase tracking-wider px-3 py-1 rounded-lg"
                style={{ background: "rgba(37,99,235,0.2)", color: "#2563eb" }}>
                {user?.role || "admin"}
              </span>
            </div>
          </div>
          <div style={{ color: th.muted, borderTop: th.rowBorder }} className="grid grid-cols-2 gap-4 text-sm pt-6">
            <div>Client ID: <span style={{ color: th.text }} className="font-medium">{user?.client_id || 1}</span></div>
            <div>Rol: <span style={{ color: th.text }} className="font-medium">{user?.role}</span></div>
          </div>
        </div>
      </section>

      {/* Statistici DB */}
      {stats && isAdminOrManager && (
        <section>
          <h3 style={{ color: th.text }} className="text-xl font-semibold mb-5 flex items-center gap-2">
            <span className="material-symbols-outlined" style={{ color: "#2563eb" }}>bar_chart</span>
            Statistici Sistem
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-5">
            {[
              { label: "Leads totale",    value: stats.total_leads,        icon: "group" },
              { label: "Mesaje totale",   value: stats.total_messages,     icon: "chat_bubble" },
              { label: "WA trimise",      value: stats.sent_whatsapp,      icon: "smartphone" },
              { label: "Proprietăți",     value: stats.active_properties,  icon: "home" },
            ].map(s => (
              <div key={s.label} style={{ background: th.card, border: th.cardBorder }} className="rounded-2xl p-6">
                <span className="material-symbols-outlined text-2xl" style={{ color: "#2563eb" }}>{s.icon}</span>
                <div style={{ color: th.text }} className="text-3xl font-bold mt-3">{s.value}</div>
                <div style={{ color: th.muted }} className="text-xs mt-1">{s.label}</div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
