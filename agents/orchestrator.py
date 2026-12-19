import time
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()

from database.connection import SessionLocal
from database.models import Client, Lead, Message, Response
from components.lead_sources import VALID_CONTACT_SOURCES, is_contactable_source
from components.whatsapp_sender import build_wa_link
from components.message_generator import (
    generate_message,
    score_lead,
    analyze_response,
    generate_followup
)


def get_db():
    db = SessionLocal()
    try:
        return db
    except Exception as e:
        print(f"[DB] Eroare: {e}")
        return None


def save_message(db, lead_id: int, message_text: str, attempt: int = 1) -> Message:
    try:
        message = Message(
            lead_id=lead_id,
            message_text=message_text,
            message_type="pending_approval",
            attempt_number=attempt
        )
        db.add(message)
        db.commit()
        db.refresh(message)
        return message
    except Exception as e:
        print(f"[DB] Eroare salvare mesaj: {e}")
        db.rollback()
        return None


def update_lead_status(db, lead_id: int, status: str):
    try:
        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        if lead:
            lead.status = status
            db.commit()
    except Exception as e:
        print(f"[DB] Eroare update status: {e}")
        db.rollback()


class MarketingOrchestrator:
    """
    Orchestratorul principal — califică lead-uri și pregătește mesaje.

    Lead-urile NU mai sunt căutate prin scraping. Intră în sistem doar prin
    surse cu temei legal (formular ads, adăugare manuală, import CSV/CRM al
    agenției) și doar acelea sunt procesate — vezi components/lead_sources.py.

    Agentul NU trimite mesaje automat. Toate mesajele sunt salvate în DB cu
    status "pending_approval"; agentul le aprobă din Dashboard și le trimite
    el însuși printr-un link wa.me cu mesajul precompletat.
    """

    def __init__(self, client_id: int, business_type: str, campaign_config: dict):
        self.client_id = client_id
        self.business_type = business_type
        self.campaign_config = campaign_config
        self.db = get_db()
        self.location = campaign_config.get("location", "timisoara")
        print(f"[ORCHESTRATOR] Inițializat pentru client {client_id}")
        print(f"[ORCHESTRATOR] Tip: {business_type} | Locație: {self.location}")

    def step1_load_leads(self, max_leads: int = 20) -> list:
        """
        STEP 1: Încarcă lead-urile noi din DB, doar din surse valide
        (consimțământ / temei legal confirmat la intrare).
        """
        print("\n[ORCHESTRATOR] === STEP 1: ÎNCĂRCARE LEADS (surse valide) ===")

        rows = self.db.query(Lead).filter(
            Lead.client_id == self.client_id,
            Lead.status == "new",
            Lead.source.in_(list(VALID_CONTACT_SOURCES))
        ).order_by(Lead.created_at.desc()).limit(max_leads).all()

        leads = []
        for row in rows:
            leads.append({
                "db_id": row.id,
                "name": row.name or "",
                "phone": row.phone or "",
                "source": row.source,
                "what_they_want": row.what_they_want or "",
                "budget": str(row.budget or 0),
                "location": row.location or self.location.capitalize(),
                "lead_type": row.lead_type or "buyer",
                "urgency": "normal",
            })

        print(f"[ORCHESTRATOR] Leads de procesat: {len(leads)}")
        if not leads:
            print("[ORCHESTRATOR] Adaugă leads din Dashboard (manual/CSV) sau formular ads.")
        return leads

    def step2_score_leads(self, leads: list) -> list:
        """
        STEP 2: Scorează și filtrează leads.
        """
        print("\n[ORCHESTRATOR] === STEP 2: SCORARE LEADS ===")
        scored_leads = []

        for lead in leads:
            try:
                score_result = score_lead(
                    self.business_type,
                    {
                        "what_they_want": lead.get("what_they_want", ""),
                        "budget": str(lead.get("budget", "0")),
                        "location": lead.get("location", self.location),
                        "urgency": lead.get("urgency", "normal")
                    },
                    self.campaign_config.get("property_data", {})
                )

                lead["score"] = score_result.get("score", 0)
                lead["recommendation"] = score_result.get("recommendation", "skip")
                scored_leads.append(lead)

                print(f"[ORCHESTRATOR] Score {lead['score']}: {lead.get('what_they_want', '')[:50]}")
                time.sleep(0.3)

            except Exception as e:
                print(f"[ORCHESTRATOR] Eroare scorare: {e}")
                lead["score"] = 10
                lead["recommendation"] = "contact_later"
                scored_leads.append(lead)

        # Persistă scorul în DB
        for lead in scored_leads:
            if lead.get("db_id"):
                try:
                    row = self.db.query(Lead).filter(Lead.id == lead["db_id"]).first()
                    if row:
                        row.score = lead["score"]
                        self.db.commit()
                except Exception as e:
                    print(f"[ORCHESTRATOR] Eroare persistare scor: {e}")
                    self.db.rollback()

        # Sortează după scor
        scored_leads.sort(key=lambda x: x.get("score", 0), reverse=True)

        # Prag flexibil
        good_leads = [l for l in scored_leads if l.get("score", 0) > 5]

        # Dacă nu sunt suficienți, ia top 5
        if len(good_leads) == 0 and scored_leads:
            print("[ORCHESTRATOR] ⚠️ Scoruri mici - luăm top 5 leads")
            good_leads = scored_leads[:5]

        # Limitează la maximum 20 leads per campanie
        if len(good_leads) > 20:
            print(f"[ORCHESTRATOR] Limitez la top 20 leads (din {len(good_leads)})")
            good_leads = good_leads[:20]

        print(f"[ORCHESTRATOR] Leads calificați: {len(good_leads)}")
        return good_leads

    def step3_generate_messages(self, leads: list) -> list:
        """
        STEP 3: Generează mesaje personalizate cu Claude.
        """
        print("\n[ORCHESTRATOR] === STEP 3: GENERARE MESAJE ===")
        leads_with_messages = []

        for lead in leads:
            try:
                message = generate_message(
                    self.business_type,
                    {
                        "what_they_want": lead.get("what_they_want", ""),
                        "budget": str(lead.get("budget", "0")),
                        "location": lead.get("location", self.location)
                    },
                    self.campaign_config.get("property_data", {})
                )

                lead["generated_message"] = message
                leads_with_messages.append(lead)
                print(f"[ORCHESTRATOR] ✅ Mesaj generat: {lead.get('what_they_want', '')[:50]}")
                time.sleep(0.3)

            except Exception as e:
                print(f"[ORCHESTRATOR] Eroare generare mesaj: {e}")

        return leads_with_messages

    def step4_prepare_messages(self, leads: list) -> dict:
        """
        STEP 4: Pregătește mesajele pentru aprobare manuală.

        NU TRIMITE AUTOMAT!
        Salvează mesajele în DB cu status "pending_approval".
        Agentul aprobă din Dashboard și trimite manual prin link wa.me.
        """
        print("\n[ORCHESTRATOR] === STEP 4: PREGĂTIRE MESAJE (APROBARE MANUALĂ) ===")
        print("[ORCHESTRATOR] ⚠️ Mesajele NU se trimit automat!")
        print("[ORCHESTRATOR] ✋ Aprobă din Dashboard; trimiterea se face manual prin wa.me")

        results = {
            "sent": 0,
            "skipped": 0,
            "errors": 0,
            "hot_leads": [],
            "warm_leads": [],
            "messages_log": [],
            "pending_approval": []
        }

        for lead in leads:
            try:
                phone = lead.get("phone", "")
                message = lead.get("generated_message", "")
                score = lead.get("score", 0)

                if not message:
                    results["skipped"] += 1
                    continue

                # Salvează mesajul în DB cu status pending
                if lead.get("db_id"):
                    save_message(self.db, lead["db_id"], message)

                lead_info = {
                    "what_they_want": lead.get("what_they_want", ""),
                    "score": score,
                    "phone": phone,
                    "message": message,
                    "whatsapp_sent": False,
                    "status": "pending_approval"
                }

                # Clasifică lead
                if score >= 70:
                    results["hot_leads"].append(lead_info)
                    if lead.get("db_id"):
                        update_lead_status(self.db, lead["db_id"], "hot")
                else:
                    results["warm_leads"].append(lead_info)
                    if lead.get("db_id"):
                        update_lead_status(self.db, lead["db_id"], "warm")

                # Adaugă la lista de aprobare
                results["pending_approval"].append({
                    "lead_id": lead.get("db_id"),
                    "phone": phone or "N/A",
                    "score": score,
                    "message_preview": message[:100] + "...",
                    "has_phone": bool(phone)
                })

                results["messages_log"].append({
                    "phone": phone or "N/A",
                    "score": score,
                    "whatsapp_sent": False,
                    "message_preview": message[:100] + "..."
                })

                results["sent"] += 1
                time.sleep(0.1)

            except Exception as e:
                print(f"[ORCHESTRATOR] Eroare: {e}")
                results["errors"] += 1

        with_phone = len([l for l in results["pending_approval"] if l.get("has_phone")])
        without_phone = len([l for l in results["pending_approval"] if not l.get("has_phone")])

        print(f"\n[ORCHESTRATOR] ═══ REZULTATE ═══")
        print(f"[ORCHESTRATOR] ✅ Mesaje pregătite: {results['sent']}")
        print(f"[ORCHESTRATOR] 📱 Cu telefon (link wa.me): {with_phone}")
        print(f"[ORCHESTRATOR] ✉️ Fără telefon (necesită completare): {without_phone}")
        print(f"[ORCHESTRATOR] 🔥 HOT leads: {len(results['hot_leads'])}")
        print(f"[ORCHESTRATOR] 🟡 WARM leads: {len(results['warm_leads'])}")
        print(f"\n[ORCHESTRATOR] ⏳ ACȚIUNE NECESARĂ:")
        print(f"[ORCHESTRATOR] Deschide Dashboard-ul pentru a APROBA și trimite manual!")

        return results

    def get_wa_link(self, lead_id: int) -> dict:
        """
        Returnează link-ul wa.me cu mesajul aprobat, pentru trimitere manuală.
        Verifică sursa lead-ului — nu generează link pentru surse nevalide.
        """
        db = get_db()
        try:
            lead = db.query(Lead).filter(Lead.id == lead_id).first()
            if not lead:
                return {"success": False, "error": f"Lead {lead_id} nu există"}

            if not lead.phone:
                return {"success": False, "error": "Lead fără telefon"}

            if not is_contactable_source(lead.source):
                return {
                    "success": False,
                    "error": f"Sursă nevalidă pentru contactare: {lead.source}"
                }

            message = db.query(Message).filter(
                Message.lead_id == lead_id
            ).order_by(Message.sent_at.desc()).first()

            if not message:
                return {"success": False, "error": "Nu există mesaj pentru acest lead"}

            return {
                "success": True,
                "lead_id": lead_id,
                "message_id": message.id,
                "phone": lead.phone,
                "wa_link": build_wa_link(lead.phone, message.message_text)
            }
        finally:
            db.close()

    def mark_message_sent(self, message_id: int) -> bool:
        """
        Marchează mesajul ca trimis DUPĂ ce agentul confirmă că l-a trimis
        manual din WhatsApp-ul lui.
        """
        db = get_db()
        try:
            message = db.query(Message).filter(Message.id == message_id).first()
            if not message:
                return False

            message.message_type = "whatsapp"
            message.delivered = True
            lead = db.query(Lead).filter(Lead.id == message.lead_id).first()
            if lead:
                lead.status = "contacted"
            db.commit()
            return True
        except Exception as e:
            print(f"[ORCHESTRATOR] Eroare marcare trimis: {e}")
            db.rollback()
            return False
        finally:
            db.close()

    def generate_report(self, results: dict) -> str:
        """
        Generează raport final al campaniei.
        """
        location_display = self.location.capitalize()

        pending = len(results.get("pending_approval", []))
        with_phone = len([l for l in results.get("pending_approval", []) if l.get("has_phone")])
        without_phone = pending - with_phone

        report = f"""
╔══════════════════════════════════════════╗
║         RAPORT CAMPANIE AI AGENT         ║
╠══════════════════════════════════════════╣
║ Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}
║ Client ID: {self.client_id}
║ Tip: {self.business_type}
║ Locație: {location_display}
╠══════════════════════════════════════════╣
║ REZULTATE:
║ ✅ Mesaje pregătite: {results['sent']}
║ 📱 Cu telefon (wa.me): {with_phone}
║ ✉️ Fără telefon: {without_phone}
║ 🔥 HOT leads: {len(results['hot_leads'])}
║ 🟡 WARM leads: {len(results['warm_leads'])}
║ ❌ Erori: {results['errors']}
╠══════════════════════════════════════════╣
║ ⏳ NECESITĂ APROBARE MANUALĂ:
║ Deschide Dashboard pentru link-uri wa.me!
╠══════════════════════════════════════════╣"""

        if results['hot_leads']:
            report += "\n║ 🔥 HOT LEADS:\n"
            for i, lead in enumerate(results['hot_leads'][:5]):
                report += f"║ {i+1}. {lead['what_they_want'][:35]} (Score: {lead['score']})\n"
                if lead.get('phone'):
                    report += f"║    📞 {lead['phone']}\n"
        else:
            report += "\n║ 🟡 TOP WARM LEADS:\n"
            for i, lead in enumerate(results['warm_leads'][:3]):
                report += f"║ {i+1}. {lead['what_they_want'][:40]}\n"
                if lead.get('phone'):
                    report += f"║    📞 {lead['phone']}\n"

        report += "╚══════════════════════════════════════════╝"
        return report

    def run(self, max_leads: int = 20) -> dict:
        """
        Rulează campania completă: calificare + generare mesaje pentru
        lead-urile noi din surse valide. NU trimite mesaje automat!
        """
        print(f"\n[ORCHESTRATOR] ====== START CAMPANIE ======")
        print(f"[ORCHESTRATOR] Timp: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        print(f"[ORCHESTRATOR] Locație: {self.location.capitalize()}")
        print(f"[ORCHESTRATOR] ⚠️ Mod: APROBARE MANUALĂ (fără trimitere automată)")

        empty_results = {
            "sent": 0,
            "hot_leads": [],
            "warm_leads": [],
            "errors": 0,
            "messages_log": [],
            "pending_approval": []
        }

        # Step 1: Încărcare leads din surse valide
        raw_leads = self.step1_load_leads(max_leads=max_leads)
        if not raw_leads:
            print("[ORCHESTRATOR] ❌ Niciun lead nou din surse valide!")
            return {**empty_results, "error": "Niciun lead nou din surse valide"}

        # Step 2: Scorare
        scored_leads = self.step2_score_leads(raw_leads)
        if not scored_leads:
            print("[ORCHESTRATOR] ❌ Nu s-au calificat leads!")
            return {**empty_results, "error": "Nu s-au calificat leads"}

        # Step 3: Generare mesaje
        leads_with_messages = self.step3_generate_messages(scored_leads)

        # Step 4: Pregătire (NU trimitere!)
        results = self.step4_prepare_messages(leads_with_messages)

        # Raport final
        report = self.generate_report(results)
        print(report)

        results["report"] = report
        print(f"\n[ORCHESTRATOR] ====== CAMPANIE FINALIZATĂ ======")
        print(f"[ORCHESTRATOR] ⏳ Aprobă mesajele din Dashboard și trimite-le manual!")

        return results
