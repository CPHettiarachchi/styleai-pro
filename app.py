# ================================================================
# StyleAI Pro — Multi-Agent Marketing System
# ================================================================

from flask import Flask, render_template, request, jsonify
import json, re, requests, smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text      import MIMEText

app = Flask(__name__)

GROQ_URL   = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"


# ── LLM HELPER ──────────────────────────────────────────────
def call_llm(api_key, system_prompt, user_prompt, max_tokens=1000):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    payload = {
        "model": GROQ_MODEL,
        "messages": [{"role":"system","content":system_prompt},
                     {"role":"user",  "content":user_prompt}],
        "temperature": 0.72,
        "max_tokens":  max_tokens,
    }
    r = requests.post(GROQ_URL, json=payload, headers=headers, timeout=40, verify=False)
    if r.status_code != 200:
        try:    msg = r.json().get("error",{}).get("message", r.text)
        except: msg = r.text
        raise RuntimeError(f"Groq error {r.status_code}: {msg}")
    try:    return r.json()["choices"][0]["message"]["content"].strip()
    except: raise RuntimeError(f"Unexpected Groq response: {r.json()}")


def parse_json(raw):
    """Strip markdown fences and parse JSON. Returns dict/list."""
    clean = re.sub(r"```[a-z]*", "", raw).strip().strip("`").strip()
    # If model wrapped in extra text before/after the JSON, extract just the JSON block
    match = re.search(r'\{[\s\S]*\}', clean)
    if match:
        clean = match.group(0)
    return json.loads(clean)


def safe_str(val):
    """Return val if it's a plain string that doesn't look like JSON."""
    if not isinstance(val, str):
        return ""
    v = val.strip()
    # If it starts with { or [ it's raw JSON leaking through — discard it
    if v.startswith("{") or v.startswith("["):
        return ""
    return v


# ── AGENT 1 — Product Analyst ────────────────────────────────
def agent_product_analyst(api_key, raw_input, brand):
    brand_ctx = f"Brand: {brand}." if brand else ""
    sys = f"""You are a product analyst for a clothing boutique. {brand_ctx}
Extract structured product details from the text.
Return ONLY valid JSON with keys:
product_name, category, key_features(list max5), target_audience,
price_range, style_keywords(list max5), season, unique_selling_point,
price_numeric(number or null), colors(list)."""
    raw = call_llm(api_key, sys, f"Product info:\n{raw_input}")
    try:    return parse_json(raw)
    except: return {"product_name":"New Product","category":"Clothing","key_features":[],
                    "target_audience":"General","price_range":"N/A","style_keywords":[],
                    "season":"All-season","unique_selling_point":"","price_numeric":None,"colors":[]}


# ── AGENT 2 — Audience Segmenter ────────────────────────────
def agent_audience_segmenter(api_key, product_data, customers):
    sys = """You are a customer segmentation specialist for a fashion boutique.
Given a product and customer list, create 2-3 segments and assign each customer to one.
Return ONLY valid JSON:
{
  "segments": [
    {
      "id": "segment_1",
      "name": "display name",
      "description": "who these customers are",
      "tone": "Casual",
      "angle": "specific hook for this segment",
      "customer_emails": ["email@example.com"]
    }
  ]
}"""
    user = f"Product:\n{json.dumps(product_data,indent=2)}\n\nCustomers:\n{json.dumps(customers,indent=2)}"
    raw = call_llm(api_key, sys, user, max_tokens=1200)
    try:    return parse_json(raw)
    except: return {"segments":[{"id":"s1","name":"All Customers","description":"General audience",
                                  "tone":"Casual","angle":"New arrival",
                                  "customer_emails":[c["email"] for c in customers]}]}


# ── AGENT 3 — Content Creator ────────────────────────────────
def agent_content_creator(api_key, product_data, tone, platform, brand):
    tone_map = {
        "Casual":       "fun, friendly, conversational — use relevant emojis where they add warmth",
        "Professional": "polished, professional, brand-focused — no emojis",
        "Luxury":       "sophisticated, aspirational, premium — no emojis, refined language only",
        "Playful":      "witty, high-energy, Gen-Z — emojis and punchy language",
    }
    plat_map = {
        "Instagram": "Instagram (max 2200 chars, strong CTA, line breaks for readability)",
        "Facebook":  "Facebook (conversational, slightly longer, encourage engagement)",
        "TikTok":    "TikTok (very short and punchy, trend-aware language, max 150 chars)",
        "WhatsApp":  "WhatsApp Business (brief, personal, direct)",
    }
    brand_line = f"Brand: {brand}." if brand else ""
    sys = f"""You are a social media marketing strategist for a clothing boutique.
{brand_line}
Tone: {tone_map.get(tone, tone_map['Casual'])}.
Platform: {plat_map.get(platform, plat_map['Instagram'])}.

IMPORTANT: Return ONLY a raw JSON object. No explanation, no markdown, no code fences.
The JSON must have exactly these string/array fields:
{{
  "product_description": "2-3 sentence website description as plain text",
  "social_caption": "platform-optimised caption as plain text",
  "hashtags": ["#tag1", "#tag2"],
  "cta": "one CTA phrase",
  "seo_title": "SEO title under 60 chars"
}}
All string values must be plain text — never nested JSON."""

    raw = call_llm(api_key, sys, f"Create content for this product:\n{json.dumps(product_data,indent=2)}")

    try:
        result = parse_json(raw)
        # Sanitise: if any text field accidentally contains raw JSON, clear it
        for key in ["product_description", "social_caption", "seo_title", "cta"]:
            result[key] = safe_str(result.get(key, ""))
        if not isinstance(result.get("hashtags"), list):
            result["hashtags"] = []
        return result
    except:
        # Last resort: try to pull individual fields out manually
        desc   = re.search(r'"product_description"\s*:\s*"([^"]+)"', raw)
        cap    = re.search(r'"social_caption"\s*:\s*"([^"]+)"', raw)
        seo    = re.search(r'"seo_title"\s*:\s*"([^"]+)"', raw)
        cta    = re.search(r'"cta"\s*:\s*"([^"]+)"', raw)
        tags   = re.findall(r'"(#\w+)"', raw)
        return {
            "product_description": desc.group(1) if desc else "",
            "social_caption":      cap.group(1)  if cap  else "",
            "seo_title":           seo.group(1)  if seo  else product_data.get("product_name",""),
            "cta":                 cta.group(1)  if cta  else "Shop now!",
            "hashtags":            tags,
        }


# ── AGENT 4 — Email Campaign Writer ─────────────────────────
def agent_email_writer(api_key, product_data, segment, brand, customer_name):
    brand_name = brand or "Our Boutique"
    sys = f"""You are an email marketing copywriter for {brand_name}.
Write a personalised promotional email.
RULES:
- Address the customer by first name
- Use the segment angle/hook as the main theme
- Never confirm stock or accept orders
- Keep it under 200 words, warm and human
- Write clean HTML body using inline styles (Gmail-safe)

Return ONLY valid JSON:
{{
  "subject": "Subject line under 60 chars",
  "preview_text": "Inbox preview under 90 chars",
  "body_html": "HTML body with inline styles"
}}"""
    user = (f"Customer: {customer_name}\n"
            f"Segment: {segment['name']} — {segment['description']}\n"
            f"Tone: {segment['tone']}\nAngle: {segment['angle']}\n"
            f"Product:\n{json.dumps(product_data,indent=2)}")
    raw = call_llm(api_key, sys, user, max_tokens=1200)
    try:    return parse_json(raw)
    except: return {"subject": f"New Arrival: {product_data.get('product_name','')}",
                    "preview_text": "Something new just landed.",
                    "body_html": f"<p>Hi {customer_name},</p><p>We have something new for you! Visit us or DM for availability.</p>"}


# ── AGENT 5 — Reply Bot ──────────────────────────────────────
def agent_reply_bot(api_key, product_data, tones, brand):
    tone = tones[0] if tones else "Casual"
    tone_map = {
        "Casual":       "warm and friendly — one or two relevant emojis",
        "Professional": "professional and courteous — no emojis",
        "Luxury":       "gracious and refined — no emojis",
        "Playful":      "upbeat and enthusiastic — a couple of emojis",
    }
    brand_line = f"You represent {brand}." if brand else ""
    sys = f"""You are a customer service rep for a clothing boutique.
{brand_line} Tone: {tone_map.get(tone, tone_map['Casual'])}.
STRICT RULES: Never confirm stock. Never accept orders. Direct to store or DM. Max 5 sentences.
Return ONLY valid JSON: {{"reply_1":"...","reply_2":"..."}}"""
    raw = call_llm(api_key, sys,
                   f"Customer enquired about:\n{json.dumps(product_data,indent=2)}\nWrite 2 safe reply variations.")
    try:    return parse_json(raw)
    except: return {"reply_1": raw,
                    "reply_2": "Thank you for your interest! Please DM us or visit the store for the latest availability."}


# ── EMAIL SENDER (Gmail SMTP) ────────────────────────────────
def send_email_gmail(sender_email, app_password, to_email, subject, body_html, brand, preview_text=""):
    brand_name = brand or "StyleAI"
    full_html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"/></head>
<body style="margin:0;padding:0;background:#f4f1ec;font-family:Georgia,serif;">
  <span style="display:none;max-height:0;overflow:hidden;">{preview_text}</span>
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f1ec;padding:28px 0;">
    <tr><td align="center">
      <table width="560" cellpadding="0" cellspacing="0"
             style="background:#fff;border-radius:10px;overflow:hidden;
                    box-shadow:0 4px 20px rgba(0,0,0,0.08);">
        <tr><td style="background:#1a1714;padding:22px 32px;text-align:center;">
          <span style="font-family:Georgia,serif;font-size:24px;font-weight:bold;
                       color:#fff;letter-spacing:2px;">{brand_name}</span>
          <div style="height:3px;background:linear-gradient(90deg,#c9a84c,#8a6520);
                      margin-top:8px;border-radius:2px;"></div>
        </td></tr>
        <tr><td style="padding:32px 32px 16px;">{body_html}</td></tr>
        <tr><td style="padding:16px 32px 24px;text-align:center;border-top:1px solid #ede8e0;">
          <p style="font-size:11px;color:#a09080;margin:0;">
            Powered by StyleAI &middot; AI Marketing System
          </p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body></html>"""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = f"{brand_name} <{sender_email}>"
    msg["To"]      = to_email
    msg.attach(MIMEText(full_html, "html"))
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s:
            s.login(sender_email, app_password)
            s.sendmail(sender_email, to_email, msg.as_string())
        return {"ok": True}
    except smtplib.SMTPAuthenticationError:
        return {"ok": False, "error": "Gmail auth failed. Check your App Password."}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ── ROUTES ───────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    data          = request.get_json()
    api_key       = (data.get("api_key") or "").strip()
    product_input = (data.get("product_input") or "").strip()
    brand         = (data.get("brand_name") or "").strip()
    platforms     = data.get("platforms", ["Instagram"])
    tones         = data.get("tones", ["Casual"])
    customers     = data.get("customers", [])
    sender_email  = (data.get("sender_email") or "").strip()
    app_password  = (data.get("app_password") or "").strip()
    send_emails   = data.get("send_emails", False)

    if not api_key:       return jsonify({"error": "Groq API key is required."}), 400
    if not product_input: return jsonify({"error": "Product details are required."}), 400

    try:
        # Agent 1
        product_data = agent_product_analyst(api_key, product_input, brand)

        # Agent 2
        segments_data = {"segments": []}
        if customers:
            segments_data = agent_audience_segmenter(api_key, product_data, customers)

        # Agent 3 — one call per platform × tone
        content_combos = []
        for platform in platforms:
            for tone in tones:
                content = agent_content_creator(api_key, product_data, tone, platform, brand)
                content["platform"] = platform
                content["tone"]     = tone
                content_combos.append(content)

        # Agent 4 — personalised email per customer
        email_results = []
        if customers:
            cust_map = {c["email"]: c for c in customers}
            for segment in segments_data.get("segments", []):
                for email_addr in segment.get("customer_emails", []):
                    cust       = cust_map.get(email_addr, {"name":"Customer","email":email_addr})
                    first_name = cust["name"].split()[0]
                    email_content = agent_email_writer(api_key, product_data, segment, brand, first_name)
                    entry = {
                        "customer_name":  cust["name"],
                        "customer_email": email_addr,
                        "segment":        segment["name"],
                        "subject":        email_content.get("subject",""),
                        "preview":        email_content.get("preview_text",""),
                        "body_html":      email_content.get("body_html",""),
                        "sent":  False, "error": None,
                    }
                    if send_emails and sender_email and app_password:
                        res = send_email_gmail(sender_email, app_password, email_addr,
                                               email_content["subject"],
                                               email_content.get("body_html",""), brand,
                                               email_content.get("preview_text",""))
                        entry["sent"]  = res["ok"]
                        entry["error"] = res.get("error")
                    email_results.append(entry)

        # Agent 5
        replies = agent_reply_bot(api_key, product_data, tones, brand)

        return jsonify({
            "success":        True,
            "product_data":   product_data,
            "segments":       segments_data.get("segments", []),
            "content_combos": content_combos,
            "email_results":  email_results,
            "reply_1":        replies.get("reply_1",""),
            "reply_2":        replies.get("reply_2",""),
        })

    except Exception as e:
        msg = str(e)
        if "401" in msg or "Unauthorized" in msg: msg = "Invalid Groq API key."
        elif "429" in msg: msg = "Rate limit hit — wait a moment and retry."
        return jsonify({"error": msg}), 500


# ── SEND CONTENT EMAIL ───────────────────────────────────────
@app.route("/send-content-email", methods=["POST"])
def send_content_email():
    """
    Send a single content block (platform+tone combo) to any email address.
    Used by the 'Send to Email' button on each content card.
    """
    data         = request.get_json()
    to_email     = (data.get("to_email") or "").strip()
    sender_email = (data.get("sender_email") or "").strip()
    app_password = (data.get("app_password") or "").strip()
    brand        = (data.get("brand_name") or "StyleAI").strip()
    platform     = data.get("platform", "")
    tone         = data.get("tone", "")
    seo_title    = data.get("seo_title", "New Arrival")
    description  = data.get("product_description", "")
    caption      = data.get("social_caption", "")
    hashtags     = data.get("hashtags", [])
    cta          = data.get("cta", "")

    if not to_email:     return jsonify({"error": "Recipient email is required."}), 400
    if not sender_email: return jsonify({"error": "Your Gmail address is required."}), 400
    if not app_password: return jsonify({"error": "Gmail App Password is required."}), 400

    hashtag_str = " ".join(hashtags)
    body_html = f"""
<h2 style="font-family:Georgia,serif;color:#1a1714;margin:0 0 6px">{seo_title}</h2>
<p style="font-size:11px;color:#a09080;margin:0 0 20px;letter-spacing:1px;text-transform:uppercase">
  {platform} &middot; {tone} Tone
</p>

<h3 style="font-size:13px;font-weight:600;color:#5a5248;margin:0 0 6px;
           text-transform:uppercase;letter-spacing:1px">Product Description</h3>
<p style="font-size:14px;color:#2c2825;line-height:1.7;margin:0 0 20px">{description}</p>

<h3 style="font-size:13px;font-weight:600;color:#5a5248;margin:0 0 6px;
           text-transform:uppercase;letter-spacing:1px">{platform} Caption</h3>
<p style="font-size:14px;color:#2c2825;line-height:1.7;margin:0 0 20px;
          background:#f9f6f1;padding:14px;border-radius:8px;border-left:3px solid #c9a84c">{caption}</p>

<h3 style="font-size:13px;font-weight:600;color:#5a5248;margin:0 0 8px;
           text-transform:uppercase;letter-spacing:1px">Hashtags</h3>
<p style="font-size:13px;color:#7090c8;line-height:1.8;margin:0 0 20px">{hashtag_str}</p>

<div style="background:#1a1714;padding:14px 20px;border-radius:8px;text-align:center;margin-top:8px">
  <span style="color:#c9a84c;font-family:Georgia,serif;font-size:16px;font-weight:bold">{cta}</span>
</div>
"""
    subject = f"{platform} Content ({tone}) — {seo_title}"
    result = send_email_gmail(sender_email, app_password, to_email,
                              subject, body_html, brand)
    if result["ok"]:
        return jsonify({"success": True, "message": f"Content sent to {to_email}"})
    else:
        return jsonify({"error": result["error"]}), 500


if __name__ == "__main__":
    app.run(debug=False, port=5000, use_reloader=False)