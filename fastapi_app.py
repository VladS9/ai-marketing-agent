"""
AI Marketing Agent - FastAPI Backend
Conectat la PostgreSQL existent (același DB ca dashboard-ul Streamlit)

Pornire:
    uvicorn fastapi_app:app --reload --port 8000

Necesită DATABASE_URL și JWT_SECRET în .env (vezi .env.example).
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Optional, List

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.responses import PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from jose import JWTError, jwt
from passlib.context import CryptContext

from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, func
from sqlalchemy.orm import sessionmaker, Session, declarative_base

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL")
JWT_SECRET = os.getenv("JWT_SECRET")
if not DATABASE_URL or not JWT_SECRET:
    raise RuntimeError("Setează DATABASE_URL și JWT_SECRET în .env (vezi .env.example)")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = 60 * 24 * 7  # 7 zile

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ──────────────────────────────────────────────
# MODELS (reflectă tabelele existente + tabel nou users)
# ──────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(255))
    role = Column(String(20), default="agent")  # admin, manager, agent
    client_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


# Pentru celelalte tabele folosim reflection (citim structura existentă din DB)
from sqlalchemy import MetaData, Table

metadata = MetaData()


def get_table(name):
    return Table(name, metadata, autoload_with=engine)


# ──────────────────────────────────────────────
# DB SESSION
# ──────────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ──────────────────────────────────────────────
# AUTH HELPERS
# ──────────────────────────────────────────────
def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)


def hash_password(password):
    return pwd_context.hash(password)


def create_token(data: dict):
    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MINUTES)
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    cred_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token invalid sau expirat",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise cred_exc
    except JWTError:
        raise cred_exc

    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise cred_exc
    return user


def get_client_id(user: User = Depends(get_current_user)) -> int:
    """Agenția utilizatorului logat. Toate interogările se filtrează după ea."""
    if user.client_id is None:
        raise HTTPException(status_code=403, detail="Utilizatorul nu este asociat unei agenții")
    return user.client_id


# ──────────────────────────────────────────────
# SCHEMAS (Pydantic)
# ──────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class MessageEdit(BaseModel):
    message_text: str


# ──────────────────────────────────────────────
# APP
# ──────────────────────────────────────────────
app = FastAPI(title="AI Marketing Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


LEAD_RETENTION_DAYS = int(os.getenv("LEAD_RETENTION_DAYS", "90"))


def cleanup_stale_leads():
    """
    Politică de retenție (GDPR / minimizare date): lead-urile niciodată
    contactate mai vechi de LEAD_RETENTION_DAYS se șterg, împreună cu
    mesajele lor pending. Lead-urile contactate rămân (istoric relație).
    """
    from sqlalchemy import text
    db = SessionLocal()
    try:
        deleted = db.execute(text("""
            DELETE FROM messages WHERE lead_id IN (
                SELECT id FROM leads
                WHERE status IN ('new', 'hot', 'warm')
                  AND created_at < NOW() - make_interval(days => :days)
            )
        """), {"days": LEAD_RETENTION_DAYS})
        result = db.execute(text("""
            DELETE FROM leads
            WHERE status IN ('new', 'hot', 'warm')
              AND created_at < NOW() - make_interval(days => :days)
        """), {"days": LEAD_RETENTION_DAYS})
        db.commit()
        if result.rowcount:
            print(f"🧹 Retenție: {result.rowcount} lead-uri necontactate >{LEAD_RETENTION_DAYS} zile șterse")
    except Exception as e:
        db.rollback()
        print(f"⚠️ Eroare cleanup retenție: {e}")
    finally:
        db.close()


@app.on_event("startup")
def startup():
    # Creează tabelul users dacă nu există
    Base.metadata.create_all(bind=engine)
    # Politică de retenție date
    cleanup_stale_leads()
    # Creează userul admin din ADMIN_EMAIL / ADMIN_PASSWORD dacă nu există niciunul
    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            email = os.getenv("ADMIN_EMAIL")
            password = os.getenv("ADMIN_PASSWORD")
            if not email or not password:
                print("⚠️ Niciun utilizator: setează ADMIN_EMAIL și ADMIN_PASSWORD în .env")
                return
            admin = User(
                email=email,
                password_hash=hash_password(password),
                name="Admin",
                role="admin",
                client_id=1,
            )
            db.add(admin)
            db.commit()
            print(f"✅ User admin creat: {email}")
    finally:
        db.close()


# ──────────────────────────────────────────────
# AUTH ENDPOINTS
# ──────────────────────────────────────────────
@app.post("/auth/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email sau parolă greșită")

    token = create_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(
        access_token=token,
        user={
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role,
            "client_id": user.client_id,
        },
    )


@app.get("/auth/me")
def me(user: User = Depends(get_current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "role": user.role,
        "client_id": user.client_id,
    }


# ──────────────────────────────────────────────
# STATS
# ──────────────────────────────────────────────
@app.get("/api/stats")
def get_stats(client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    from sqlalchemy import text

    def scalar(q):
        return db.execute(text(q), {"cid": client_id}).scalar() or 0

    messages = "SELECT COUNT(*) FROM messages m JOIN leads l ON l.id = m.lead_id WHERE l.client_id = :cid"

    total_leads = scalar("SELECT COUNT(*) FROM leads WHERE client_id = :cid")
    hot_leads = scalar("SELECT COUNT(*) FROM leads WHERE client_id = :cid AND status='hot'")
    warm_leads = scalar("SELECT COUNT(*) FROM leads WHERE client_id = :cid AND status='warm'")
    contacted = scalar("SELECT COUNT(*) FROM leads WHERE client_id = :cid AND status='contacted'")
    total_messages = scalar(messages)
    pending = scalar(messages + " AND m.message_type='pending_approval'")
    sent_wa = scalar(messages + " AND m.message_type='whatsapp'")
    sent_fb = scalar(messages + " AND m.message_type='facebook_comment'")
    properties = scalar("SELECT COUNT(*) FROM properties WHERE client_id = :cid AND status='active'")
    campaigns = scalar("SELECT COUNT(*) FROM campaigns WHERE client_id = :cid")

    conversion = round((contacted / total_leads * 100), 1) if total_leads else 0.0

    return {
        "total_leads": total_leads,
        "hot_leads": hot_leads,
        "warm_leads": warm_leads,
        "contacted": contacted,
        "total_messages": total_messages,
        "pending_approval": pending,
        "sent_whatsapp": sent_wa,
        "sent_facebook": sent_fb,
        "active_properties": properties,
        "active_campaigns": campaigns,
        "conversion_rate": conversion,
    }


# ──────────────────────────────────────────────
# PROPERTIES
# ──────────────────────────────────────────────
@app.get("/api/properties")
def get_properties(client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    from sqlalchemy import text
    rows = db.execute(text("""
        SELECT id, title, property_type, rooms, sqm, price, location,
               description, status, leads_found, messages_sent,
               responses_received, interested_leads
        FROM properties
        WHERE client_id = :cid AND status = 'active'
        ORDER BY created_at DESC
    """), {"cid": client_id}).mappings().all()

    result = []
    for r in rows:
        leads = r["leads_found"] or 0
        interested = r["interested_leads"] or 0
        progress = round((interested / leads * 100)) if leads else 0
        result.append({
            "id": r["id"],
            "title": r["title"],
            "property_type": r["property_type"],
            "rooms": r["rooms"],
            "sqm": r["sqm"],
            "price": r["price"],
            "location": r["location"],
            "description": r["description"],
            "status": r["status"],
            "leads_found": leads,
            "messages_sent": r["messages_sent"] or 0,
            "interested_leads": interested,
            "progress": progress,
        })
    return result


class PropertyCreate(BaseModel):
    title: str
    property_type: str = "apartament"
    rooms: int = 3
    sqm: int = 78
    price: int = 145000
    location: str = "Timișoara"
    description: str = ""


class ImportLinkRequest(BaseModel):
    url: str


class PropertyCSVItem(BaseModel):
    title: str
    property_type: str = "apartament"
    rooms: int = 0
    sqm: int = 0
    price: int = 0
    location: str = ""
    description: str = ""


class ImportCSVRequest(BaseModel):
    properties: List[PropertyCSVItem]


@app.post("/api/properties")
def create_property(req: PropertyCreate, client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    from components.property_manager import add_property_manual

    prop = add_property_manual(
        client_id=client_id,
        title=req.title,
        property_type=req.property_type,
        rooms=req.rooms,
        sqm=req.sqm,
        price=req.price,
        location=req.location,
        description=req.description,
    )
    return {"success": True, "id": prop.id}


LISTING_SITES = ("imobiliare.ro", "storia.ro", "olx.ro")


def _listing_site(url: str) -> str:
    """Site-ul permis căruia îi aparține URL-ul, sau 400. Previne SSRF."""
    from urllib.parse import urlsplit
    try:
        parts = urlsplit(url.strip())
        host, port = (parts.hostname or "").lower(), parts.port
    except ValueError:
        host, port, parts = "", None, None
    if parts and parts.scheme == "https" and port in (None, 443) and not parts.username:
        for site in LISTING_SITES:
            if host == site or host.endswith("." + site):
                return site
    raise HTTPException(status_code=400, detail="Sunt acceptate doar link-uri https de pe imobiliare.ro, storia.ro sau olx.ro")


def _fetch_listing(url: str, headers: dict):
    """Descarcă anunțul; verifică fiecare redirect (OLX trimite spre Storia)."""
    import requests as http
    from urllib.parse import urljoin
    for _ in range(5):
        site = _listing_site(url)
        response = http.get(url.strip(), headers=headers, timeout=15, allow_redirects=False)
        if not response.is_redirect:
            response.raise_for_status()
            return site, response.text
        url = urljoin(url, response.headers["location"])
    raise HTTPException(status_code=400, detail="Prea multe redirecționări")


@app.post("/api/properties/import-link")
def import_property_from_link(req: ImportLinkRequest, client_id: int = Depends(get_client_id)):
    """Citește datele unui anunț de pe imobiliare.ro, storia.ro sau olx.ro."""
    try:
        from bs4 import BeautifulSoup
    except ImportError as e:
        raise HTTPException(status_code=500, detail=f"Dependență lipsă: {e}. Rulează: pip install requests beautifulsoup4")

    import re

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
        }
        site, html = _fetch_listing(req.url, headers)
        soup = BeautifulSoup(html, "html.parser")
    except HTTPException:
        raise
    except Exception as e:
        print(f"[IMPORT] Eroare link: {e}")
        raise HTTPException(status_code=400, detail="Nu am putut accesa anunțul")

    result = {
        "title": "", "price": 0, "location": "", "rooms": 0,
        "sqm": 0, "property_type": "apartament", "description": "",
    }

    # ── helpers ────────────────────────────────────────────────────────────────

    def first_text(*selectors):
        for sel in selectors:
            el = soup.select_one(sel)
            if el:
                return el.get_text(strip=True)
        return ""

    def og(prop):
        el = soup.find("meta", property=prop) or soup.find("meta", attrs={"name": prop})
        return el.get("content", "").strip() if el else ""

    def extract_price(text):
        # strip thousands separators then grab first run of digits
        cleaned = text.replace(".", "").replace(",", "").replace("\xa0", "").replace(" ", "")
        nums = re.findall(r"\d{3,}", cleaned)  # at least 3 digits — avoids matching "3 camere"
        return int(nums[0]) if nums else 0

    def scan_for_rooms_sqm(tags):
        for el in tags:
            text = el.get_text(strip=True)
            if not result["rooms"]:
                m = re.search(r"(\d+)\s*camere?", text, re.I)
                if m:
                    result["rooms"] = int(m.group(1))
            if not result["sqm"]:
                m = re.search(r"(\d+)\s*m[²p2]", text, re.I)
                if m:
                    result["sqm"] = int(m.group(1))

    # ── STORIA.RO (also handles OLX links that redirect here) ────────────────
    if site in ("storia.ro", "olx.ro"):
        # Title: dedicated data-cy element; fall back to og:title stripped of " - ID • site" suffix
        result["title"] = first_text("[data-cy='adPageAdTitle']", "h1")
        if not result["title"]:
            raw_title = og("og:title")
            result["title"] = re.sub(r"\s*-\s*\d+\s*[•·].*$", "", raw_title).strip()

        # Price: dedicated data-cy element
        price_text = first_text("[data-cy='adPageHeaderPrice']", "[data-cy='advert-price']", "span[itemprop='price']")
        if not price_text:
            price_text = og("og:price:amount")
        if price_text:
            result["price"] = extract_price(price_text)

        # Location: [data-cy="breadcrumb"] elements; skip category/rooms filters, join the rest
        crumb_els = soup.select("[data-cy='breadcrumb']")
        crumb_texts = [el.get_text(strip=True) for el in crumb_els if el.get_text(strip=True)]
        location_parts = [c for c in crumb_texts if not re.search(r"^\d+\s*cam|inchir|vanzar|apartam|garson|teren|casa", c, re.I)]
        result["location"] = ", ".join(location_parts)[:100] if location_parts else og("og:locality")

        # Description: data-cy element is JS-rendered and empty in static HTML — use og:description
        desc_el = soup.select_one("[data-cy='adPageAdDescription']")
        desc_text = desc_el.get_text(strip=True) if desc_el else ""
        result["description"] = (desc_text or og("og:description"))[:500]

        scan_for_rooms_sqm(soup.find_all(["span", "li", "div", "p"]))

    # ── IMOBILIARE.RO ──────────────────────────────────────────────────────────
    else:
        # h1 is often an injected ad/carousel — og:title is the canonical listing title
        result["title"] = og("og:title") or first_text("h1.titlu-anunt")

        # Price: JSON-LD PriceSpecification is the most reliable source
        m_price = re.search(r'"price"\s*:\s*(\d{3,})', html)
        if m_price:
            result["price"] = int(m_price.group(1))
        if not result["price"]:
            price_text = first_text("span[itemprop='price']", "[class*='pret']", "[class*='price']")
            if price_text:
                result["price"] = extract_price(price_text)

        # Location: og:title reliably ends with "în [zona] NEIGHBORHOOD, CITY"
        og_title_text = og("og:title")
        m_loc = re.search(r'(?:în zona|în)\s+(.+?)\s*$', og_title_text, re.I)
        if m_loc:
            result["location"] = m_loc.group(1).strip()[:100]
        if not result["location"]:
            # Fallback: last streetAddress in JSON-LD (first is always the company address)
            all_addrs = re.findall(r'"streetAddress"\s*:\s*"([^"]+)"', html)
            if len(all_addrs) > 1:
                result["location"] = all_addrs[-1].strip()[:100]
            elif all_addrs:
                result["location"] = all_addrs[0].strip()[:100]

        result["description"] = og("og:description")[:500]

        # Rooms and sqm: extract from og:title / og:description to avoid pollution
        # from recommended listings embedded in page JSON
        for text in [og("og:title"), og("og:description"), og("description")]:
            if not result["rooms"]:
                m = re.search(r"(\d+)\s*camere?", text, re.I)
                if m:
                    result["rooms"] = int(m.group(1))
            if not result["sqm"]:
                m = re.search(r"(\d+)\s*m[²p2]", text, re.I)
                if m:
                    result["sqm"] = int(m.group(1))

    # ── UNIVERSAL OG + REGEX FALLBACKS (fill any still-empty fields) ───────────

    if not result["title"]:
        result["title"] = og("og:title") or (soup.title.get_text(strip=True)[:100] if soup.title else "")

    if not result["description"]:
        result["description"] = (og("og:description") or og("description"))[:500]

    page_text = soup.get_text(" ", strip=True)

    if not result["price"]:
        m = re.search(r"(\d[\d\s\.]*)[  ]*(?:€|EUR|euro)", page_text, re.I)
        if m:
            result["price"] = extract_price(m.group(1))

    if not result["rooms"]:
        m = re.search(r"(\d+)\s*camere?", page_text, re.I)
        if m:
            result["rooms"] = int(m.group(1))

    if not result["sqm"]:
        m = re.search(r"(\d+)\s*m[²p2]", page_text, re.I)
        if m:
            result["sqm"] = int(m.group(1))

    if not result["location"]:
        # Try og:locality, then last meaningful breadcrumb
        result["location"] = og("og:locality") or og("og:region")
        if not result["location"]:
            crumbs = [li.get_text(strip=True) for li in soup.select("nav li, .breadcrumb li, ol li") if li.get_text(strip=True)]
            if len(crumbs) >= 2:
                result["location"] = crumbs[-2][:100]

    # ── detect property type from title ────────────────────────────────────────
    title_lower = result["title"].lower()
    if "garsonier" in title_lower:
        result["property_type"] = "garsoniera"
    elif any(w in title_lower for w in ("casă", "casa", "vilă", "vila")):
        result["property_type"] = "casa"
    elif "teren" in title_lower:
        result["property_type"] = "teren"

    return result


@app.post("/api/properties/import-csv")
def import_properties_from_csv(req: ImportCSVRequest, client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    """Bulk-insert properties from a parsed CSV payload."""
    try:
        from components.property_manager import add_property_manual
    except ImportError:
        raise HTTPException(status_code=500, detail="Module Python negăsite (rulează API din folderul proiectului)")

    imported = 0
    errors = []
    for item in req.properties:
        try:
            add_property_manual(
                client_id=client_id,
                title=item.title,
                property_type=item.property_type,
                rooms=item.rooms,
                sqm=item.sqm,
                price=item.price,
                location=item.location,
                description=item.description,
            )
            imported += 1
        except Exception as e:
            errors.append({"title": item.title, "error": str(e)})

    return {"success": True, "imported": imported, "errors": errors}


# ──────────────────────────────────────────────
# LEADS
# ──────────────────────────────────────────────
@app.get("/api/leads")
def get_leads(
    status_filter: Optional[str] = None,
    client_id: int = Depends(get_client_id),
    db: Session = Depends(get_db),
):
    from sqlalchemy import text
    q = """
        SELECT id, name, phone, source, source_url, what_they_want,
               budget, location, score, status, lead_type, created_at
        FROM leads
        WHERE client_id = :cid
    """
    params = {"cid": client_id}
    if status_filter and status_filter != "all":
        q += " AND status = :st"
        params["st"] = status_filter
    q += " ORDER BY created_at DESC LIMIT 100"

    rows = db.execute(text(q), params).mappings().all()
    return [dict(r) for r in rows]


class LeadCreate(BaseModel):
    name: str = ""
    phone: str = ""
    what_they_want: str
    budget: int = 0
    location: str = ""
    lead_type: str = "buyer"  # buyer, renter
    source: str = "manual"    # manual, crm_import — validat mai jos
    consent_confirmed: bool = False


class LeadCSVItem(BaseModel):
    name: str = ""
    phone: str = ""
    what_they_want: str = ""
    budget: int = 0
    location: str = ""
    lead_type: str = "buyer"


class ImportLeadsCSVRequest(BaseModel):
    leads: List[LeadCSVItem]
    # Agenția confirmă că are temei legal (consimțământ/relație existentă)
    # pentru contactarea fiecărei persoane din listă.
    legal_basis_confirmed: bool = False


def _insert_lead(db, client_id: int, source: str, item) -> int:
    from sqlalchemy import text
    row = db.execute(text("""
        INSERT INTO leads (client_id, name, phone, source, source_url,
                           what_they_want, budget, location, score, status, lead_type)
        VALUES (:cid, :name, :phone, :source, '', :want, :budget, :loc, 0, 'new', :ltype)
        RETURNING id
    """), {
        "cid": client_id,
        "name": item.name or "",
        "phone": (item.phone or "").strip(),
        "source": source,
        "want": item.what_they_want or "",
        "budget": item.budget or 0,
        "loc": item.location or "",
        "ltype": item.lead_type or "buyer",
    }).scalar()
    return row


@app.post("/api/leads")
def create_lead(req: LeadCreate, client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    """Adaugă un lead manual. Necesită confirmarea temeiului legal de contact."""
    from components.lead_sources import is_contactable_source

    if not req.consent_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Confirmă că persoana și-a dat acordul / există temei legal de contact."
        )
    if not is_contactable_source(req.source):
        raise HTTPException(status_code=400, detail=f"Sursă nevalidă: {req.source}")

    lead_id = _insert_lead(db, client_id, req.source, req)
    db.commit()
    return {"success": True, "id": lead_id}


@app.post("/api/leads/import-csv")
def import_leads_csv(req: ImportLeadsCSVRequest, client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    """Import listă de lead-uri a agenției (CSV parsat în frontend)."""
    if not req.legal_basis_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Importul necesită confirmarea temeiului legal pentru lista de contacte."
        )

    imported = 0
    errors = []
    for item in req.leads:
        if not item.what_they_want and not item.phone:
            errors.append({"name": item.name, "error": "Lead gol (fără telefon și fără cerință)"})
            continue
        try:
            _insert_lead(db, client_id, "csv_import", item)
            imported += 1
        except Exception as e:
            errors.append({"name": item.name, "error": str(e)})
    db.commit()
    return {"success": True, "imported": imported, "errors": errors}


# ──────────────────────────────────────────────
# WEBHOOK META LEAD ADS (stub — se activează când există cont Ads)
# ──────────────────────────────────────────────
META_VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN", "")


@app.get("/webhooks/meta-leads")
def meta_leads_verify(request: Request):
    """Verificare webhook Meta (hub.challenge)."""
    params = request.query_params
    if (
        META_VERIFY_TOKEN
        and params.get("hub.mode") == "subscribe"
        and params.get("hub.verify_token") == META_VERIFY_TOKEN
    ):
        return PlainTextResponse(params.get("hub.challenge", ""))
    raise HTTPException(status_code=403, detail="Verify token invalid")


META_APP_SECRET = os.getenv("META_APP_SECRET", "")


@app.post("/webhooks/meta-leads")
async def meta_leads_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Primește lead-uri din formulare Meta Lead Ads (consimțământ explicit —
    persoana a completat voluntar formularul).

    Cere X-Hub-Signature-256 validă; fără META_APP_SECRET refuză tot.
    Pentru producție mai rămâne: fetch detalii lead prin Graph API cu
    page access token (payload-ul real trimite doar leadgen_id).
    """
    import hashlib
    import hmac
    import json
    from sqlalchemy import text

    raw_body = await request.body()

    if not META_APP_SECRET:
        raise HTTPException(status_code=403, detail="Webhook neconfigurat (META_APP_SECRET lipsește)")
    signature = request.headers.get("X-Hub-Signature-256", "")
    expected = "sha256=" + hmac.new(
        META_APP_SECRET.encode(), raw_body, hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(signature.encode(), expected.encode()):
        raise HTTPException(status_code=403, detail="Semnătură webhook invalidă")

    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Payload invalid")

    saved = 0
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            fields = {
                f.get("name", ""): (f.get("values") or [""])[0]
                for f in value.get("field_data", [])
            }
            if not fields:
                continue
            db.execute(text("""
                INSERT INTO leads (client_id, name, phone, source, source_url,
                                   what_they_want, budget, location, score, status, lead_type)
                VALUES (1, :name, :phone, 'meta_ads', '', :want, 0, :loc, 0, 'new', 'buyer')
            """), {
                "name": fields.get("full_name", ""),
                "phone": fields.get("phone_number", ""),
                "want": fields.get("what_are_you_looking_for", "") or fields.get("message", ""),
                "loc": fields.get("city", ""),
            })
            saved += 1
    db.commit()
    return {"success": True, "saved": saved}


# ──────────────────────────────────────────────
# UNEALTĂ MANUALĂ: comentariu Facebook sugerat
# ──────────────────────────────────────────────
class FBCommentRequest(BaseModel):
    post_text: str
    property_id: int


@app.post("/api/tools/fb-comment")
def suggest_fb_comment(req: FBCommentRequest, client_id: int = Depends(get_client_id)):
    """
    Unealtă manuală: agentul lipește textul unei postări văzute de el
    (navigare normală, nu scraping) și primește un comentariu sugerat,
    pe care îl postează manual.
    """
    try:
        from components.message_generator import generate_facebook_comment
        from components.property_manager import get_property_as_config
    except ImportError:
        raise HTTPException(status_code=500, detail="Module Python negăsite (rulează API din folderul proiectului)")

    if not req.post_text.strip():
        raise HTTPException(status_code=400, detail="Textul postării e gol")

    property_data = get_property_as_config(req.property_id, client_id)
    if not property_data:
        raise HTTPException(status_code=404, detail="Proprietate negăsită")

    comment = generate_facebook_comment(req.post_text, property_data)
    return {"success": True, "comment": comment}


# ──────────────────────────────────────────────
# MESSAGES (Aprobare)
# ──────────────────────────────────────────────
@app.get("/api/messages/pending")
def get_pending_messages(client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    from sqlalchemy import text
    rows = db.execute(text("""
        SELECT m.id AS message_id, m.message_text, m.message_type, m.sent_at,
               l.id AS lead_id, l.name, l.phone, l.what_they_want,
               l.location, l.score, l.status, l.source
        FROM messages m
        JOIN leads l ON l.id = m.lead_id
        WHERE l.client_id = :cid AND m.message_type = 'pending_approval'
        ORDER BY l.score DESC, m.sent_at DESC
    """), {"cid": client_id}).mappings().all()

    whatsapp, facebook = [], []
    for r in rows:
        item = dict(r)
        if r["phone"]:
            whatsapp.append(item)
        else:
            facebook.append(item)
    return {"whatsapp": whatsapp, "facebook": facebook}


@app.get("/api/messages/sent")
def get_sent_messages(client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    from sqlalchemy import text
    rows = db.execute(text("""
        SELECT m.id AS message_id, m.message_text, m.message_type, m.sent_at,
               l.id AS lead_id, l.name, l.phone, l.location, l.score
        FROM messages m
        JOIN leads l ON l.id = m.lead_id
        WHERE l.client_id = :cid AND m.message_type IN ('whatsapp', 'facebook_comment')
        ORDER BY m.sent_at DESC
        LIMIT 50
    """), {"cid": client_id}).mappings().all()
    return [dict(r) for r in rows]


def _get_own_message(db, message_id: int, client_id: int):
    """Mesajul, doar dacă aparține agenției. 404 altfel, ca să nu dezvăluie că există."""
    from sqlalchemy import text
    row = db.execute(text("""
        SELECT m.id, l.id AS lead_id, l.phone, l.source
        FROM messages m JOIN leads l ON l.id = m.lead_id
        WHERE m.id = :mid AND l.client_id = :cid
    """), {"mid": message_id, "cid": client_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Mesaj negăsit")
    return row


@app.post("/api/messages/{message_id}/wa-link")
def get_wa_link(message_id: int, edit: MessageEdit, client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    """
    Salvează textul aprobat/editat și returnează link wa.me cu mesajul
    precompletat. Trimiterea o face agentul manual din WhatsApp-ul lui —
    nu există trimitere automată.
    """
    from sqlalchemy import text
    from components.whatsapp_sender import build_wa_link
    from components.lead_sources import is_contactable_source

    row = _get_own_message(db, message_id, client_id)
    if not row["phone"]:
        raise HTTPException(status_code=400, detail="Lead fără telefon")

    if not is_contactable_source(row["source"]):
        raise HTTPException(
            status_code=403,
            detail=f"Lead din sursă nevalidă pentru contactare ({row['source']}). "
                   "Doar lead-urile cu consimțământ (formular/CRM/manual) pot fi contactate."
        )

    db.execute(text("UPDATE messages SET message_text=:txt WHERE id=:mid"),
               {"txt": edit.message_text, "mid": message_id})
    db.commit()

    return {
        "success": True,
        "phone": row["phone"],
        "wa_link": build_wa_link(row["phone"], edit.message_text),
    }


@app.post("/api/messages/{message_id}/mark-sent")
def mark_whatsapp_sent(message_id: int, client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    """Marchează mesajul ca trimis, DUPĂ ce agentul confirmă trimiterea manuală."""
    from sqlalchemy import text
    row = _get_own_message(db, message_id, client_id)
    db.execute(text("""
        UPDATE messages SET message_type='whatsapp', delivered=true WHERE id=:mid
    """), {"mid": message_id})
    db.execute(text("UPDATE leads SET status='contacted' WHERE id=:lid"), {"lid": row["lead_id"]})
    db.commit()
    return {"success": True}


@app.post("/api/messages/{message_id}/mark-posted")
def mark_fb_posted(message_id: int, edit: MessageEdit, client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    """Marchează comentariul Facebook ca postat manual."""
    from sqlalchemy import text
    row = _get_own_message(db, message_id, client_id)
    db.execute(text("""
        UPDATE messages SET message_type='facebook_comment', message_text=:txt, delivered=true WHERE id=:mid
    """), {"txt": edit.message_text, "mid": message_id})
    db.execute(text("UPDATE leads SET status='contacted' WHERE id=:lid"), {"lid": row["lead_id"]})
    db.commit()
    return {"success": True}


@app.delete("/api/messages/{message_id}")
def delete_message(message_id: int, client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    from sqlalchemy import text
    _get_own_message(db, message_id, client_id)
    db.execute(text("DELETE FROM messages WHERE id=:mid"), {"mid": message_id})
    db.commit()
    return {"success": True}


# ──────────────────────────────────────────────
# CAMPAIGNS
# ──────────────────────────────────────────────
@app.get("/api/campaigns")
def get_campaigns(client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    from sqlalchemy import text
    rows = db.execute(text("""
        SELECT c.id, c.status, c.campaign_type, c.leads_found, c.messages_sent,
               c.whatsapp_sent, c.interested_leads, c.started_at,
               p.title AS property_title, p.location AS property_location
        FROM campaigns c
        LEFT JOIN properties p ON p.id = c.property_id
        WHERE c.client_id = :cid
        ORDER BY c.started_at DESC
    """), {"cid": client_id}).mappings().all()
    return [dict(r) for r in rows]


class CampaignLaunch(BaseModel):
    property_id: int
    max_leads: int = 5


@app.post("/api/campaigns/launch")
def launch_campaign(req: CampaignLaunch, client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    """Lansează o campanie pentru o proprietate (apelează orchestrator existent)."""
    try:
        from agents.orchestrator import MarketingOrchestrator
        from components.property_manager import get_property_as_config
    except ImportError:
        raise HTTPException(status_code=500, detail="Module Python negăsite (rulează API din folderul proiectului)")

    property_data = get_property_as_config(req.property_id, client_id)
    if not property_data:
        raise HTTPException(status_code=404, detail="Proprietate negăsită")

    config = {"location": "timisoara", "property_data": property_data}
    o = MarketingOrchestrator(client_id=client_id, business_type="real_estate", campaign_config=config)
    results = o.run(max_leads=req.max_leads)

    return {
        "success": True,
        "prepared": results.get("sent", 0),
        "hot": len(results.get("hot_leads", [])),
        "warm": len(results.get("warm_leads", [])),
        "info": results.get("error", ""),
    }


# ──────────────────────────────────────────────
# NOTIFICATIONS
# ──────────────────────────────────────────────
@app.get("/api/notifications")
def get_notifications(client_id: int = Depends(get_client_id), db: Session = Depends(get_db)):
    from sqlalchemy import text
    rows = db.execute(text("""
        SELECT id, type, title, message, read, created_at
        FROM notifications
        WHERE client_id = :cid
        ORDER BY created_at DESC
        LIMIT 50
    """), {"cid": client_id}).mappings().all()
    return [dict(r) for r in rows]


@app.get("/")
def root():
    return {"status": "AI Marketing API online", "docs": "/docs"}
