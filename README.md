# StyleAI Pro — Multi-Agent Marketing System

> An AI-powered marketing assistant built for clothing boutiques, powered by a 5-agent pipeline with real email delivery, customer segmentation, and multi-platform content generation.

---

## What It Does

StyleAI Pro takes a product description and runs it through 5 specialised AI agents in sequence — each one doing a distinct job and passing structured data to the next.

| Agent | Role | Output |
|---|---|---|
| 01 · Product Analyst | Reads raw product text and extracts structured intelligence | Name, category, USP, season, colours, audience |
| 02 · Audience Segmenter | Groups your customer list by interests and behaviour | 2–3 named segments with tone and angle assigned |
| 03 · Content Creator | Generates platform-specific marketing content | SEO title, description, social caption, hashtags, CTA |
| 04 · Email Campaign Writer | Writes a personalised email for each customer segment | HTML email with subject, preview text, and body |
| 05 · Customer Reply Bot | Drafts safe DM reply variations | 2 variations — never confirms stock or accepts orders |

---

## Features

- **Multi-platform content** — select Instagram, Facebook, TikTok, WhatsApp (one or many at once)
- **Multi-tone content** — Casual, Professional, Luxury, Playful (combinations supported)
- **CSV customer upload** — drag and drop a CSV file to import your customer list
- **Live email delivery** — sends personalised emails via Gmail SMTP in one run
- **Send to Email button** — send any individual content block to any email address
- **Agent pipeline visualiser** — watch each agent activate in real time
- **Sample products and brand names** — click to load, no typing needed to test
- **Inline email preview** — preview every generated email before sending
- **Copy buttons** — one click copies any output

---

## Agent Pipeline

```
Product Input
      │
      ▼
┌──────────────────────────────┐
│  Agent 01 — Product Analyst  │  Extracts: name, features, USP,
│                              │  season, colours, audience, price
└──────────────┬───────────────┘
               │ Structured JSON
               ▼
┌──────────────────────────────┐
│  Agent 02 — Segmenter        │  Groups customers into 2–3 segments
│                              │  Assigns tone + angle per segment
└──────────────┬───────────────┘
               │ Segments + customer assignments
               ▼
┌──────────────────────────────┐
│  Agent 03 — Content Creator  │  One run per platform × tone combo
│                              │  SEO title, description, caption,
│                              │  hashtags, CTA
└──────────────┬───────────────┘
               │ Content blocks
               ▼
┌──────────────────────────────┐
│  Agent 04 — Email Writer     │  Personalised HTML email per customer
│                              │  based on their segment angle
└──────────────┬───────────────┘
               │ Email content (+ optional SMTP delivery)
               ▼
┌──────────────────────────────┐
│  Agent 05 — Reply Bot        │  2 safe DM reply variations
│                              │  No stock confirmation, no order acceptance
└──────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3 + Flask |
| AI | Groq API — LLaMA 3.3 70B (free, no credit card) |
| Frontend | HTML5 + CSS3 + Vanilla JavaScript |
| Email | Gmail SMTP with App Password |
| Fonts | Sora + Lora (Google Fonts) |
| Styling | Pure CSS — no frameworks |

---

## Project Structure

```
styleai-pro/
├── app.py                    ← Flask backend — all 5 agent functions + routes
├── requirements.txt          ← Python dependencies
├── templates/
│   └── index.html            ← Full frontend UI
├── static/
│   ├── style.css             ← Styling
│   └── sample_customers.csv  ← Sample CSV for testing
└── README.md
```

---

## Setup

### 1 — Make sure Python is installed

```bash
python --version
# Python 3.8 or higher required
```

### 2 — Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/styleai-pro.git
cd styleai-pro
```

### 3 — Install dependencies

```bash
pip install flask requests
```

### 4 — Get your free Groq API key

1. Go to [console.groq.com](https://console.groq.com)
2. Sign up with Google — no credit card needed
3. Click **API Keys → Create API Key**
4. Copy the key (starts with `gsk_...`)

### 5 — Run the app

```bash
python app.py
```

### 6 — Open in browser

```
http://localhost:5000
```

Your Groq API key is entered directly in the web interface — it is never stored.

---

## Testing

Click **Load sample data** in the Customer List section to add 6 test customers instantly.

Click any of the 4 sample product cards to load a full product description.

Select platforms and tones, then click **Run Agent Pipeline**.

### Sample CSV format

If uploading your own customer list, use this format:

```
name,email,interest
Anika Perera,anika@example.com,floral dresses summer
Dilini Silva,dilini@example.com,luxury formal outfits
```

Download the included `sample_customers.csv` from the app for a ready-to-use template.

---

## Email Sending Setup (optional)

To enable real email delivery via Gmail:

1. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
2. Create an App Password for Mail
3. Toggle **Enable email sending** in the app
4. Enter your Gmail address and the App Password (not your real Gmail password)

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `ModuleNotFoundError` | Run `pip install flask requests` |
| Invalid API key error | Make sure your Groq key starts with `gsk_` |
| Rate limit hit | Wait 30 seconds and try again — Groq free tier allows 30 requests/minute |
| Port already in use | Edit last line in `app.py`: `app.run(port=5001, ...)` |
| Raw JSON appearing in output | The model occasionally returns malformed JSON — retry the generation |
| Gmail auth failed | Use an App Password, not your real Gmail password |

---

## Safety

- Agent 5 is explicitly instructed to never confirm stock availability or accept orders — preventing false promises in customer replies
- API keys are sent per-request and never logged or stored server-side
- Gmail App Passwords are used only for the current request and never persisted

---

## Built With

- No database
- No authentication system
- No paid APIs
- No JavaScript frameworks
- Under 300 lines of Python

Built as an undergraduate internship project to demonstrate practical multi-agent LLM systems applied to a real business context.

---

## License

MIT — free to use, modify, and build on.