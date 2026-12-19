"""
Verifică izolarea între agenții, webhook-ul, protecția SSRF și login-ul.

    createdb ai_marketing_test
    DATABASE_URL=postgresql://localhost/ai_marketing_test python test_security.py
"""
import hashlib
import hmac
import json
import os
from unittest.mock import patch

if not os.environ.get("DATABASE_URL", "").endswith("_test"):
    raise SystemExit("DATABASE_URL trebuie să indice o bază de test (nume terminat în _test)")
os.environ["JWT_SECRET"] = "test-only-secret-" * 3
os.environ["META_APP_SECRET"] = ""

import requests
from fastapi.testclient import TestClient

import fastapi_app as api
from database.connection import Base, engine
from database.models import Campaign, Client, Lead, Message, Notification, Property

Base.metadata.drop_all(engine)
api.Base.metadata.drop_all(engine)
Base.metadata.create_all(engine)
api.Base.metadata.create_all(engine)

db = api.SessionLocal()
ids = {}
for key in ("a", "b"):
    agency = Client(name=f"Agency {key}", business_type="real_estate")
    db.add(agency)
    db.flush()
    lead = Lead(client_id=agency.id, name=key, phone="0700000001", source="manual", status="contacted")
    prop = Property(client_id=agency.id, title=f"Property {key}", price=1)
    db.add_all([lead, prop])
    db.flush()
    message = Message(lead_id=lead.id, message_text="hi", message_type="pending_approval")
    sent = Message(lead_id=lead.id, message_text="sent", message_type="whatsapp")
    db.add_all([message, sent, Campaign(client_id=agency.id, property_id=prop.id),
                Notification(client_id=agency.id, type="t", title=key, message="m")])
    user = api.User(email=f"{key}@example.com", password_hash="x", role="agent", client_id=agency.id)
    db.add(user)
    db.flush()
    ids[key] = {"user": user.id, "message": message.id, "property": prop.id}
orphan = api.User(email="none@example.com", password_hash="x", role="agent")
db.add(orphan)
db.commit()

http = TestClient(api.app)


def auth(user_id):
    return {"Authorization": f"Bearer {api.create_token({'sub': str(user_id)})}"}


a, foreign = auth(ids["a"]["user"]), ids["b"]

# Fiecare agenție își vede doar propriile date
for path in ("properties", "leads", "messages/sent", "campaigns", "notifications"):
    assert len(http.get(f"/api/{path}", headers=a).json()) == 1, path
pending = http.get("/api/messages/pending", headers=a).json()
assert [m["message_id"] for m in pending["whatsapp"]] == [ids["a"]["message"]]
stats = http.get("/api/stats", headers=a).json()
assert (stats["total_leads"], stats["total_messages"], stats["active_properties"], stats["active_campaigns"]) == (1, 2, 1, 1)

# Obiectele altei agenții par inexistente
mid, body = foreign["message"], {"message_text": "x"}
assert http.post(f"/api/messages/{mid}/wa-link", headers=a, json=body).status_code == 404
assert http.post(f"/api/messages/{mid}/mark-sent", headers=a).status_code == 404
assert http.post(f"/api/messages/{mid}/mark-posted", headers=a, json=body).status_code == 404
assert http.delete(f"/api/messages/{mid}", headers=a).status_code == 404
assert http.post("/api/campaigns/launch", headers=a, json={"property_id": foreign["property"]}).status_code == 404
assert http.post("/api/tools/fb-comment", headers=a,
                 json={"property_id": foreign["property"], "post_text": "x"}).status_code == 404
assert http.post(f"/api/messages/{ids['a']['message']}/wa-link", headers=a, json=body).status_code == 200

# Fără token sau fără agenție: acces refuzat
assert http.get("/api/leads").status_code == 401
assert http.get("/api/leads", headers=auth(orphan.id)).status_code == 403

# Webhook: refuză fără secret sau cu semnătură greșită
payload = json.dumps({"entry": []}).encode()
assert http.post("/webhooks/meta-leads", content=payload).status_code == 403
with patch.object(api, "META_APP_SECRET", "s"):
    good = "sha256=" + hmac.new(b"s", payload, hashlib.sha256).hexdigest()
    assert http.post("/webhooks/meta-leads", content=payload).status_code == 403
    assert http.post("/webhooks/meta-leads", content=payload,
                     headers={"X-Hub-Signature-256": good}).status_code == 200


# SSRF: doar site-urile permise, inclusiv după redirect
def fake_response(status, location=None, text=""):
    response = requests.Response()
    response.status_code = status
    response._content = text.encode()
    if location:
        response.headers["location"] = location
    return response


def import_link(url):
    return http.post("/api/properties/import-link", headers=a, json={"url": url}).status_code


with patch("requests.get") as get:
    for url in ("http://127.0.0.1:5432/", "https://169.254.169.254/", "http://www.storia.ro/x",
                "https://storia.ro.evil.com/", "https://evil.com/?storia.ro", "https://evilstoria.ro/",
                "https://storia.ro@evil.com/", "https://www.storia.ro:8443/", "https://[bad", "file:///etc/passwd"):
        assert import_link(url) == 400, url
    assert not get.called
    get.return_value = fake_response(302, "http://127.0.0.1/admin")
    assert import_link("https://www.olx.ro/x") == 400
    assert get.call_count == 1
    get.side_effect = [fake_response(301, "https://www.storia.ro/y"), fake_response(200, text="<h1>Apartament</h1>")]
    assert import_link("https://www.olx.ro/x") == 200

db.close()
print("OK")
