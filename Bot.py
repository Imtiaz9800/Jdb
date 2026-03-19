import requests
from bs4 import BeautifulSoup
from pyrogram import Client, filters
import asyncio

# ================= CONFIG =================
BOT_TOKEN = "8130891018:AAEBGnnO7WaD9wKRrzrBhIHBQg9AF91OMNs"
API_ID = 21489763
API_HASH = "308f5362db7844a59272c33634e9e792"

CHANNEL_ID = -1001234567890

BASE_URL = "https://javdatabase.com"

# INSFORGE CONFIG
INSFORGE_URL = "https://fhyi5fn7.ap-southeast.insforge.app/rest/v1/movies"

INSFORGE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3OC0xMjM0LTU2NzgtOTBhYi1jZGVmMTIzNDU2NzgiLCJlbWFpbCI6ImFub25AaW5zZm9yZ2UuY29tIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzM5MzMxMjd9.GM6BqFZqG05U9ePy2eErKkVHvRoK_ZTr1RQ1-YDyo3w"

HEADERS_INSFORGE = {
    "apikey": INSFORGE_KEY,
    "Authorization": f"Bearer {INSFORGE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=minimal"
}

# ==========================================


# -------- SCRAPER --------
def get_soup(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    res = requests.get(url, headers=headers)
    res.raise_for_status()
    return BeautifulSoup(res.text, "html.parser")


def search_jav(query):
    url = f"{BASE_URL}/search?q={query}"
    soup = get_soup(url)

    results = []

    items = soup.select(".grid-item")

    for item in items[:5]:
        title_el = item.select_one(".title")
        link_el = item.select_one("a")

        if not title_el or not link_el:
            continue

        results.append({
            "title": title_el.text.strip(),
            "url": BASE_URL + link_el["href"]
        })

    return results


def get_metadata(url):
    soup = get_soup(url)

    def safe(sel):
        el = soup.select_one(sel)
        return el.text.strip() if el else None

    data = {
        "title": safe("h1"),
        "release_date": safe(".release-date"),
        "studio": safe(".studio"),
        "runtime": safe(".runtime"),
        "cover": None,
        "source_url": url
    }

    img = soup.select_one("img")
    if img:
        data["cover"] = img.get("src")

    return data


# -------- INSFORGE UPLOAD --------
def upload_to_insforge(data):
    try:
        res = requests.post(
            INSFORGE_URL,
            headers=HEADERS_INSFORGE,
            json=data
        )

        if res.status_code in [200, 201, 204]:
            print("✅ Uploaded to Insforge")
            return True
        else:
            print("❌ Upload failed:", res.text)
            return False

    except Exception as e:
        print("Upload error:", e)
        return False


# -------- TELEGRAM BOT --------
app = Client(
    "javbot",
    bot_token=BOT_TOKEN,
    api_id=API_ID,
    api_hash=API_HASH
)


@app.on_message(filters.command("search"))
async def search_handler(client, message):
    if len(message.text.split()) < 2:
        return await message.reply("Usage: /search SSIS-123")

    query = message.text.split(" ", 1)[1]

    await message.reply("🔍 Searching...")

    results = search_jav(query)

    if not results:
        return await message.reply("❌ No results found")

    for r in results:
        data = get_metadata(r["url"])

        # Upload to Insforge
        upload_to_insforge(data)

        caption = f"""
🎬 <b>{data.get('title')}</b>

📅 {data.get('release_date')}
🏢 {data.get('studio')}
⏱ {data.get('runtime')}

🔗 <a href="{data.get('source_url')}">View Source</a>
"""

        try:
            if data.get("cover"):
                await client.send_photo(
                    chat_id=CHANNEL_ID,
                    photo=data["cover"],
                    caption=caption
                )
            else:
                await client.send_message(
                    chat_id=CHANNEL_ID,
                    text=caption
                )

        except Exception as e:
            print("Telegram error:", e)

        await asyncio.sleep(2)

    await message.reply("✅ Done! Uploaded to channel + Insforge")


app.run()
