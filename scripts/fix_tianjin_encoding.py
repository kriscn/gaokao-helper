"""Fix Tianjin gov report encoding by re-fetching with forced UTF-8 decoding."""
import sys, os, json, re, requests, time, random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
REPORTS_FILE = os.path.join(DATA_DIR, "gov_reports.json")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
REQUEST_DELAY = (3, 7)

# Tianjin URLs from crawl_gov_reports_fulltext.py
TIANJIN_URLS = {
    2024: "http://news.enorth.com.cn/system/2024/01/29/055169474.shtml",
    2025: "https://www.tj.gov.cn/zwgk/zfgzbg/202501/t20250120_6838884.html",
    2026: "https://www.tj.gov.cn/sy/tjxw/202602/t20260203_7237921.html",
}


def extract_text(html):
    """Extract text from HTML."""
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
    texts = []
    for tag in ('p', 'span', 'div', 'article', 'section'):
        for m in re.finditer(rf'<{tag}[^>]*>(.*?)</{tag}>', html, re.DOTALL | re.IGNORECASE):
            t = re.sub(r'<[^>]+>', '', m.group(1)).strip()
            if t and len(t) > 10:
                texts.append(t)
    seen = set()
    unique = []
    for t in texts:
        key = t[:80]
        if key not in seen:
            seen.add(key)
            unique.append(t)
    full = '\n'.join(unique)
    full = re.sub(r'\s*\n\s*', '\n', full).strip()
    return full


def fetch_tianjin(year, url):
    """Fetch Tianjin report with correct encoding detection."""
    print(f"  Fetching {year}...", end=" ")
    try:
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
        r.raise_for_status()
        # Force correct encoding based on source
        if "enorth" in url:
            r.encoding = "gbk"  # 北方网用GBK
        else:
            r.encoding = "utf-8"  # 天津政务网用UTF-8
        html = r.text
        text = extract_text(html)
        if len(text) < 500:
            print(f"SHORT ({len(text)} chars)")
            return None
        print(f"OK ({len(text)} chars)")
        return text
    except Exception as e:
        print(f"FAIL: {e}")
        return None


def main():
    print("=" * 50)
    print("Tianjin Gov Report Encoder Fix")
    print("=" * 50)

    with open(REPORTS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    fixed = 0
    for entry in data:
        if "天津" not in entry.get("province", ""):
            continue
        year = entry.get("year")
        url = TIANJIN_URLS.get(year)
        if not url:
            print(f"  {year}: no URL configured, skipping")
            continue

        text = fetch_tianjin(year, url)
        if text:
            entry["full_text"] = text
            entry["text_length"] = len(text)
            entry["url"] = url
            entry["crawled_at"] = __import__("datetime").datetime.now().isoformat()
            fixed += 1
            time.sleep(random.uniform(*REQUEST_DELAY))

    with open(REPORTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"\nDone! Fixed {fixed} Tianjin entries.")
    print(f"Total entries in file: {len(data)}")


if __name__ == "__main__":
    main()
