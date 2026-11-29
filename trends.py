"""Free trend ideas: YouTube search suggestions + Google Trends daily RSS. No API keys."""
import json, re, urllib.parse, urllib.request, xml.etree.ElementTree as ET

def _get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read().decode("utf-8", "ignore")

def yt_suggest(seed):
    u = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&q=" + urllib.parse.quote(seed)
    try: return json.loads(_get(u))[1]
    except Exception: return []

def google_trends(geo="US"):
    try:
        root = ET.fromstring(_get(f"https://trends.google.com/trending/rss?geo={geo}"))
        return [i.findtext("title") for i in root.iter("item")][:15]
    except Exception: return []

def ideas():
    seeds = ["story time roblox", "what if story", "in this world", "roblox story shorts", "animated story shorts"]
    out = {"yt": [s for q in seeds for s in yt_suggest(q)][:25], "trends": google_trends("US") + google_trends("IN")}
    return out

if __name__ == "__main__":
    print(json.dumps(ideas(), indent=1))
