# AI Marketing Agent

Lead qualification and outreach assistant for real estate agencies. It scores incoming leads against a property with Claude, drafts a personalised WhatsApp message for each one, and leaves the final decision to a human agent.

> **Status:** portfolio demo / proof of concept, not a production system. See [Known limitations](#known-limitations). The UI is in Romanian.
>
> **View only.** The code is public so it can be read and evaluated, not reused. See [License](#license).

![Message approval screen](docs/aprobare.png)

## How it works

1. **Properties** are added manually, from CSV, or from a listing link.
2. **Leads** are added manually, from CSV, or through a Meta Lead Ads webhook. Manual and CSV entry require confirming a legal basis for contact.
3. **Launching a campaign** sends new leads to Claude, which returns a 0–100 score and a tailored message.
4. **The agent reviews and edits** each message, then opens a prefilled `wa.me` link and sends it from their own WhatsApp.

## Design decisions

- **Human in the loop.** Nothing is sent automatically. Unofficial WhatsApp automation breaks the platform's terms and can get an agency's number banned.
- **Consent enforced in the backend.** The API refuses to create a WhatsApp link for a lead whose source is not on the allowed list (`components/lead_sources.py`).
- **Data retention.** Leads that were never contacted are deleted after a configurable period (90 days by default). This runs when the API starts.
- **Tenant isolation.** Every data endpoint filters by the signed-in user's agency. Another agency's records return 404.
- **Signed webhooks.** Meta payloads need a valid `X-Hub-Signature-256`. Without `META_APP_SECRET` the webhook refuses everything.
- **Restricted link import.** Only HTTPS links from three listing sites are fetched, and every redirect is checked again, to prevent SSRF.

## Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 14, React 18, Tailwind CSS |
| API | FastAPI, SQLAlchemy, JWT auth |
| Database | PostgreSQL |
| AI | Anthropic Claude API |
| Earlier interfaces | Streamlit dashboard (`dashboard.py`), terminal menu (`main.py`) |

## Run it locally

Requires Python 3.11+, Node.js 18.17+ and PostgreSQL.

```bash
createdb ai_marketing_agent
cp .env.example .env        # fill in DATABASE_URL, JWT_SECRET, ADMIN_EMAIL, ADMIN_PASSWORD

python3.11 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python seed_demo.py         # fictional data, only runs on an empty database
uvicorn fastapi_app:app --reload --port 8000
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000 and sign in with the admin account from `.env`. API docs are at http://localhost:8000/docs.

You can browse the demo data without an Anthropic key. Launching a campaign and the comment suggestion tool need `ANTHROPIC_API_KEY`.

Run the security checks against a throwaway database:

```bash
createdb ai_marketing_test
DATABASE_URL=postgresql://localhost/ai_marketing_test python test_security.py
```

## Project structure

```
fastapi_app.py       REST API, auth, webhook, retention
agents/              campaign orchestration
components/          Claude calls, lead sources, properties, wa.me links
prompts/             prompt templates per business type
database/            SQLAlchemy models
frontend/            Next.js dashboard
seed_demo.py         fictional demo data
test_security.py     tenant isolation, webhook and SSRF checks
```

## Known limitations

- Webhook leads are always assigned to the first agency.
- User roles are stored, but the API does not give them different permissions yet. The Streamlit dashboard is admin-only and shows all agencies.
- Reply analysis and follow-up generation are written but not connected to the flow.
- The Meta webhook reads the fields in the payload; it does not fetch lead details from the Graph API.
- Prompts exist for salons and e-commerce, but the API only launches real estate campaigns.
- Automated tests cover security rules only (`test_security.py`).

## Screenshots

![Dashboard](docs/dashboard.png)
![Leads](docs/leads.png)

## License

All rights reserved. You may read the code to evaluate my work; any other use needs written permission. See [LICENSE](LICENSE).
