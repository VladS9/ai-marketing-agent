import json
import re
import anthropic
from config import ANTHROPIC_API_KEY
from prompts import real_estate, salon, ecommerce

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

PROMPTS_MAP = {
    "real_estate": real_estate,
    "salon": salon,
    "ecommerce": ecommerce
}


def clean_json_response(response_text: str) -> str:
    """
    Curăță răspunsul JSON din Claude.
    """
    response_text = response_text.strip()

    if "```json" in response_text:
        response_text = response_text.split("```json")[1]
    if "```" in response_text:
        response_text = response_text.split("```")[0]

    return response_text.strip()


def generate_message(business_type: str, lead_data: dict, business_data: dict) -> str:
    """
    Generează mesaj personalizat pentru un lead.
    """
    prompts = PROMPTS_MAP.get(business_type)
    if not prompts:
        raise ValueError(f"Business type necunoscut: {business_type}")

    prompt = prompts.MESSAGE_PROMPT.format(
        **lead_data,
        **business_data
    )

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}]
    )

    return message.content[0].text.strip()


def score_lead(business_type: str, lead_data: dict, business_data: dict) -> dict:
    """
    Scorează un lead folosind Claude.
    """
    prompts = PROMPTS_MAP.get(business_type)
    if not prompts:
        raise ValueError(f"Business type necunoscut: {business_type}")

    prompt = prompts.SCORING_PROMPT.format(
        **lead_data,
        **business_data
    )

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}]
    )

    response_text = clean_json_response(message.content[0].text)

    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        score_match = re.search(r'"score":\s*(\d+)', response_text)
        rec_match = re.search(r'"recommendation":\s*"([^"]+)"', response_text)

        if score_match:
            return {
                "score": int(score_match.group(1)),
                "reasoning": "Analiză completă",
                "recommendation": rec_match.group(1) if rec_match else "contact_now"
            }

        return {
            "score": 50,
            "reasoning": "Nu s-a putut analiza",
            "recommendation": "contact_later"
        }


def analyze_response(business_type: str, response_text: str) -> dict:
    """
    Analizează răspunsul unui lead.
    """
    prompts = PROMPTS_MAP.get(business_type)
    if not prompts:
        raise ValueError(f"Business type necunoscut: {business_type}")

    prompt = prompts.RESPONSE_ANALYSIS_PROMPT.format(
        response_text=response_text
    )

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}]
    )

    response = clean_json_response(message.content[0].text)

    try:
        return json.loads(response)
    except json.JSONDecodeError:
        return {
            "intent": "maybe",
            "sentiment": "neutral",
            "main_question": None,
            "suggested_reply": None,
            "action": "notify_agent"
        }


def generate_followup(business_type: str, lead_data: dict, days_ago: int, previous_message: str) -> str:
    """
    Generează mesaj de follow-up.
    """
    prompts = PROMPTS_MAP.get(business_type)
    if not prompts:
        raise ValueError(f"Business type necunoscut: {business_type}")

    prompt = prompts.FOLLOWUP_PROMPT.format(
        days_ago=days_ago,
        previous_message=previous_message,
        **lead_data
    )

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}]
    )

    return message.content[0].text.strip()


def generate_facebook_comment(lead_post: str, business_data: dict) -> str:
    """
    UNEALTĂ MANUALĂ — nu face parte din pipeline-ul automat de campanie.

    Agentul vede el însuși o postare Facebook (navigare normală, nu scraping),
    lipește textul ei în Dashboard, primește un comentariu sugerat și îl
    postează manual. Nicio postare nu e colectată sau publicată automat.
    """
    prompt = f"""
Ești un agent imobiliar profesionist din România.
Scrie un COMENTARIU scurt pentru această postare Facebook.

Postarea persoanei: {lead_post}

Proprietatea ta:
- Tip: {business_data.get('property_type', '')}
- Locație: {business_data.get('property_location', '')}
- Preț: {business_data.get('property_price', '')} EUR
- Suprafață: {business_data.get('property_sqm', '')} mp
- Descriere: {business_data.get('property_description', '')}

REGULI STRICTE:
- Maximum 60 cuvinte
- Ton: Natural, prietenos, profesional
- Menționează că ai exact ce caută
- CTA: Trimite mesaj privat sau lasă număr
- În română naturală
- NU suna ca spam sau template
- Maximum 1 emoji

SCRIE DOAR COMENTARIUL:
"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=150,
        messages=[{"role": "user", "content": prompt}]
    )

    return message.content[0].text.strip()