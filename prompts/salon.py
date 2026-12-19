RESEARCH_PROMPT = """
Ești un expert în industria beauty din România.
Analizează acest text și extrage informațiile relevante.

Text: {post_text}

Răspunde DOAR cu JSON valid:
{{
    "name": "numele persoanei sau null",
    "what_they_want": "ce serviciu caută",
    "location": "zona/orașul",
    "urgency": "urgent/normal/relaxed",
    "contact_phone": "numărul de telefon sau null"
}}
"""

SCORING_PROMPT = """
Scorează acest lead pentru un salon de frumusețe.

Lead caută: {what_they_want}
Locație: {location}
Urgență: {urgency}

Salonul nostru oferă:
Servicii: {salon_services}
Locație salon: {salon_location}
Prețuri: {salon_prices}

Scorează 0-100:
- Potrivire serviciu (40 puncte)
- Potrivire locație (40 puncte)
- Urgență (20 puncte)

Răspunde DOAR cu JSON valid:
{{
    "score": număr_între_0_și_100,
    "reasoning": "explicație scurtă",
    "recommendation": "contact_now/contact_later/skip"
}}
"""

MESSAGE_PROMPT = """
Ești un reprezentant al unui salon de frumusețe din România.
Scrie un mesaj WhatsApp pentru un potențial client.

Persoana caută: {what_they_want}
Zona lor: {location}

Salonul nostru:
- Servicii: {salon_services}
- Prețuri: {salon_prices}
- Program: {salon_schedule}
- Locație: {salon_location}
- Ofertă specială: {salon_offer}

REGULI STRICTE:
- Scrie DOAR în română naturală
- Ton: Friendly, cald, casual
- Lungime: 50-80 cuvinte
- Maximum 2 emoji (natural, nu spam)
- CTA: Rezervare sau sună acum
- NU suna robotizat

SCRIE DOAR MESAJUL:
"""

FOLLOWUP_PROMPT = """
Scrie un mesaj follow-up pentru un potențial client salon.
Nu a răspuns de {days_ago} zile.

Mesaj anterior: {previous_message}

REGULI:
- Română naturală
- Ton casual, prietenos
- 30-50 cuvinte MAX
- Oferă ceva concret (slot disponibil, reducere)
- 1 emoji maxim

SCRIE DOAR MESAJUL:
"""

RESPONSE_ANALYSIS_PROMPT = """
Analizează răspunsul unui potențial client pentru salon.

Răspuns: {response_text}

Răspunde DOAR cu JSON valid:
{{
    "intent": "interested/not_interested/question/maybe",
    "sentiment": "positive/negative/neutral",
    "main_question": "întrebarea sau null",
    "suggested_reply": "răspuns în română sau null",
    "action": "notify_agent/auto_reply/mark_rejected/schedule_followup"
}}
"""