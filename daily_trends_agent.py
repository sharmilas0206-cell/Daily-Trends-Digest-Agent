import html
import os
import re
import time
import feedparser
from google import genai
from google.genai.errors import APIError, ServerError

print("====================================")
print("       DAILY TRENDS DIGEST AGENT")
print("====================================")

rss_feeds = {
    "TechCrunch": "https://techcrunch.com/feed/",
    "The Verge": "https://www.theverge.com/rss/index.xml",
    "Wired": "https://www.wired.com/feed/rss",
    "Ars Technica": "https://feeds.arstechnica.com/arstechnica/index",
    "MIT Technology Review": "https://www.technologyreview.com/feed/",
}

print("5 RSS Sources Added Successfully!")

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY not found in GitHub Secrets")

client = genai.Client(api_key=api_key)

PRIMARY_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODELS = ["gemini-3.6-flash", "gemini-3.1-flash-lite"]


def generate_digest_with_retry(prompt: str):
    models_to_try = [PRIMARY_MODEL] + [m for m in FALLBACK_MODELS if m != PRIMARY_MODEL]
    last_error = None

    for model_name in models_to_try:
        delay = 5
        for attempt in range(1, 4):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                if response and response.text:
                    return response.text, model_name
                raise RuntimeError(f"Empty response from {model_name}")
            except ServerError as e:
                last_error = e
                code = getattr(e, "code", None)
                if code in (500, 502, 503, 504) and attempt < 3:
                    print(
                        f"[{model_name}] Server error {code}. "
                        f"Retrying in {delay}s (attempt {attempt}/3)..."
                    )
                    time.sleep(delay)
                    delay *= 2
                else:
                    print(f"[{model_name}] Exhausted retries on {code}, trying next model...")
                    break
            except APIError as e:
                last_error = e
                code = getattr(e, "code", None)
                if code == 429 and attempt < 3:
                    print(f"[{model_name}] Rate limited (429). Waiting {delay}s...")
                    time.sleep(delay)
                    delay *= 2
                else:
                    print(f"[{model_name}] APIError {code}: {e}")
                    break

    raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")


def run_daily_agent():
    topic = "Artificial Intelligence"

    print("Searching topic:", topic)
    print("\nCOLLECTING TECHNOLOGY NEWS")

    news_items = []

    for source, url in rss_feeds.items():
        print("Reading:", source)
        try:
            feed = feedparser.parse(
                url,
                agent="DailyTrendsDigestAgent/1.0 (+https://github.com)",
            )
            if getattr(feed, "bozo", False) and not feed.entries:
                print("RSS Warning/Error:", source, getattr(feed, "bozo_exception", ""))

            for article in feed.entries[:5]:
                title = article.get("title", "No title").strip()
                link = article.get("link", "No link").strip()

                raw_summary = article.get("summary") or article.get("description") or ""
                summary = re.sub(r"<[^>]+>", " ", raw_summary)
                summary = html.unescape(summary)
                summary = re.sub(r"\s+", " ", summary).strip()[:500]

                news_items.append({
                    "source": source,
                    "title": title,
                    "summary": summary,
                    "link": link,
                })
        except Exception as e:
            print("RSS Error:", source, e)

    print("Total News Collected:", len(news_items))

    if not news_items:
        print("No news collected.")
        return

    news_text = "".join(
        f"\nNews {i}\n"
        f"Source: {article['source']}\n"
        f"Title: {article['title']}\n"
        f"Description: {article['summary']}\n"
        f"Link: {article['link']}\n"
        for i, article in enumerate(news_items, 1)
    )

    prompt = f"""You are a professional Technology Trends Digest Agent.

Analyze these technology RSS news related to: {topic}
{news_text}
Create:

1. DAILY TOP 5 TECH NEWS:
Exactly five numbered points.
Explain each in simple English.
Include source name and original link.

2. BRAND CONTENT IDEAS:
Give three creative social media post ideas.

Use only supplied information.
Do not invent facts.
Keep the output professional.
"""

    digest_text, used_model = generate_digest_with_retry(prompt)

    print(f"\n===== DAILY TECH TRENDS DIGEST (model: {used_model}) =====")
    print(digest_text)
    print("\n===== AGENT COMPLETED =====")


if __name__ == "__main__":
    run_daily_agent()
