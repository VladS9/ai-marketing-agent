import os
import sys
from dotenv import load_dotenv
load_dotenv()

from agents.orchestrator import MarketingOrchestrator
from database.connection import init_db, SessionLocal
from database.models import Client


def setup_database():
    """
    Inițializează database și creează client dacă nu există.
    """
    print("[MAIN] Inițializare database...")
    init_db()

    db = SessionLocal()
    existing = db.query(Client).first()

    if not existing:
        print("[MAIN] Creez client de test...")
        client = Client(
            name="Agenție Imobiliară Timișoara",
            business_type="real_estate",
            whatsapp_number="0721234567",
            subscription_price=4000
        )
        db.add(client)
        db.commit()
        db.refresh(client)
        print(f"[MAIN] ✅ Client creat cu ID: {client.id}")
        client_id = client.id
    else:
        client_id = existing.id
        print(f"[MAIN] ✅ Client existent ID: {client_id} - {existing.name}")

    db.close()
    return client_id


def run_real_estate_campaign(client_id: int, property_data: dict = None):
    """
    Rulează campanie vânzare Timișoara.
    """
    if not property_data:
        property_data = {
            "property_type": "Apartament",
            "property_rooms": "3",
            "property_sqm": "78",
            "property_price": "145000",
            "property_location": "Timișoara, zona centrală",
            "property_description": "Apartament renovat complet, etaj 3, vedere spre parc"
        }

    campaign_config = {
        "location": "timisoara",
        "property_data": property_data
    }

    orchestrator = MarketingOrchestrator(
        client_id=client_id,
        business_type="real_estate",
        campaign_config=campaign_config
    )

    return orchestrator.run()


def run_rental_campaign(client_id: int, rental_data: dict = None):
    """
    Rulează campanie închiriere Timișoara (studenți + chiriași).
    """
    if not rental_data:
        rental_data = {
            "property_type": "Apartament 2 camere",
            "property_rooms": "2",
            "property_sqm": "55",
            "property_price": "400",
            "property_location": "Timișoara, Complexul Studențesc",
            "property_description": "Apartament mobilat și utilat, aproape de UVT și Politehnica, WiFi inclus"
        }

    campaign_config = {
        "location": "timisoara",
        "campaign_type": "rental",
        "property_data": rental_data
    }

    orchestrator = MarketingOrchestrator(
        client_id=client_id,
        business_type="real_estate",
        campaign_config=campaign_config
    )

    return orchestrator.run()


def run_arad_campaign(client_id: int, property_data: dict = None):
    """
    Rulează campanie vânzare Arad.
    """
    if not property_data:
        property_data = {
            "property_type": "Apartament",
            "property_rooms": "2",
            "property_sqm": "65",
            "property_price": "95000",
            "property_location": "Arad, zona centrală",
            "property_description": "Apartament renovat, etaj 2, bloc reabilitat, parcare"
        }

    campaign_config = {
        "location": "arad",
        "property_data": property_data
    }

    orchestrator = MarketingOrchestrator(
        client_id=client_id,
        business_type="real_estate",
        campaign_config=campaign_config
    )

    return orchestrator.run()


def run_portfolio_campaigns(client_id: int, location: str = "timisoara"):
    """
    Rulează campanii pentru TOATE proprietățile din portofoliu.
    """
    from agents.portfolio_agent import PortfolioAgent
    agent = PortfolioAgent(client_id=client_id, location=location)
    return agent.run_all_campaigns()


def run_salon_campaign(client_id: int):
    """
    Rulează campanie salon Timișoara.
    """
    campaign_config = {
        "location": "timisoara",
        "property_data": {
            "salon_services": "Manichiură, Pedichiură, Epilare, Masaj, Coafură",
            "salon_prices": "Manichiură 80 lei, Pedichiură 100 lei, Epilare 50 lei",
            "salon_schedule": "Luni-Vineri 9-20, Sâmbătă 9-18",
            "salon_location": "Timișoara, Calea Torontalului",
            "salon_offer": "20% reducere la prima vizită + programare online"
        }
    }

    orchestrator = MarketingOrchestrator(
        client_id=client_id,
        business_type="salon",
        campaign_config=campaign_config
    )

    return orchestrator.run()


def configure_property():
    """
    Configurează o proprietate nouă interactiv.
    """
    print("\n[MAIN] ═══ Configurare Proprietate Nouă ═══")
    print("(Apasă Enter pentru valoarea default)")

    prop_type = input("Tip proprietate [Apartament]: ").strip() or "Apartament"
    prop_rooms = input("Număr camere [3]: ").strip() or "3"
    prop_sqm = input("Suprafață mp [78]: ").strip() or "78"
    prop_price = input("Preț EUR [145000]: ").strip() or "145000"
    prop_location = input("Locație [Timișoara, zona centrală]: ").strip() or "Timișoara, zona centrală"
    prop_desc = input("Descriere [Apartament renovat, etaj 3]: ").strip() or "Apartament renovat, etaj 3"

    return {
        "property_type": prop_type,
        "property_rooms": prop_rooms,
        "property_sqm": prop_sqm,
        "property_price": prop_price,
        "property_location": prop_location,
        "property_description": prop_desc
    }


def add_property_to_portfolio(client_id: int):
    """
    Adaugă o proprietate nouă în portofoliu.
    """
    from components.property_manager import add_property_manual

    print("\n[MAIN] ═══ Adaugă Proprietate în Portofoliu ═══")

    title = input("Titlu proprietate: ").strip()
    prop_type = input("Tip [apartament/casa/garsoniera]: ").strip() or "apartament"
    rooms = int(input("Camere [3]: ").strip() or "3")
    sqm = int(input("Suprafață mp [78]: ").strip() or "78")
    price = int(input("Preț EUR [145000]: ").strip() or "145000")
    location = input("Locație [Timișoara]: ").strip() or "Timișoara"
    description = input("Descriere: ").strip() or title

    prop = add_property_manual(
        client_id=client_id,
        title=title,
        property_type=prop_type,
        rooms=rooms,
        sqm=sqm,
        price=price,
        location=location,
        description=description
    )

    if prop:
        print(f"✅ Proprietate adăugată cu ID: {prop.id}")
    else:
        print("❌ Eroare la adăugare!")


def show_portfolio(client_id: int):
    """
    Afișează portofoliul de proprietăți.
    """
    from components.property_manager import get_active_properties

    properties = get_active_properties(client_id)

    if not properties:
        print("\n[MAIN] Nu există proprietăți active.")
        print("[MAIN] Adaugă proprietăți cu opțiunea P.")
        return

    print(f"\n[MAIN] ═══ Portofoliu ({len(properties)} proprietăți active) ═══")
    print("=" * 70)

    for prop in properties:
        print(f"\n🏠 ID: {prop['id']} | {prop['title']}")
        print(f"   Tip: {prop['property_type']} | Camere: {prop['rooms']} | {prop['sqm']}mp")
        print(f"   Preț: {prop['price']} EUR | Locație: {prop['location']}")
        print(f"   📊 Leads: {prop['leads_found']} | Mesaje: {prop['messages_sent']} | Interesați: {prop['interested_leads']}")

    print("=" * 70)


def show_leads():
    """
    Afișează ultimele leads din DB.
    """
    from database.models import Lead, Message

    db = SessionLocal()
    leads = db.query(Lead).order_by(Lead.created_at.desc()).limit(20).all()

    if not leads:
        print("[MAIN] Nu există leads în DB.")
        db.close()
        return

    hot = [l for l in leads if l.status == "hot"]
    warm = [l for l in leads if l.status == "warm"]

    print(f"\n[MAIN] ═══ Ultimele {len(leads)} leads ═══")
    print(f"🔥 HOT: {len(hot)} | 🟡 WARM: {len(warm)}")
    print("=" * 60)

    for lead in leads:
        icon = "🔥" if lead.status == "hot" else "🟡" if lead.status == "warm" else "⚪"
        print(f"\n{icon} Lead ID: {lead.id}")
        print(f"   Ce caută: {lead.what_they_want[:70]}")
        print(f"   Telefon: {lead.phone or 'N/A'} | Score: {lead.score} | Status: {lead.status}")

        messages = db.query(Message).filter(Message.lead_id == lead.id).all()
        if messages:
            print(f"   📱 Mesaje: {len(messages)} | Ultimul: {messages[-1].message_text[:60]}...")

    print("=" * 60)
    db.close()


def show_stats():
    """
    Afișează statistici generale.
    """
    from database.models import Lead, Message, Property, Campaign

    db = SessionLocal()

    total_leads = db.query(Lead).count()
    hot_leads = db.query(Lead).filter(Lead.status == "hot").count()
    warm_leads = db.query(Lead).filter(Lead.status == "warm").count()
    total_messages = db.query(Message).count()
    total_properties = db.query(Property).filter(Property.status == "active").count()
    total_campaigns = db.query(Campaign).count()

    db.close()

    print(f"""
╔══════════════════════════════════════════╗
║           STATISTICI AI AGENT            ║
╠══════════════════════════════════════════╣
║ 🏠 Proprietăți active: {str(total_properties).ljust(17)}║
║ 🎯 Total leads:        {str(total_leads).ljust(17)}║
║ 🔥 HOT leads:          {str(hot_leads).ljust(17)}║
║ 🟡 WARM leads:         {str(warm_leads).ljust(17)}║
║ 📱 Mesaje trimise:     {str(total_messages).ljust(17)}║
║ 📊 Campanii rulate:    {str(total_campaigns).ljust(17)}║
║                                          ║
║ 📍 Focus: Timișoara + Arad 🇷🇴           ║
╚══════════════════════════════════════════╝
""")


def show_notifications(client_id: int):
    """
    Afișează notificările necitite.
    """
    from database.models import Notification

    db = SessionLocal()
    notifs = db.query(Notification).filter(
        Notification.client_id == client_id,
        Notification.read == False
    ).order_by(Notification.created_at.desc()).all()

    if not notifs:
        print("\n[MAIN] Nu există notificări noi.")
        db.close()
        return

    print(f"\n[MAIN] ═══ {len(notifs)} Notificări Noi ═══")

    for notif in notifs:
        icon = "🔥" if notif.type == "hot_lead" else "✅" if notif.type == "campaign_complete" else "🔔"
        print(f"\n{icon} {notif.title}")
        print(f"   {notif.message}")
        print(f"   Data: {notif.created_at.strftime('%d/%m/%Y %H:%M') if notif.created_at else 'N/A'}")

        # Marchează ca citit
        notif.read = True

    db.commit()
    db.close()


def show_menu():
    """
    Afișează meniu principal.
    """
    print("""
╔══════════════════════════════════════════╗
║      AI MARKETING AGENT 🤖 v2.0          ║
║      Timișoara + Arad 🇷🇴                ║
╠══════════════════════════════════════════╣
║                                          ║
║  CAMPANII:                               ║
║  1. 🏠 Vânzare - Timișoara               ║
║  2. 🔑 Închiriere - Timișoara            ║
║  3. 🏙️  Vânzare - Arad                   ║
║  4. 💅 Salon - Timișoara                 ║
║  5. ⚙️  Custom (configurezi tu)          ║
║                                          ║
║  PORTOFOLIU:                             ║
║  P. 🏢 Rulează TOATE proprietățile       ║
║  A. ➕ Adaugă proprietate nouă           ║
║  V. 📋 Vezi portofoliu                   ║
║                                          ║
║  INFO:                                   ║
║  6. 📊 Statistici                        ║
║  7. 👥 Vezi Leads                        ║
║  9. 🌐 Dashboard Web                     ║
║  N. 🔔 Notificări                        ║
║  0. 🚪 Ieși                              ║
║                                          ║
╚══════════════════════════════════════════╝
""")


def main():
    """
    Entry point principal.
    """
    print("\n🚀 AI Marketing Agent - Start v2.0")
    print("=" * 50)
    print("📍 Focus: Timișoara + Arad")
    print("🏢 Portofoliu multi-proprietate activ")
    print("📥 Leads doar din surse cu consimțământ (manual/CSV/ads)")
    print("=" * 50)

    client_id = setup_database()

    while True:
        show_menu()

        try:
            choice = input("Alege opțiunea: ").strip().upper()
        except KeyboardInterrupt:
            print("\n\n[MAIN] Oprire agent...")
            sys.exit(0)

        if choice == "1":
            print("\n[MAIN] 🏠 Campanie Vânzare Timișoara...")
            results = run_real_estate_campaign(client_id)
            print(f"\n✅ Finalizat! Mesaje: {results.get('sent', 0)} | HOT: {len(results.get('hot_leads', []))} | WARM: {len(results.get('warm_leads', []))}")

        elif choice == "2":
            print("\n[MAIN] 🔑 Campanie Închiriere Timișoara...")
            results = run_rental_campaign(client_id)
            print(f"\n✅ Finalizat! Mesaje: {results.get('sent', 0)} | HOT: {len(results.get('hot_leads', []))} | WARM: {len(results.get('warm_leads', []))}")

        elif choice == "3":
            print("\n[MAIN] 🏙️ Campanie Vânzare Arad...")
            results = run_arad_campaign(client_id)
            print(f"\n✅ Finalizat! Mesaje: {results.get('sent', 0)} | HOT: {len(results.get('hot_leads', []))} | WARM: {len(results.get('warm_leads', []))}")

        elif choice == "4":
            print("\n[MAIN] 💅 Campanie Salon Timișoara...")
            results = run_salon_campaign(client_id)
            print(f"\n✅ Finalizat! Mesaje: {results.get('sent', 0)}")

        elif choice == "5":
            print("\n[MAIN] ⚙️ Campanie Custom...")
            property_data = configure_property()
            results = run_real_estate_campaign(client_id, property_data)
            print(f"\n✅ Finalizat! Mesaje: {results.get('sent', 0)} | HOT: {len(results.get('hot_leads', []))} | WARM: {len(results.get('warm_leads', []))}")

        elif choice == "P":
            print("\n[MAIN] 🏢 Rulând TOATE proprietățile din portofoliu...")
            results = run_portfolio_campaigns(client_id, location="timisoara")
            if "error" not in results:
                print(f"\n✅ Portofoliu procesat!")
                print(f"   Proprietăți: {results.get('properties_processed', 0)}")
                print(f"   Total leads: {results.get('total_leads', 0)}")
                print(f"   HOT leads: {results.get('total_hot', 0)}")
                print(f"   WARM leads: {results.get('total_warm', 0)}")
            else:
                print(f"❌ {results.get('error')}")

        elif choice == "A":
            add_property_to_portfolio(client_id)

        elif choice == "V":
            show_portfolio(client_id)

        elif choice == "6":
            show_stats()

        elif choice == "7":
            show_leads()

        elif choice == "9":
            print("\n[MAIN] 🌐 Pornesc Dashboard Web...")
            print("[MAIN] Deschide: http://localhost:8501")
            os.system("streamlit run dashboard.py &")

        elif choice == "N":
            show_notifications(client_id)

        elif choice == "0":
            print("\n[MAIN] La revedere! 👋")
            sys.exit(0)

        else:
            print("[MAIN] ❌ Opțiune invalidă.")


if __name__ == "__main__":
    main()