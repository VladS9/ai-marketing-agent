"""
Canal de trimitere WhatsApp — varianta MVP fără automatizare.

Nu mai există nicio integrare de trimitere automată (Green API a fost eliminat:
încălca ToS WhatsApp și risca ban pe numărul agenției). În schimb generăm
link-uri wa.me cu mesajul precompletat: agentul deschide link-ul, verifică
mesajul și apasă el însuși "Trimite" din aplicația lui WhatsApp.

Pentru volum mare, varianta matură este WhatsApp Business API oficial printr-un
BSP autorizat (Twilio, 360dialog etc.) — de evaluat separat.
"""

from urllib.parse import quote


def format_phone(phone: str) -> str:
    """
    Normalizează numărul de telefon la format internațional pentru wa.me.
    Ex: 0721234567 -> 40721234567
    """
    phone = phone.strip().replace(" ", "").replace("-", "").replace("+", "")

    if phone.startswith("0"):
        phone = "4" + phone

    if not phone.startswith("40"):
        phone = "40" + phone

    return phone


def build_wa_link(phone: str, message: str) -> str:
    """
    Construiește link wa.me cu mesajul precompletat.
    Deschiderea link-ului pornește o conversație în WhatsApp-ul agentului;
    trimiterea rămâne acțiune manuală a agentului.
    """
    number = format_phone(phone)
    return f"https://wa.me/{number}?text={quote(message)}"
