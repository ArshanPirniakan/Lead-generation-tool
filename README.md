# AI Lead Generation Tool

A Streamlit web app that finds business leads by niche and city. Enter a niche, a city, and how many leads you want, and it searches for matching businesses, scrapes their websites for contact emails, verifies each email against the domain's mail server, and returns a clean table of Company Name, Website, and Email ready to paste into Google Sheets.

## File Structure

```
.
├── lead_gen_tool.py     # Main Streamlit app
├── requirements.txt     # Python dependencies
└── README.md
```

## Setup

```bash
pip install -r requirements.txt
streamlit run lead_gen_tool.py
```

The app opens in your browser. Enter a niche, city, and number of leads, then click "Find Leads."

## How It Works

1. **Discovery** — searches DuckDuckGo for `{niche} in {city}` and filters out directory/social sites (Yelp, Facebook, LinkedIn, etc.)
2. **Extraction** — visits each business's homepage plus Contact/About pages to pull email addresses, discarding known placeholder patterns (Wix, WordPress, GoDaddy builder emails, etc.)
3. **Verification** — checks the domain's MX records and performs a live SMTP handshake to confirm the mailbox accepts mail before including it in results
4. **Output** — displays results in a table with a clickable website column, plus a CSV download button for pasting directly into Google Sheets

## Limitations

- Email verification is high-confidence, not 100% guaranteed — some mail servers block SMTP checks or use "catch-all" configurations that accept any address
- Result volume depends on how many indexed businesses exist for a given niche/city combination
- Requests are throttled to avoid rate-limiting or IP blocks, so larger lead counts take longer

## Tech Stack

- Python
- Streamlit
- Requests
- BeautifulSoup4
- Pandas
- dnspython / smtplib
