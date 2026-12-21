import feedparser
import re
import html
import os
from google import genai

print("====================================")
print("       DAILY TRENDS DIGEST AGENT")
print("====================================")

rss_feeds = {
    "TechCrunch": "https://techcrunch.com/feed/",
    "The Verge": "https://www.theverge.com/rss/index.xml",
    "Wired": "https://www.wired.com/feed/rss",
    "Ars Technica": "https://feeds.arstechnica.com/arstechnica/index",
    "MIT Technology Review": "https://www.technologyreview.com/feed/"
}

print("5 RSS Sources Added Successfully!")

api_key = os.environ.get("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in GitHub Secrets")

client = genai.Client(api_key=api_key)

def run_daily_agent():

    topic = "Artificial Intelligence"

    print("Searching topic:", topic)
    print("\nCOLLECTING TECHNOLOGY NEWS")

    news_items = []

    for source, url in rss_feeds.items():
        print("Reading:", source)

        try:
            feed = feedparser.parse(url)

            for article in feed.entries[:5]:
                title = article.get("title", "No title")
                link = article.get("link", "No link")

                summary = article.get("summary", "")
                summary = re.sub(r"<[^>]+>", "", summary)
                summary = html.unescape(summary)
                summary = summary[:500]

                news_items.append({
                    "source": source,
                    "title": title,
                    "summary": summary,
                    "link": link
                })

        except Exception as e:
            print("RSS Error:", source, e)

    print("Total News Collected:", len(news_items))

    if not news_items:
        print("No news collected.")
        return

    news_text = ""

    for i, article in enumerate(news_items, 1):
        news_text += (
            f"\nNews {i}\n"
            f"Source: {article['source']}\n"
            f"Title: {article['title']}\n"
            f"Description: {article['summary']}\n"
            f"Link: {article['link']}\n"
        )

    prompt = f"""
You are a professional Technology Trends Digest Agent.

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

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    print("\n===== DAILY TECH TRENDS DIGEST =====")
    print(response.text)
    print("\n===== AGENT COMPLETED =====")

run_daily_agent()
