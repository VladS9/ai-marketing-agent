import time
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()

from database.connection import SessionLocal
from database.models import Client, Property, Campaign, Notification
from components.property_manager import (
    get_active_properties,
    get_property_as_config,
    update_property_stats
)
from agents.orchestrator import MarketingOrchestrator


def get_db():
    return SessionLocal()


def create_notification(
    client_id: int,
    notif_type: str,
    title: str,
    message: str,
    lead_id: int = None,
    campaign_id: int = None
):
    """
    Creează notificare în DB pentru dashboard.
    """
    db = get_db()
    try:
        notif = Notification(
            client_id=client_id,
            lead_id=lead_id,
            campaign_id=campaign_id,
            type=notif_type,
            title=title,
            message=message,
            read=False
        )
        db.add(notif)
        db.commit()
        print(f"[NOTIF] 🔔 {title}")
    except Exception as e:
        print(f"[NOTIF] Eroare: {e}")
        db.rollback()
    finally:
        db.close()


def create_campaign_record(
    client_id: int,
    property_id: int,
    campaign_type: str = "sale"
) -> Campaign:
    """
    Creează înregistrare campanie în DB.
    """
    db = get_db()
    try:
        campaign = Campaign(
            client_id=client_id,
            property_id=property_id,
            status="running",
            campaign_type=campaign_type,
            started_at=datetime.now()
        )
        db.add(campaign)
        db.commit()
        db.refresh(campaign)
        return campaign
    except Exception as e:
        print(f"[CAMPAIGN] Eroare creare: {e}")
        db.rollback()
        return None
    finally:
        db.close()


def update_campaign_record(campaign_id: int, results: dict):
    """
    Actualizează statisticile campaniei după rulare.
    """
    db = get_db()
    try:
        campaign = db.query(Campaign).filter(
            Campaign.id == campaign_id
        ).first()

        if campaign:
            campaign.leads_found += results.get("sent", 0)
            campaign.messages_sent += results.get("sent", 0)
            campaign.whatsapp_sent += len([
                l for l in results.get("messages_log", [])
                if l.get("whatsapp_sent")
            ])
            campaign.interested_leads += len(results.get("hot_leads", []))
            campaign.last_run_at = datetime.now()
            db.commit()

    except Exception as e:
        print(f"[CAMPAIGN] Eroare update: {e}")
        db.rollback()
    finally:
        db.close()


class PortfolioAgent:
    """
    Agent care gestionează TOATE proprietățile unui client.
    Rulează campanii pentru fiecare proprietate activă.
    """

    def __init__(self, client_id: int, location: str = "timisoara"):
        self.client_id = client_id
        self.location = location
        print(f"\n[PORTFOLIO] ====== PORTFOLIO AGENT ======")
        print(f"[PORTFOLIO] Client ID: {client_id}")
        print(f"[PORTFOLIO] Locație: {location.capitalize()}")

    def run_all_campaigns(self) -> dict:
        """
        Rulează campanii pentru TOATE proprietățile active.
        """
        print(f"\n[PORTFOLIO] Start: {datetime.now().strftime('%d/%m/%Y %H:%M')}")

        # Obține toate proprietățile active
        properties = get_active_properties(self.client_id)

        if not properties:
            print("[PORTFOLIO] ❌ Nu există proprietăți active!")
            return {"error": "Nu există proprietăți active"}

        print(f"[PORTFOLIO] Proprietăți active: {len(properties)}")
        for p in properties:
            print(f"[PORTFOLIO]   - {p['title'][:50]} | {p['price']} EUR")

        # Rezultate totale
        total_results = {
            "properties_processed": 0,
            "total_leads": 0,
            "total_messages": 0,
            "total_hot": 0,
            "total_warm": 0,
            "property_results": []
        }

        # Rulează campanie pentru fiecare proprietate
        for prop in properties:
            print(f"\n[PORTFOLIO] ═══ Proprietate: {prop['title'][:50]} ═══")

            # Creează înregistrare campanie
            campaign = create_campaign_record(
                self.client_id,
                prop["id"],
                "sale"
            )

            # Configurează campania
            campaign_config = {
                "location": self.location,
                "use_facebook": False,
                "property_data": get_property_as_config(prop["id"], self.client_id)
            }

            # Rulează orchestratorul
            try:
                orchestrator = MarketingOrchestrator(
                    client_id=self.client_id,
                    business_type="real_estate",
                    campaign_config=campaign_config
                )

                results = orchestrator.run()

                # Actualizează statistici
                if campaign:
                    update_campaign_record(campaign.id, results)

                update_property_stats(
                    property_id=prop["id"],
                    leads_found=results.get("sent", 0),
                    messages_sent=results.get("sent", 0),
                    interested_leads=len(results.get("hot_leads", []))
                )

                # Notificări pentru hot leads
                if results.get("hot_leads"):
                    for hot_lead in results["hot_leads"]:
                        create_notification(
                            client_id=self.client_id,
                            notif_type="hot_lead",
                            title=f"🔥 Lead HOT pentru {prop['title'][:30]}!",
                            message=f"Cineva e interesat de proprietatea ta!\n"
                                   f"Ce caută: {hot_lead['what_they_want'][:100]}\n"
                                   f"Telefon: {hot_lead.get('phone', 'N/A')}\n"
                                   f"Score: {hot_lead['score']}",
                            campaign_id=campaign.id if campaign else None
                        )

                # Actualizează totale
                total_results["properties_processed"] += 1
                total_results["total_leads"] += results.get("sent", 0)
                total_results["total_messages"] += results.get("sent", 0)
                total_results["total_hot"] += len(results.get("hot_leads", []))
                total_results["total_warm"] += len(results.get("warm_leads", []))

                total_results["property_results"].append({
                    "property": prop["title"][:50],
                    "leads": results.get("sent", 0),
                    "hot": len(results.get("hot_leads", [])),
                    "warm": len(results.get("warm_leads", []))
                })

            except Exception as e:
                print(f"[PORTFOLIO] Eroare campanie: {e}")
                continue

            # Pauză între proprietăți
            if prop != properties[-1]:
                print(f"\n[PORTFOLIO] Pauză 10 secunde între proprietăți...")
                time.sleep(10)

        # Notificare finală
        create_notification(
            client_id=self.client_id,
            notif_type="campaign_complete",
            title="✅ Toate campaniile finalizate!",
            message=f"Rezumat:\n"
                   f"Proprietăți procesate: {total_results['properties_processed']}\n"
                   f"Total leads: {total_results['total_leads']}\n"
                   f"HOT leads: {total_results['total_hot']}\n"
                   f"WARM leads: {total_results['total_warm']}"
        )

        # Raport final
        self.print_portfolio_report(total_results)

        return total_results

    def print_portfolio_report(self, results: dict):
        """
        Afișează raport complet al tuturor campaniilor.
        """
        print(f"""
╔══════════════════════════════════════════╗
║      RAPORT PORTFOLIO AI AGENT 🏠         ║
╠══════════════════════════════════════════╣
║ Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}
║ Client: {self.client_id}
║ Locație: {self.location.capitalize()}
╠══════════════════════════════════════════╣
║ REZULTATE TOTALE:
║ 🏠 Proprietăți procesate: {results['properties_processed']}
║ 🎯 Total leads: {results['total_leads']}
║ 🔥 HOT leads: {results['total_hot']}
║ 🟡 WARM leads: {results['total_warm']}
╠══════════════════════════════════════════╣
║ PER PROPRIETATE:""")

        for prop_result in results["property_results"]:
            print(f"║ • {prop_result['property'][:35]}")
            print(f"║   Leads: {prop_result['leads']} | HOT: {prop_result['hot']} | WARM: {prop_result['warm']}")

        print("╚══════════════════════════════════════════╝")