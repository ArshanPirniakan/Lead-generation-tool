import re
import time
import random
import smtplib
import dns.resolver
import requests
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
import pandas as pd
import streamlit as st

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
}

EXCLUDED_DOMAINS = [
    "facebook.com", "yelp.com", "instagram.com", "linkedin.com", "youtube.com",
    "tripadvisor.com", "twitter.com", "x.com", "pinterest.com", "wikipedia.org",
    "yellowpages.com", "maps.google.com", "google.com", "amazon.com"
]

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

FAKE_EMAIL_PATTERNS = [
    "example.com", "sentry.io", "wixpress.com", "godaddy.com", "yourdomain",
    "domain.com", "email.com", "test.com", "placeholder", "wordpress.com", "schema.org"
]


def search_business_urls(niche, city, limit):
    query = f"{niche} in {city}"
    results = []
    seen = set()
    page = 0
    while len(results) < limit * 4 and page < 8:
        params = {"q": query, "s": str(page * 30)}
        try:
            resp = requests.post("https://html.duckduckgo.com/html/", data=params, headers=HEADERS, timeout=10)
        except requests.RequestException:
            break
        soup = BeautifulSoup(resp.text, "html.parser")
        links = soup.select("a.result__a")
        if not links:
            break
        for link in links:
            href = link.get("href")
            title = link.get_text(strip=True)
            if not href:
                continue
            domain = urlparse(href).netloc.lower()
            if not domain or any(ex in domain for ex in EXCLUDED_DOMAINS) or domain in seen:
                continue
            seen.add(domain)
            results.append({"title": title, "url": href})
        page += 1
        time.sleep(random.uniform(1, 2))
    return results


def get_page(url, timeout=8):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        if resp.status_code == 200:
            return resp.text
    except requests.RequestException:
        return None
    return None


def extract_company_name(html, fallback):
    if not html:
        return fallback
    soup = BeautifulSoup(html, "html.parser")
    if soup.title and soup.title.string:
        name = re.split(r"[-|–]", soup.title.string.strip())[0].strip()
        if name:
            return name
    return fallback


def clean_emails(found):
    return {e for e in found if not any(f in e.lower() for f in FAKE_EMAIL_PATTERNS)}


def find_emails_on_site(base_url, html):
    emails = set()
    if html:
        emails.update(clean_emails(EMAIL_REGEX.findall(html)))
    for path in ["/contact", "/contact-us", "/about", "/about-us"]:
        if emails:
            break
        page_html = get_page(urljoin(base_url, path))
        if page_html:
            emails.update(clean_emails(EMAIL_REGEX.findall(page_html)))
        time.sleep(random.uniform(0.5, 1))
    return list(emails)


def has_valid_mx(domain):
    try:
        answers = dns.resolver.resolve(domain, "MX", lifetime=5)
        return len(answers) > 0
    except Exception:
        return False


def verify_email_smtp(email):
    domain = email.split("@")[1]
    try:
        records = dns.resolver.resolve(domain, "MX", lifetime=5)
        mx_record = str(sorted(records, key=lambda r: r.preference)[0].exchange).rstrip(".")
    except Exception:
        return False
    server = None
    try:
        server = smtplib.SMTP(timeout=8)
        server.connect(mx_record)
        server.helo("verify.local")
        server.mail("verify@check.com")
        code, _ = server.rcpt(email)
        return code in (250, 251)
    except Exception:
        return has_valid_mx(domain)
    finally:
        if server:
            try:
                server.quit()
            except Exception:
                pass


def generate_leads(niche, city, num_leads, progress_callback=None):
    candidates = search_business_urls(niche, city, num_leads)
    leads = []
    for i, candidate in enumerate(candidates):
        if len(leads) >= num_leads:
            break
        if progress_callback:
            progress_callback(i + 1, len(candidates), len(leads), num_leads)
        html = get_page(candidate["url"])
        emails = find_emails_on_site(candidate["url"], html)
        valid_email = None
        for email in emails:
            if verify_email_smtp(email):
                valid_email = email
                break
        if not valid_email:
            continue
        company_name = extract_company_name(html, candidate["title"])
        leads.append({"Company Name": company_name, "Website": candidate["url"], "Email": valid_email})
        time.sleep(random.uniform(1, 2))
    return leads


def main():
    st.set_page_config(page_title="Lead Generator", layout="wide")
    st.title("AI Lead Generation Tool")

    col1, col2, col3 = st.columns(3)
    with col1:
        niche = st.text_input("Niche", placeholder="e.g. real estate agency")
    with col2:
        city = st.text_input("City", placeholder="e.g. Famagusta")
    with col3:
        num_leads = st.number_input("Number of leads", min_value=1, max_value=100, value=10, step=1)

    if st.button("Find Leads", type="primary"):
        if not niche or not city:
            st.warning("Please enter both a niche and a city.")
            return

        status = st.empty()
        progress_bar = st.progress(0)

        def update_progress(checked, total, found, target):
            progress_bar.progress(min(checked / max(total, 1), 1.0))
            status.text(f"Checked {checked}/{total} businesses — found {found}/{target} verified leads")

        with st.spinner("Searching and verifying leads..."):
            leads = generate_leads(niche, city, num_leads, update_progress)

        progress_bar.empty()
        status.empty()

        if not leads:
            st.error("No leads with verifiable emails were found. Try a broader niche or city.")
            return

        df = pd.DataFrame(leads)
        st.success(f"Found {len(df)} verified leads")
        st.dataframe(
            df,
            column_config={
                "Website": st.column_config.LinkColumn("Website", display_text=r"https?://(?:www\.)?([^/]+).*")
            },
            hide_index=True,
            use_container_width=True
        )
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("Download as CSV (paste into Google Sheets)", csv, "leads.csv", "text/csv")


if __name__ == "__main__":
    main()
