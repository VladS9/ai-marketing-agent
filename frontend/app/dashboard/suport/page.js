"use client";
import { useEffect, useState } from "react";

export default function SuportPage() {
  const [isDark, setIsDark] = useState(true);

  useEffect(() => {
    const check = () => setIsDark(!document.documentElement.classList.contains("light"));
    check();
    const obs = new MutationObserver(check);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    return () => obs.disconnect();
  }, []);

  const th = {
    text:       isDark ? "#f1f1f9" : "#0d0d1a",
    muted:      isDark ? "#9898b8" : "#555578",
    card:       isDark ? "#111118" : "#ffffff",
    cardBorder: isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)",
  };

  const faqs = [
    { icon: "rocket_launch", title: "Cum lansez o campanie?", desc: "Adaugă întâi leads (manual, CSV sau din formulare ads), apoi mergi la Campanii → selectează o proprietate → apasă 'Lansează Campanie'. AI-ul califică lead-urile și pregătește mesaje personalizate, pe care le aprobi și le trimiți tu." },
    { icon: "chat_bubble", title: "Cum aprob și trimit mesajele?", desc: "În pagina Aprobare Mesaje găsești toate mesajele generate de AI. Verifici, editezi dacă vrei, apoi apeși 'Deschide în WhatsApp' — se deschide conversația cu mesajul precompletat, îl trimiți tu și apeși 'Am trimis'." },
    { icon: "group", title: "Ce înseamnă scorurile lead-urilor?", desc: "Scorul (0-100) indică cât de potrivit e un lead pentru proprietatea ta. Calificat (70+) înseamnă interes ridicat, Interesat (40-70) interes mediu, sub 40 interes scăzut." },
    { icon: "smartphone", title: "De ce nu se trimit mesajele automat?", desc: "Prin design. Trimiterea automată prin API-uri neoficiale încalcă termenii WhatsApp și riscă banarea numărului agenției. Link-ul wa.me deschide WhatsApp-ul tău cu mesajul gata scris — tu doar apeși Trimite." },
    { icon: "home", title: "Cum adaug o proprietate nouă?", desc: "Mergi la Campanii → scroll jos până la 'Adaugă proprietate'. Completează detaliile (tip, camere, preț, locație) și apasă Adaugă." },
    { icon: "help", title: "De unde vin lead-urile?", desc: "Doar din surse cu consimțământ: formulare de lead-gen din reclame (Meta/Google Ads), liste proprii ale agenției (import CSV/CRM) sau adăugare manuală. Aplicația nu extrage contacte de pe Facebook sau OLX." },
  ];

  return (
    <div className="flex flex-col gap-10 pt-2">
      <div>
        <h2 style={{ color: th.text }} className="text-4xl font-bold tracking-tight">Suport</h2>
        <p style={{ color: th.muted }} className="text-lg mt-2">Ajutor și documentație pentru AI Marketing Agent.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {faqs.map((item) => (
          <div key={item.title} style={{ background: th.card, border: th.cardBorder }} className="rounded-2xl p-7 hover:opacity-90 transition-all">
            <div className="flex items-start gap-4">
              <div className="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0"
                style={{ background: "rgba(37,99,235,0.15)" }}>
                <span className="material-symbols-outlined text-2xl" style={{ color: "#2563eb" }}>{item.icon}</span>
              </div>
              <div>
                <h4 style={{ color: th.text }} className="text-base font-semibold mb-2">{item.title}</h4>
                <p style={{ color: th.muted }} className="text-sm leading-relaxed">{item.desc}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="rounded-2xl p-8" style={{ background: "rgba(37,99,235,0.06)", border: "1px solid rgba(37,99,235,0.2)" }}>
        <div className="flex items-center gap-4 mb-4">
          <span className="material-symbols-outlined text-3xl" style={{ color: "#2563eb" }}>support_agent</span>
          <div>
            <h3 style={{ color: th.text }} className="text-lg font-semibold">Contact Suport Tehnic</h3>
            <p style={{ color: th.muted }} className="text-sm">Strian Vlad · AI Marketing Solutions</p>
          </div>
        </div>
        <p style={{ color: th.muted }} className="text-sm">
          Pentru probleme tehnice sau întrebări despre sistem, contactează echipa de suport.
          Includeți un screenshot cu eroarea și pașii pentru reproducere.
        </p>
      </div>
    </div>
  );
}
