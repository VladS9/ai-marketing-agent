import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from html import escape
from dotenv import load_dotenv
load_dotenv()

from database.connection import SessionLocal
from database.models import Client, Lead, Message, Property, Campaign, Notification

st.set_page_config(
    page_title="AI Marketing Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── TEMA ──────────────────────────────────────────────
if "theme" not in st.session_state:
    st.session_state.theme = "dark"

DARK = """
<style>
[data-testid="stAppViewContainer"] { background: #0f0f17; }
[data-testid="stSidebar"] { background: #0b0b18 !important; }
[data-testid="stSidebar"] * { color: rgba(255,255,255,0.6) !important; }
.stMetric { background: #16162a; border: 1px solid rgba(255,255,255,0.07); border-radius: 12px; padding: 16px !important; }
.stMetric label { color: #9898b8 !important; font-size: 12px !important; }
.stMetric [data-testid="stMetricValue"] { color: #f0f0f8 !important; font-size: 28px !important; font-weight: 700 !important; }
.stMetric [data-testid="stMetricDelta"] { font-size: 11px !important; }
div[data-testid="stVerticalBlock"] > div { color: #f0f0f8; }
.stMarkdown p, .stMarkdown li { color: #9898b8 !important; }
h1,h2,h3 { color: #f0f0f8 !important; }
.stExpander { background: #16162a !important; border: 1px solid rgba(255,255,255,0.07) !important; border-radius: 12px !important; }
.stTextArea textarea { background: #1c1c35 !important; color: #f0f0f8 !important; border: 1px solid rgba(255,255,255,0.1) !important; border-radius: 8px !important; }
.stButton button { border-radius: 8px !important; font-weight: 500 !important; }
.stButton button[kind="primary"] { background: #4f8ef7 !important; border: none !important; }
.stSelectbox select, .stSlider { color: #f0f0f8 !important; }
.stTabs [data-baseweb="tab-list"] { background: #16162a !important; border-radius: 10px !important; padding: 4px !important; }
.stTabs [data-baseweb="tab"] { color: #9898b8 !important; border-radius: 8px !important; }
.stTabs [aria-selected="true"] { background: #4f8ef7 !important; color: white !important; }
.stAlert { border-radius: 10px !important; }
.stDataFrame { border-radius: 10px !important; overflow: hidden; }
.block-container { padding-top: 1.5rem !important; padding-bottom: 2rem !important; }
.stForm { background: #16162a !important; border: 1px solid rgba(255,255,255,0.07) !important; border-radius: 12px !important; padding: 16px !important; }
</style>
"""

LIGHT = """
<style>
[data-testid="stAppViewContainer"] { background: #f7f8fc; }
[data-testid="stSidebar"] { background: #111128 !important; }
[data-testid="stSidebar"] * { color: rgba(255,255,255,0.6) !important; }
.stMetric { background: #ffffff; border: 1px solid rgba(0,0,0,0.07); border-radius: 12px; padding: 16px !important; }
.stMetric label { color: #555578 !important; font-size: 12px !important; }
.stMetric [data-testid="stMetricValue"] { color: #111128 !important; font-size: 28px !important; font-weight: 700 !important; }
.stExpander { background: #ffffff !important; border: 1px solid rgba(0,0,0,0.07) !important; border-radius: 12px !important; }
.stTextArea textarea { background: #f0f4ff !important; color: #111128 !important; border: 1px solid rgba(0,0,0,0.1) !important; border-radius: 8px !important; }
.stButton button { border-radius: 8px !important; font-weight: 500 !important; }
.stButton button[kind="primary"] { background: #2563eb !important; border: none !important; }
.stTabs [data-baseweb="tab-list"] { background: #eef0f7 !important; border-radius: 10px !important; padding: 4px !important; }
.stTabs [data-baseweb="tab"] { color: #555578 !important; border-radius: 8px !important; }
.stTabs [aria-selected="true"] { background: #2563eb !important; color: white !important; }
.block-container { padding-top: 1.5rem !important; padding-bottom: 2rem !important; }
.stForm { background: #ffffff !important; border: 1px solid rgba(0,0,0,0.07) !important; border-radius: 12px !important; padding: 16px !important; }
</style>
"""

st.markdown(DARK if st.session_state.theme == "dark" else LIGHT, unsafe_allow_html=True)


def get_db():
    return SessionLocal()


def require_admin():
    """Dashboard-ul vede datele tuturor agențiilor, deci cere cont de admin."""
    if st.session_state.get("is_admin"):
        return
    from fastapi_app import User, verify_password

    st.markdown("## 🔒 Autentificare admin")
    with st.form("login"):
        email = st.text_input("Email")
        password = st.text_input("Parolă", type="password")
        if st.form_submit_button("Conectare"):
            db = get_db()
            try:
                user = db.query(User).filter(User.email == email).first()
                ok = bool(user and user.role == "admin" and verify_password(password, user.password_hash))
            finally:
                db.close()
            if ok:
                st.session_state.is_admin = True
                st.rerun()
            st.error("Email sau parolă greșită")
    st.stop()


require_admin()


def get_stats():
    db = get_db()
    try:
        return {
            "total_leads": db.query(Lead).count(),
            "hot_leads": db.query(Lead).filter(Lead.status == "hot").count(),
            "warm_leads": db.query(Lead).filter(Lead.status == "warm").count(),
            "contacted": db.query(Lead).filter(Lead.status == "contacted").count(),
            "total_messages": db.query(Message).count(),
            "pending": db.query(Message).filter(Message.message_type == "pending_approval").count(),
            "sent_wa": db.query(Message).filter(Message.message_type == "whatsapp").count(),
            "sent_fb": db.query(Message).filter(Message.message_type == "facebook_comment").count(),
            "properties": db.query(Property).filter(Property.status == "active").count(),
            "campaigns": db.query(Campaign).count(),
            "notifs": db.query(Notification).filter(Notification.read == False).count(),
        }
    finally:
        db.close()


def get_leads_df():
    db = get_db()
    try:
        leads = db.query(Lead).order_by(Lead.created_at.desc()).all()
        if not leads:
            return pd.DataFrame()
        data = []
        for lead in leads:
            msgs = db.query(Message).filter(Message.lead_id == lead.id).count()
            data.append({
                "ID": lead.id,
                "Ce caută": (lead.what_they_want or "")[:55] + "...",
                "Locație": lead.location or "N/A",
                "Telefon": lead.phone or "—",
                "Score": lead.score or 0,
                "Status": lead.status or "new",
                "Sursă": lead.source or "N/A",
                "Mesaje": msgs,
                "Data": lead.created_at.strftime("%d/%m %H:%M") if lead.created_at else "N/A"
            })
        return pd.DataFrame(data)
    finally:
        db.close()


# ── SIDEBAR ───────────────────────────────────────────
stats = get_stats()

st.sidebar.markdown("""
<div style='padding:4px 0 12px;border-bottom:1px solid rgba(255,255,255,0.08);margin-bottom:8px'>
  <div style='display:flex;align-items:center;gap:10px'>
    <div style='width:34px;height:34px;background:#4f8ef7;border-radius:9px;display:flex;align-items:center;justify-content:center;font-size:18px'>🤖</div>
    <div>
      <div style='font-size:14px;font-weight:600;color:#fff'>AI Marketing</div>
      <div style='font-size:10px;color:rgba(255,255,255,0.3)'>Agent Dashboard</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

st.sidebar.caption("📱 WhatsApp: trimitere manuală (link wa.me)")

if stats["notifs"] > 0:
    st.sidebar.warning(f"🔔 {stats['notifs']} notificări noi")
if stats["pending"] > 0:
    st.sidebar.warning(f"⏳ {stats['pending']} de aprobat")

st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigare",
    ["📊 Dashboard", "⏳ Aprobare Mesaje", "👥 Leads",
     "🏠 Portofoliu", "📋 Istoric Campanii", "🚀 Campanie Nouă",
     "🔔 Notificări", "⚙️ Setări"]
)

st.sidebar.markdown("---")

col_t1, col_t2 = st.sidebar.columns(2)
with col_t1:
    if st.button("🌙 Dark", use_container_width=True):
        st.session_state.theme = "dark"
        st.rerun()
with col_t2:
    if st.button("☀️ Light", use_container_width=True):
        st.session_state.theme = "light"
        st.rerun()

st.sidebar.markdown("""
<div style='text-align:center;padding:12px 0 0;font-size:10px;color:rgba(255,255,255,0.2)'>
  Powered by AI Marketing
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════
# DASHBOARD
# ══════════════════════════════════════════════════════
if page == "📊 Dashboard":
    st.markdown("## 📊 Dashboard")
    st.caption(f"Bună ziua! {datetime.now().strftime('%A, %d %B %Y')}")
    st.markdown("---")

    if stats["pending"] > 0:
        st.warning(f"⏳ **{stats['pending']} mesaje** așteaptă aprobarea ta → mergi la **Aprobare Mesaje**")
    if stats["hot_leads"] > 0:
        st.error(f"🔥 **{stats['hot_leads']} HOT leads** necesită contact IMEDIAT!")

    st.markdown("#### Leads")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🎯 Total leads", stats["total_leads"])
    c2.metric("🔥 HOT", stats["hot_leads"], delta="Contactează acum" if stats["hot_leads"] > 0 else None)
    c3.metric("🟡 WARM", stats["warm_leads"])
    c4.metric("📞 Contactați", stats["contacted"])

    st.markdown("#### Mesaje")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📝 Total", stats["total_messages"])
    c2.metric("⏳ Pending", stats["pending"], delta="⚠️ Acțiune necesară" if stats["pending"] > 0 else None)
    c3.metric("📱 WA trimise", stats["sent_wa"])
    c4.metric("💬 FB postate", stats["sent_fb"])

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Distribuție leads")
        df = get_leads_df()
        if not df.empty:
            sc = df["Status"].value_counts()
            fig = px.pie(
                values=sc.values, names=sc.index,
                color_discrete_map={"hot":"#e74c3c","warm":"#f39c12","new":"#4f8ef7","contacted":"#2ecc71","cold":"#9898b8"},
                hole=0.4
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                legend=dict(font=dict(color="#9898b8")),
                margin=dict(t=20,b=20,l=0,r=0),
                height=260
            )
            fig.update_traces(textfont_color="#fff")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Lansează o campanie pentru a vedea date.")

    with col2:
        st.markdown("#### Scoruri leads")
        if not df.empty:
            fig2 = px.histogram(
                df, x="Score", nbins=10,
                color_discrete_sequence=["#4f8ef7"]
            )
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(color="#9898b8", title="Score"),
                yaxis=dict(color="#9898b8", title="Număr leads"),
                margin=dict(t=20,b=20,l=0,r=0),
                height=260
            )
            st.plotly_chart(fig2, use_container_width=True)

    st.markdown("#### Activitate recentă")
    if not df.empty:
        st.dataframe(df.head(8), use_container_width=True, hide_index=True)
    else:
        st.info("Nu există activitate recentă.")


# ══════════════════════════════════════════════════════
# APROBARE MESAJE
# ══════════════════════════════════════════════════════
elif page == "⏳ Aprobare Mesaje":
    st.markdown("## ⏳ Aprobare Mesaje")
    st.caption("Verifică și aprobă mesajele înainte de trimitere")
    st.markdown("---")

    db = get_db()
    pending_all = db.query(Message).filter(
        Message.message_type == "pending_approval"
    ).order_by(Message.sent_at.desc()).all()

    wa_list, fb_list = [], []
    for msg in pending_all:
        lead = db.query(Lead).filter(Lead.id == msg.lead_id).first()
        if lead and lead.phone:
            wa_list.append((msg, lead))
        else:
            fb_list.append((msg, lead))

    sent_list = db.query(Message).filter(
        Message.message_type.in_(["whatsapp", "facebook_comment"])
    ).order_by(Message.sent_at.desc()).limit(30).all()

    db.close()

    tab1, tab2, tab3 = st.tabs([
        f"📱 WhatsApp ({len(wa_list)})",
        f"💬 Facebook ({len(fb_list)})",
        f"✅ Trimise ({len(sent_list)})"
    ])

    # ── TAB WHATSAPP ──
    with tab1:
        if not wa_list:
            st.success("✅ Niciun mesaj WhatsApp în așteptare.")
            st.info("Leads cu număr de telefon vor apărea aici după o campanie.")
        else:
            st.warning(f"📱 **{len(wa_list)} mesaje WhatsApp** gata de trimis")
            st.info("Trimiterea e manuală: butonul «Deschide WhatsApp» pornește conversația cu mesajul precompletat. După ce trimiți, apasă «Am trimis».")

            if st.button("🗑️ Șterge toate WA", use_container_width=True):
                db2 = get_db()
                for msg, _ in wa_list:
                    m = db2.query(Message).filter(Message.id == msg.id).first()
                    if m: db2.delete(m)
                db2.commit(); db2.close()
                st.rerun()

            st.markdown("---")

            for msg, lead in wa_list:
                score = lead.score if lead else 0
                icon = "🔥" if score >= 70 else "🟡"

                with st.expander(f"{icon} Lead #{lead.id if lead else '?'} · 📞 {lead.phone} · Score {score}"):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.caption("Ce caută:")
                        st.info((lead.what_they_want or "")[:300])
                        st.caption("Mesaj WhatsApp — editabil:")
                        edited = st.text_area("", value=msg.message_text, height=130, key=f"wa_{msg.id}")
                    with col2:
                        st.markdown(f"""
**Date lead**
- 🆔 ID: {lead.id}
- 📞 {lead.phone}
- 📍 {lead.location or 'N/A'}
- ⭐ Score: {score}
- 🏷️ {lead.status}
""")
                        from components.whatsapp_sender import build_wa_link
                        st.link_button("📱 Deschide WhatsApp", build_wa_link(lead.phone, edited), use_container_width=True)

                        if st.button("✅ Am trimis", key=f"swa_{msg.id}", type="primary", use_container_width=True):
                            db3 = get_db()
                            m = db3.query(Message).filter(Message.id == msg.id).first()
                            l = db3.query(Lead).filter(Lead.id == lead.id).first()
                            if m: m.message_type = "whatsapp"; m.message_text = edited; m.delivered = True
                            if l: l.status = "contacted"
                            db3.commit(); db3.close()
                            st.success(f"✅ Marcat ca trimis la {lead.phone}!")
                            st.rerun()

                        if st.button("🗑️ Șterge", key=f"dwa_{msg.id}", use_container_width=True):
                            db4 = get_db()
                            m = db4.query(Message).filter(Message.id == msg.id).first()
                            if m: db4.delete(m); db4.commit()
                            db4.close(); st.rerun()

    # ── TAB FACEBOOK ──
    with tab2:
        if not fb_list:
            st.success("✅ Niciun comentariu Facebook în așteptare.")
            st.info("Leads fără telefon vor apărea aici.")
        else:
            st.info(f"💬 **{len(fb_list)} comentarii Facebook** gata de postat")

            with st.expander("ℹ️ Cum funcționează"):
                st.markdown("""
1. **Copiezi** comentariul generat de AI
2. **Mergi** pe postarea lor de Facebook
3. **Postezi** comentariul
4. **Ei răspund** cu numărul de telefon
5. **Tu îi contactezi** pe WhatsApp
""")

            ca, cb = st.columns(2)
            with ca:
                export_txt = ""
                for i, (msg, lead) in enumerate(fb_list):
                    export_txt += f"\n--- Lead {i+1} (ID:{lead.id if lead else '?'}) ---\n"
                    export_txt += f"Caută: {(lead.what_they_want or '')[:100]}\n"
                    export_txt += f"Comentariu: {msg.message_text}\n"
                st.download_button("📥 Exportă toate (.txt)", data=export_txt,
                    file_name=f"comentarii_fb_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
                    mime="text/plain", use_container_width=True)
            with cb:
                if st.button("🗑️ Șterge toate FB", use_container_width=True):
                    db2 = get_db()
                    for msg, _ in fb_list:
                        m = db2.query(Message).filter(Message.id == msg.id).first()
                        if m: db2.delete(m)
                    db2.commit(); db2.close(); st.rerun()

            st.markdown("---")

            for msg, lead in fb_list:
                score = lead.score if lead else 0
                icon = "🔥" if score >= 70 else "🟡"

                with st.expander(f"{icon} Lead #{lead.id if lead else '?'} · Fără telefon · Score {score}"):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.caption("Ce caută (postarea lor):")
                        st.info((lead.what_they_want or "")[:300])
                        st.caption("Comentariu Facebook — editabil:")
                        edited_fb = st.text_area("", value=msg.message_text, height=130, key=f"fb_{msg.id}")
                    with col2:
                        st.markdown(f"""
**Date lead**
- 🆔 ID: {lead.id if lead else '?'}
- 📍 {lead.location if lead else 'N/A'}
- ⭐ Score: {score}
- 🏷️ {lead.status if lead else 'N/A'}
""")
                        if st.button("📋 Copiază", key=f"cfb_{msg.id}", use_container_width=True):
                            st.code(edited_fb)

                        if st.button("✅ Am postat", key=f"pfb_{msg.id}", type="primary", use_container_width=True):
                            db3 = get_db()
                            m = db3.query(Message).filter(Message.id == msg.id).first()
                            l = db3.query(Lead).filter(Lead.id == lead.id).first() if lead else None
                            if m: m.message_type = "facebook_comment"; m.message_text = edited_fb; m.delivered = True
                            if l: l.status = "contacted"
                            db3.commit(); db3.close()
                            st.success("✅ Marcat ca postat!")
                            st.rerun()

                        if st.button("🗑️ Șterge", key=f"dfb_{msg.id}", use_container_width=True):
                            db4 = get_db()
                            m = db4.query(Message).filter(Message.id == msg.id).first()
                            if m: db4.delete(m); db4.commit()
                            db4.close(); st.rerun()

    # ── TAB TRIMISE ──
    with tab3:
        if not sent_list:
            st.info("Nu există mesaje trimise încă.")
        else:
            wa_sent = [m for m in sent_list if m.message_type == "whatsapp"]
            fb_sent = [m for m in sent_list if m.message_type == "facebook_comment"]
            c1, c2, c3 = st.columns(3)
            c1.metric("📱 WhatsApp", len(wa_sent))
            c2.metric("💬 Facebook", len(fb_sent))
            c3.metric("📊 Total", len(sent_list))
            st.markdown("---")

            for msg in sent_list:
                db2 = get_db()
                lead = db2.query(Lead).filter(Lead.id == msg.lead_id).first()
                db2.close()
                t_icon = "📱" if msg.message_type == "whatsapp" else "💬"
                t_label = "WhatsApp" if msg.message_type == "whatsapp" else "Facebook"
                c1, c2, c3 = st.columns([2, 2, 1])
                with c1:
                    st.markdown(f"{t_icon} **{t_label}** · Lead #{msg.lead_id}")
                    st.caption((msg.message_text or "")[:80] + "...")
                with c2:
                    st.caption(f"📞 {lead.phone if lead and lead.phone else '—'}")
                    st.caption(f"📍 {lead.location if lead else '—'}")
                with c3:
                    st.caption(msg.sent_at.strftime("%d/%m %H:%M") if msg.sent_at else "—")
                    st.caption(f"⭐ {lead.score if lead else '—'}")
                st.markdown("---")


# ══════════════════════════════════════════════════════
# LEADS
# ══════════════════════════════════════════════════════
elif page == "👥 Leads":
    st.markdown("## 👥 Leads")
    st.markdown("---")

    df = get_leads_df()
    if df.empty:
        st.info("Nu există leads. Lansează o campanie!")
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            sf = st.selectbox("Status", ["Toate", "hot", "warm", "new", "contacted", "cold"])
        with c2:
            src = st.selectbox("Sursă", ["Toate", "manual", "csv_import", "meta_ads", "crm_import"])
        with c3:
            sc_min = st.slider("Score minim", 0, 100, 0)

        fdf = df.copy()
        if sf != "Toate": fdf = fdf[fdf["Status"] == sf]
        if src != "Toate": fdf = fdf[fdf["Sursă"] == src]
        fdf = fdf[fdf["Score"] >= sc_min]

        st.caption(f"{len(fdf)} leads găsiți")
        st.dataframe(fdf, use_container_width=True, hide_index=True)

        csv = fdf.to_csv(index=False).encode("utf-8")
        st.download_button("📥 Export CSV", data=csv,
            file_name=f"leads_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv")


# ══════════════════════════════════════════════════════
# PORTOFOLIU
# ══════════════════════════════════════════════════════
elif page == "🏠 Portofoliu":
    st.markdown("## 🏠 Portofoliu proprietăți")
    st.markdown("---")

    db = get_db()
    client = db.query(Client).first()
    db.close()

    if not client:
        st.error("Nu există clienți în sistem!")
        st.stop()

    from components.property_manager import get_active_properties, get_property_as_config

    props = get_active_properties(client.id)

    ca, cb = st.columns([4, 1])
    with ca:
        st.caption(f"{len(props)} proprietăți active")
    with cb:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    if props:
        cols = st.columns(3)
        for i, prop in enumerate(props):
            with cols[i % 3]:
                progress = min(100, int((prop["interested_leads"] / max(prop["leads_found"], 1)) * 100))
                status_color = "🟢" if prop["status"] == "active" else "🟡"

                st.markdown(f"""
<div style='background:var(--bg2,#16162a);border:1px solid rgba(255,255,255,0.07);border-radius:14px;padding:18px;margin-bottom:16px'>
  <div style='font-size:24px;margin-bottom:10px'>🏠</div>
  <div style='font-size:14px;font-weight:600;color:#f0f0f8;margin-bottom:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>{escape((prop['title'] or '')[:35])}</div>
  <div style='font-size:11px;color:#9898b8;margin-bottom:12px'>📍 {escape(prop['location'] or '')} · {status_color} {escape(prop['status'] or '')}</div>
  <div style='font-size:20px;font-weight:700;color:#f0f0f8;margin-bottom:12px'>{prop['price']:,} €</div>
  <div style='display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px'>
    <div style='background:rgba(255,255,255,0.04);border-radius:8px;padding:8px;text-align:center'>
      <div style='font-size:18px;font-weight:700;color:#4f8ef7'>{prop['leads_found']}</div>
      <div style='font-size:10px;color:#9898b8'>Leads</div>
    </div>
    <div style='background:rgba(255,255,255,0.04);border-radius:8px;padding:8px;text-align:center'>
      <div style='font-size:18px;font-weight:700;color:#2ecc71'>{prop['interested_leads']}</div>
      <div style='font-size:10px;color:#9898b8'>Interesați</div>
    </div>
  </div>
  <div style='height:4px;background:rgba(255,255,255,0.07);border-radius:2px;margin-bottom:4px'>
    <div style='height:100%;width:{progress}%;background:#4f8ef7;border-radius:2px'></div>
  </div>
  <div style='font-size:10px;color:#9898b8;margin-bottom:12px'>{progress}% conversie</div>
</div>
""", unsafe_allow_html=True)

                if st.button("🚀 Lansează campanie", key=f"run_{prop['id']}", type="primary", use_container_width=True):
                    from agents.orchestrator import MarketingOrchestrator
                    with st.spinner("Rulează..."):
                        cfg = {"location": "timisoara",
                               "property_data": get_property_as_config(prop["id"], client.id)}
                        o = MarketingOrchestrator(client_id=client.id, business_type="real_estate", campaign_config=cfg)
                        results = o.run(max_leads=5)
                        if results.get("error"):
                            st.warning(f"⚠️ {results['error']} — adaugă leads din surse valide (manual/CSV/ads).")
                        else:
                            st.success(f"✅ {results['sent']} mesaje pregătite!")
                        st.rerun()

                if st.button("✅ Vândut", key=f"sold_{prop['id']}", use_container_width=True):
                    from components.property_manager import mark_property_sold
                    mark_property_sold(prop["id"])
                    st.success("✅ Marcat ca vândut!")
                    st.rerun()

    st.markdown("---")
    st.markdown("### ➕ Adaugă proprietate nouă")

    with st.form("add_prop"):
        c1, c2 = st.columns(2)
        with c1:
            title = st.text_input("Titlu *", placeholder="Ap. 3 camere zona Lipovei")
            ptype = st.selectbox("Tip", ["apartament", "casa", "garsoniera", "teren", "vila"])
            rooms = st.number_input("Camere", 0, 10, 3)
            sqm = st.number_input("Suprafață (mp)", 0, 1000, 78)
        with c2:
            price = st.number_input("Preț (EUR)", 0, 5000000, 145000)
            loc = st.text_input("Locație", "Timișoara")
            desc = st.text_area("Descriere", "Apartament renovat complet, etaj 3")

        if st.form_submit_button("➕ Adaugă în portofoliu", type="primary", use_container_width=True):
            if title:
                from components.property_manager import add_property_manual
                p = add_property_manual(client_id=client.id, title=title, property_type=ptype,
                    rooms=rooms, sqm=sqm, price=price, location=loc, description=desc)
                if p:
                    st.success(f"✅ Proprietate adăugată! ID: {p.id}")
                    st.rerun()
            else:
                st.warning("⚠️ Completează titlul!")


# ══════════════════════════════════════════════════════
# ISTORIC CAMPANII
# ══════════════════════════════════════════════════════
elif page == "📋 Istoric Campanii":
    st.markdown("## 📋 Istoric campanii")
    st.markdown("---")

    db = get_db()
    campaigns = db.query(Campaign).order_by(Campaign.started_at.desc()).all()

    if not campaigns:
        st.info("Nu există campanii rulate încă.")
        st.markdown("Lansează prima campanie din **Portofoliu** sau **Campanie Nouă**.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📊 Total campanii", len(campaigns))
        c2.metric("✅ Finalizate", len([c for c in campaigns if c.status == "completed"]))
        c3.metric("🔄 Active", len([c for c in campaigns if c.status == "running"]))
        total_leads_all = sum(c.leads_found or 0 for c in campaigns)
        c4.metric("🎯 Total leads găsiți", total_leads_all)

        st.markdown("---")

        for camp in campaigns:
            prop = db.query(Property).filter(Property.id == camp.property_id).first()
            prop_name = prop.title[:40] if prop else "Proprietate ștearsă"

            status_icon = "✅" if camp.status == "completed" else "🔄" if camp.status == "running" else "⏸️"
            date_str = camp.started_at.strftime("%d/%m/%Y %H:%M") if camp.started_at else "N/A"

            with st.expander(f"{status_icon} {prop_name} · {date_str}"):
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Leads găsiți", camp.leads_found or 0)
                c2.metric("Mesaje trimise", camp.messages_sent or 0)
                c3.metric("WA trimise", camp.whatsapp_sent or 0)
                c4.metric("Interesați", camp.interested_leads or 0)

                st.caption(f"Status: {camp.status} · Tip: {camp.campaign_type or 'sale'} · Start: {date_str}")

    db.close()


# ══════════════════════════════════════════════════════
# CAMPANIE NOUĂ
# ══════════════════════════════════════════════════════
elif page == "🚀 Campanie Nouă":
    st.markdown("## 🚀 Campanie nouă")
    st.info("⚠️ Mesajele NU se trimit automat. Vor apărea în **Aprobare Mesaje** pentru verificare.")
    st.markdown("---")

    btype = st.selectbox("Tip business", ["real_estate", "salon", "ecommerce"],
        format_func=lambda x: {"real_estate":"🏠 Imobiliare","salon":"💅 Salon","ecommerce":"🛒 E-commerce"}[x])

    if btype == "real_estate":
        c1, c2 = st.columns(2)
        with c1:
            ptype = st.text_input("Tip proprietate", "Apartament")
            rooms = st.text_input("Camere", "3")
            sqm = st.text_input("Suprafață mp", "78")
        with c2:
            price = st.text_input("Preț EUR", "145000")
            ploc = st.text_input("Locație", "Timișoara, zona centrală")
            pdesc = st.text_area("Descriere", "Apartament renovat complet, etaj 3")
        cfg = {"location":"timisoara","use_facebook":False,"property_data":{
            "property_type":ptype,"property_rooms":rooms,"property_sqm":sqm,
            "property_price":price,"property_location":ploc,"property_description":pdesc}}

    elif btype == "salon":
        c1, c2 = st.columns(2)
        with c1:
            svcs = st.text_area("Servicii", "Manichiură, Pedichiură, Epilare")
            sprice = st.text_area("Prețuri", "Manichiură 80 lei")
        with c2:
            sloc = st.text_input("Locație", "Timișoara")
            soffer = st.text_input("Ofertă", "20% reducere prima vizită")
        cfg = {"location":"timisoara","use_facebook":False,"property_data":{
            "salon_services":svcs,"salon_prices":sprice,"salon_location":sloc,"salon_offer":soffer}}

    else:
        c1, c2 = st.columns(2)
        with c1:
            pname = st.text_input("Produs", "Produs")
            pprice = st.text_input("Preț lei", "299")
        with c2:
            pbenef = st.text_area("Beneficii", "Calitate premium")
            poffer = st.text_input("Ofertă", "10% reducere azi")
        cfg = {"location":"timisoara","use_facebook":False,"property_data":{
            "product_name":pname,"product_price":pprice,"product_benefits":pbenef,"special_offer":poffer}}

    max_leads = st.slider("Număr maxim leads procesate", 3, 20, 5)
    st.markdown("---")

    if st.button("🚀 Lansează campania", type="primary", use_container_width=True):
        with st.spinner(f"Rulează campania pentru {max_leads} leads..."):
            try:
                from agents.orchestrator import MarketingOrchestrator
                db = get_db()
                client = db.query(Client).first()
                db.close()

                if client:
                    o = MarketingOrchestrator(client_id=client.id, business_type=btype, campaign_config=cfg)
                    results = o.run(max_leads=max_leads)

                    if results.get("error"):
                        st.warning(f"⚠️ {results['error']} — adaugă leads din surse valide (manual/CSV/ads).")
                    else:
                        st.success("✅ Campanie finalizată!")
                        c1, c2, c3 = st.columns(3)
                        c1.metric("Mesaje pregătite", results.get("sent", 0))
                        c2.metric("🔥 HOT", len(results.get("hot_leads", [])))
                        c3.metric("🟡 WARM", len(results.get("warm_leads", [])))
                        st.info("⏳ Mergi la **Aprobare Mesaje** pentru a trimite!")
            except Exception as e:
                st.error(f"❌ Eroare: {e}")


# ══════════════════════════════════════════════════════
# NOTIFICĂRI
# ══════════════════════════════════════════════════════
elif page == "🔔 Notificări":
    st.markdown("## 🔔 Notificări")
    st.markdown("---")

    db = get_db()
    client = db.query(Client).first()

    if client:
        notifs = db.query(Notification).filter(
            Notification.client_id == client.id
        ).order_by(Notification.created_at.desc()).limit(50).all()

        unread = [n for n in notifs if not n.read]
        if unread:
            st.warning(f"🔔 **{len(unread)} notificări noi**")

        c1, c2 = st.columns(2)
        with c1:
            if st.button("✅ Marchează toate citite", use_container_width=True):
                for n in unread: n.read = True
                db.commit(); st.rerun()
        with c2:
            if st.button("🗑️ Șterge toate", use_container_width=True):
                db.query(Notification).filter(Notification.client_id == client.id).delete()
                db.commit(); st.rerun()

        st.markdown("---")

        if not notifs:
            st.info("Nu există notificări.")
        for notif in notifs:
            icon = "🔥" if notif.type == "hot_lead" else "✅" if notif.type == "campaign_complete" else "🔔"
            badge = "🆕 " if not notif.read else ""
            with st.expander(f"{badge}{icon} {notif.title}"):
                st.write(notif.message)
                st.caption(f"📅 {notif.created_at.strftime('%d/%m/%Y %H:%M') if notif.created_at else 'N/A'}")
                if not notif.read:
                    notif.read = True
                    db.commit()

    db.close()


# ══════════════════════════════════════════════════════
# SETĂRI
# ══════════════════════════════════════════════════════
elif page == "⚙️ Setări":
    st.markdown("## ⚙️ Setări")
    st.markdown("---")

    st.markdown("### 🔌 Status servicii")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.info("📱 WhatsApp: trimitere manuală (wa.me)")
    with c2:
        try:
            import anthropic, os
            anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
            st.success("✅ Claude AI online")
        except: st.error("❌ Claude AI offline")
    with c3:
        try:
            get_db().close(); st.success("✅ Database online")
        except: st.error("❌ Database offline")

    st.markdown("---")
    st.markdown("### 👔 Clienți activi")

    db = get_db()
    clients = db.query(Client).all()
    db.close()

    if clients:
        for c in clients:
            with st.expander(f"👔 {c.name} · {c.business_type}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**ID:** {c.id}")
                    st.write(f"**Tip:** {c.business_type}")
                with col2:
                    st.write(f"**WhatsApp:** {c.whatsapp_number or '—'}")
                    st.write(f"**Abonament:** {c.subscription_price} lei/lună")
    else:
        st.info("Nu există clienți.")

    st.markdown("---")
    st.markdown("### ➕ Adaugă client nou")

    with st.form("add_client"):
        c1, c2 = st.columns(2)
        with c1:
            cname = st.text_input("Nume agenție/business")
            ctype = st.selectbox("Tip", ["real_estate", "salon", "ecommerce"])
        with c2:
            cphone = st.text_input("Număr WhatsApp")
            cprice = st.number_input("Abonament (lei/lună)", 500, 10000, 4000)

        if st.form_submit_button("➕ Adaugă client", use_container_width=True):
            if cname:
                db = get_db()
                db.add(Client(name=cname, business_type=ctype, whatsapp_number=cphone, subscription_price=cprice))
                db.commit(); db.close()
                st.success(f"✅ Client '{cname}' adăugat!")
                st.rerun()

    st.markdown("---")
    st.markdown("### 🗄️ Statistici database")
    db = get_db()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Leads", db.query(Lead).count())
    c2.metric("Mesaje", db.query(Message).count())
    c3.metric("Proprietăți", db.query(Property).count())
    c4.metric("Campanii", db.query(Campaign).count())
    db.close()