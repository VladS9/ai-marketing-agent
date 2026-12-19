import json
import requests
from bs4 import BeautifulSoup
import time
import random
from dotenv import load_dotenv
load_dotenv()

from database.connection import SessionLocal
from database.models import Property, Client, Campaign


def get_db():
    return SessionLocal()


def add_property_manual(
    client_id: int,
    title: str,
    property_type: str,
    rooms: int,
    sqm: int,
    price: int,
    location: str,
    description: str,
    images: list = None
) -> Property:
    """
    Adaugă o proprietate manual în portofoliu.
    """
    db = get_db()
    try:
        prop = Property(
            client_id=client_id,
            title=title,
            property_type=property_type,
            rooms=rooms,
            sqm=sqm,
            price=price,
            location=location,
            description=description,
            images=json.dumps(images or []),
            source="manual",
            status="active",
            campaign_active=True
        )

        db.add(prop)
        db.commit()
        db.refresh(prop)

        print(f"[PROPERTY] ✅ Proprietate adăugată: {title}")
        return prop

    except Exception as e:
        print(f"[PROPERTY] Eroare: {e}")
        db.rollback()
        return None
    finally:
        db.close()


def get_active_properties(client_id: int) -> list:
    """
    Returnează toate proprietățile active ale unui client.
    """
    db = get_db()
    try:
        properties = db.query(Property).filter(
            Property.client_id == client_id,
            Property.status == "active",
            Property.campaign_active == True
        ).all()

        result = []
        for prop in properties:
            result.append({
                "id": prop.id,
                "title": prop.title,
                "property_type": prop.property_type,
                "rooms": prop.rooms,
                "sqm": prop.sqm,
                "price": prop.price,
                "location": prop.location,
                "description": prop.description,
                "source": prop.source,
                "leads_found": prop.leads_found,
                "messages_sent": prop.messages_sent,
                "responses_received": prop.responses_received,
                "interested_leads": prop.interested_leads,
                "status": prop.status
            })

        return result

    except Exception as e:
        print(f"[PROPERTY] Eroare: {e}")
        return []
    finally:
        db.close()


def update_property_stats(
    property_id: int,
    leads_found: int = 0,
    messages_sent: int = 0,
    responses_received: int = 0,
    interested_leads: int = 0
):
    """
    Actualizează statisticile unei proprietăți.
    """
    db = get_db()
    try:
        prop = db.query(Property).filter(
            Property.id == property_id
        ).first()

        if prop:
            prop.leads_found += leads_found
            prop.messages_sent += messages_sent
            prop.responses_received += responses_received
            prop.interested_leads += interested_leads
            db.commit()

    except Exception as e:
        print(f"[PROPERTY] Eroare update stats: {e}")
        db.rollback()
    finally:
        db.close()


def mark_property_sold(property_id: int):
    """
    Marchează o proprietate ca vândută.
    """
    db = get_db()
    try:
        prop = db.query(Property).filter(
            Property.id == property_id
        ).first()

        if prop:
            prop.status = "sold"
            prop.campaign_active = False
            db.commit()
            print(f"[PROPERTY] ✅ Proprietate {property_id} marcată ca vândută!")

    except Exception as e:
        print(f"[PROPERTY] Eroare: {e}")
        db.rollback()
    finally:
        db.close()


def pause_property_campaign(property_id: int):
    """
    Pausează campania pentru o proprietate.
    """
    db = get_db()
    try:
        prop = db.query(Property).filter(
            Property.id == property_id
        ).first()

        if prop:
            prop.campaign_active = False
            db.commit()
            print(f"[PROPERTY] ⏸️ Campanie pausată pentru proprietatea {property_id}")

    except Exception as e:
        print(f"[PROPERTY] Eroare: {e}")
        db.rollback()
    finally:
        db.close()


IMOBILIARE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept-Language": "ro-RO,ro;q=0.9",
}


def scrape_imobiliare_ro(location: str = "timisoara", max_properties: int = 10) -> list:
    """
    Scrapeaza proprietăți noi de pe imobiliare.ro
    """
    print(f"[IMOBILIARE] Căutare proprietăți în {location}...")
    properties = []

    urls = [
        f"https://www.imobiliare.ro/vanzare-apartamente/{location}/",
        f"https://www.imobiliare.ro/vanzare-case-vile/{location}/",
    ]

    for url in urls:
        try:
            response = requests.get(url, headers=IMOBILIARE_HEADERS, timeout=10)
            if response.status_code != 200:
                print(f"[IMOBILIARE] Eroare {response.status_code} pentru {url}")
                continue

            soup = BeautifulSoup(response.text, "html.parser")

            # Caută listings
            listings = soup.find_all("div", {"class": lambda x: x and "card" in str(x).lower()})

            print(f"[IMOBILIARE] Găsite {len(listings)} listings pe {url}")

            for listing in listings[:max_properties]:
                try:
                    # Titlu
                    title_elem = listing.find(["h2", "h3", "a"])
                    title = title_elem.text.strip() if title_elem else ""

                    # Preț
                    price_elem = listing.find(["span", "div"], string=lambda x: x and "€" in str(x))
                    price_text = price_elem.text.strip() if price_elem else "0"
                    price = int(''.join(filter(str.isdigit, price_text))) if price_text else 0

                    # Link
                    link_elem = listing.find("a", href=True)
                    link = link_elem["href"] if link_elem else ""
                    if link and not link.startswith("http"):
                        link = "https://www.imobiliare.ro" + link

                    if title:
                        properties.append({
                            "title": title,
                            "price": price,
                            "location": location.capitalize(),
                            "source_url": link,
                            "source": "imobiliare.ro",
                            "property_type": "apartament" if "apartament" in url else "casa"
                        })

                except Exception as e:
                    continue

            time.sleep(random.uniform(1, 2))

        except Exception as e:
            print(f"[IMOBILIARE] Eroare scraping: {e}")

    print(f"[IMOBILIARE] Total proprietăți găsite: {len(properties)}")
    return properties


def auto_import_from_imobiliare(client_id: int, location: str = "timisoara") -> list:
    """
    Importă automat proprietăți noi de pe imobiliare.ro
    """
    print(f"[IMOBILIARE] Auto-import pentru {location}...")

    scraped = scrape_imobiliare_ro(location, max_properties=10)
    imported = []

    db = get_db()

    for prop_data in scraped:
        try:
            # Verifică dacă proprietatea există deja
            existing = db.query(Property).filter(
                Property.source_url == prop_data.get("source_url", ""),
                Property.client_id == client_id
            ).first()

            if existing:
                continue

            # Adaugă proprietatea nouă
            prop = Property(
                client_id=client_id,
                title=prop_data.get("title", ""),
                property_type=prop_data.get("property_type", "apartament"),
                rooms=prop_data.get("rooms", 0),
                sqm=prop_data.get("sqm", 0),
                price=prop_data.get("price", 0),
                location=prop_data.get("location", location),
                description=prop_data.get("title", ""),
                source="imobiliare.ro",
                source_url=prop_data.get("source_url", ""),
                status="active",
                campaign_active=True
            )

            db.add(prop)
            db.commit()
            db.refresh(prop)

            imported.append(prop)
            print(f"[IMOBILIARE] ✅ Importat: {prop.title[:50]}")

        except Exception as e:
            print(f"[IMOBILIARE] Eroare import: {e}")
            db.rollback()

    db.close()

    print(f"[IMOBILIARE] Total importate: {len(imported)} proprietăți noi")
    return imported


def get_property_as_config(property_id: int, client_id: int) -> dict:
    """
    Returnează o proprietate în formatul campaign_config
    pentru a fi folosit de Orchestrator.
    """
    db = get_db()
    try:
        prop = db.query(Property).filter(
            Property.id == property_id,
            Property.client_id == client_id
        ).first()

        if not prop:
            return {}

        return {
            "property_type": prop.property_type or "Apartament",
            "property_rooms": str(prop.rooms or ""),
            "property_sqm": str(prop.sqm or ""),
            "property_price": str(prop.price or ""),
            "property_location": prop.location or "",
            "property_description": prop.description or prop.title or ""
        }

    except Exception as e:
        print(f"[PROPERTY] Eroare: {e}")
        return {}
    finally:
        db.close()