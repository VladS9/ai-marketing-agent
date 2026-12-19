"""
Populează o bază de date GOALĂ cu date fictive, ca aplicația să poată fi
explorată fără cheie Anthropic:  python seed_demo.py
"""
from database.connection import SessionLocal, init_db
from database.models import Campaign, Client, Lead, Message, Property

# (nume, telefon fictiv, sursă, cerere, buget, zonă, scor, status, mesaj)
LEADS = [
    ("Ana Demo", "0700000001", "meta_ads", "Apartament 3 camere, zonă centrală, aproape de parc", 150000,
     "Timișoara", 88, "hot",
     "Bună ziua, Ana! Avem un apartament renovat de 3 camere, 78 mp, în zona centrală, cu vedere spre parc, "
     "la 145.000 EUR. Vi s-ar potrivi o vizionare săptămâna aceasta?"),
    ("Mihai Demo", "0700000002", "manual", "2-3 camere, buget flexibil, mutare în primăvară", 130000,
     "Timișoara", 61, "warm",
     "Bună ziua, Mihai! Am un apartament de 3 camere în zona centrală care ar putea corespunde cerințelor "
     "dumneavoastră. Doriți să vă trimit detalii și poze?"),
    ("Ioana Demo", "0700000003", "csv_import", "Casă cu grădină, 4 camere", 210000,
     "Arad", 74, "contacted",
     "Bună ziua, Ioana! Avem o casă de 4 camere cu grădină în Arad, la 205.000 EUR. Când ați fi disponibilă "
     "pentru o vizionare?"),
    ("Radu Demo", "0700000004", "manual", "Garsonieră pentru investiție", 65000, "Timișoara", 0, "new", None),
]


def seed():
    init_db()
    db = SessionLocal()
    try:
        if db.query(Client).first() or db.query(Lead).first():
            raise SystemExit("Baza de date conține deja date. Seed-ul rulează doar pe o bază goală.")

        client = Client(name="Agenție Demo", business_type="real_estate")
        db.add(client)
        db.flush()

        flat = Property(client_id=client.id, title="Apartament 3 camere, central", property_type="apartament",
                        rooms=3, sqm=78, price=145000, location="Timișoara, zona centrală",
                        description="Renovat complet, etaj 3, vedere spre parc")
        house = Property(client_id=client.id, title="Casă 4 camere cu grădină", property_type="casa",
                         rooms=4, sqm=140, price=205000, location="Arad",
                         description="Grădină 400 mp, garaj")
        db.add_all([flat, house])
        db.flush()
        db.add(Campaign(client_id=client.id, property_id=flat.id, status="completed",
                        leads_found=3, messages_sent=3, whatsapp_sent=1))

        for name, phone, source, want, budget, location, score, status, text in LEADS:
            lead = Lead(client_id=client.id, name=name, phone=phone, source=source, what_they_want=want,
                        budget=budget, location=location, score=score, status=status)
            db.add(lead)
            db.flush()
            if text:
                sent = status == "contacted"
                db.add(Message(lead_id=lead.id, message_text=text, delivered=sent,
                               message_type="whatsapp" if sent else "pending_approval"))
        db.commit()
        print(f"✅ Date demo: 2 proprietăți, {len(LEADS)} lead-uri")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
