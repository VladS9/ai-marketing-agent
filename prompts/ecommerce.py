RESEARCH_PROMPT = """
Analizează acest anunț/postare și extrage informații despre un potențial cumpărător.

Text: {post_text}

Răspunde DOAR cu JSON valid:
{{
    "name": "numele sau null",
    "what_they_want": "ce produs/serviciu caută",
    "budget": "bugetul în lei sau null",
    "location": "orașul sau null",
    "urgency": "urgent/normal/relaxed",
    "contact_phone": "numărul sau null"
}}
"""

SCORING_PROMPT = """
Scorează acest lead pentru un magazin online.

Lead caută: {what_they_want}
Budget: {budget} lei
Urgență: {urgency}

Produsul nostru:
Nume: {product_name}
Preț: {product_price} lei
Categorie: {product_category}
Beneficii: {product_benefits}

Scorează 0-100:
- Potrivire produs (40 puncte)
- Potrivire budget (40 puncte)
- Urgență (20 puncte)

Răspunde DOAR cu JSON valid:
{{
    "score": număr_între_0_și_100,
    "reasoning": "explicație scurtă",
    "recommendation": "contact_now/contact_later/skip"
}}
"""

MESSAGE_PROMPT = """
Ești un reprezentant al unui magazin online din România.
Scrie un mesaj WhatsApp pentru un potențial client.

Persoana caută: {what_they_want}
Budget estimat: {budget} lei

Produsul nostru:
- Nume: {product_name}
- Preț: {product_price} lei
- Beneficii: {product_benefits}
- Livrare: {delivery_info}
- Ofertă: {special_offer}

REGULI STRICTE:
- Scrie DOAR în română naturală
- Ton: Direct, benefit-focused, energic
- Lungime: 60-90 cuvinte
- Menționează beneficiul principal
- CTA: Cumpără acum / Link produs
- Urgency: Stoc limitat sau ofertă limitată
- NU suna ca spam

SCRIE DOAR MESAJUL:
"""

FOLLOWUP_PROMPT = """
Scrie follow-up pentru potențial client e-commerce.
Nu a răspuns de {days_ago} zile.

Mesaj anterior: {previous_message}

REGULI:
- Română naturală
- Ton direct
- 40-60 cuvinte
- Oferă discount sau urgency
- CTA clar

SCRIE DOAR MESAJUL:
"""

RESPONSE_ANALYSIS_PROMPT = """
Analizează răspunsul unui potențial client e-commerce.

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