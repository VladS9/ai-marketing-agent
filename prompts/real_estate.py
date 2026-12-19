RESEARCH_PROMPT = """
Ești un expert în piața imobiliară din România.
Analizează acest anunț și extrage informațiile relevante.

Anunț: {post_text}

Răspunde DOAR cu JSON valid, fără explicații:
{{
    "name": "numele persoanei dacă e menționat sau null",
    "what_they_want": "ce caută exact",
    "budget": "bugetul în EUR dacă e menționat sau null",
    "location": "zona/orașul dorit",
    "urgency": "urgent/normal/relaxed bazat pe tonul anunțului",
    "contact_phone": "numărul de telefon dacă există sau null"
}}
"""

SCORING_PROMPT = """
Ești un expert în calificarea lead-urilor imobiliare din România.

Lead caută: {what_they_want}
Budget: {budget} EUR
Locație dorită: {location}
Urgență: {urgency}

Proprietatea pe care o promovăm:
Tip: {property_type}
Preț: {property_price} EUR
Locație: {property_location}
Camere: {property_rooms}

Scorează acest lead de la 0 la 100 bazat pe:
- Potrivire budget (30 puncte)
- Potrivire locație (30 puncte)
- Urgență (20 puncte)
- Potrivire tip proprietate (20 puncte)

Răspunde DOAR cu JSON valid:
{{
    "score": număr_între_0_și_100,
    "reasoning": "explicație scurtă în română",
    "recommendation": "contact_now/contact_later/skip"
}}
"""

MESSAGE_PROMPT = """
Ești un agent imobiliar profesionist din România.
Scrie un mesaj WhatsApp personalizat și natural.

Persoana caută: {what_they_want}
Budget lor: {budget} EUR
Zona dorită: {location}

Proprietatea noastră:
- Tip: {property_type}
- Camere: {property_rooms}
- Suprafață: {property_sqm} mp
- Preț: {property_price} EUR
- Locație: {property_location}
- Descriere: {property_description}

REGULI STRICTE:
- Scrie DOAR în română naturală
- Ton: Professional dar cald și prietenos
- Lungime: 80-120 cuvinte
- Menționează SPECIFIC ce caută persoana
- Prezintă proprietatea ca soluție perfectă
- CTA clar: invitație la vizionare
- NU suna ca spam sau template copiat
- NU începe cu "Bună ziua, mă numesc..."
- Fii direct și la obiect

SCRIE DOAR MESAJUL WhatsApp:
"""

FOLLOWUP_PROMPT = """
Ești un agent imobiliar din România.
Persoana nu a răspuns la primul mesaj trimis acum {days_ago} zile.

Mesajul anterior: {previous_message}

Scrie un mesaj de follow-up scurt și natural.

REGULI:
- Scrie DOAR în română
- Ton: Casual, fără presiune
- Lungime: 40-60 cuvinte MAX
- Abordare diferită față de primul mesaj
- Nu fi insistent sau agresiv
- Oferă ceva nou (reducere, info extra, etc.)

SCRIE DOAR MESAJUL:
"""

RESPONSE_ANALYSIS_PROMPT = """
Ești un expert în vânzări imobiliare din România.
Analizează cu ATENȚIE acest răspuns primit de la un potențial client.

Răspuns: {response_text}

GHID CLASIFICARE:
- "interested" = orice semn de interes (vrea vizionare, pune întrebări despre proprietate, zice da, vrea poze, întreabă disponibilitate)
- "not_interested" = refuz clar (nu mă interesează, am găsit altceva, nu mai caut)
- "question" = pune o întrebare specifică fără să confirme interesul
- "maybe" = răspuns ambiguu, nici da nici nu

EXEMPLE:
- "Da, vreau să văd apartamentul" → interested
- "Când putem face vizionare?" → interested  
- "Cât e suprafața?" → question
- "Nu mă interesează" → not_interested
- "Poate, nu știu încă" → maybe

Răspunde DOAR cu JSON valid:
{{
    "intent": "interested/not_interested/question/maybe",
    "sentiment": "positive/negative/neutral",
    "main_question": "întrebarea principală dacă există sau null",
    "suggested_reply": "răspuns scurt și natural în română sau null",
    "action": "notify_agent/auto_reply/mark_rejected/schedule_followup"
}}

REGULI ACTION:
- interested → notify_agent (anunță agentul imediat)
- question → auto_reply (răspunde automat)
- not_interested → mark_rejected
- maybe → schedule_followup
"""