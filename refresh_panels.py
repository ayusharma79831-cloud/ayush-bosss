"""refresh_panels.py — naye Firebase panel lists scan karke blast_data.json me usable (live+devices) DBs add karta hai.

Usage:
    python3 refresh_panels.py            # sirf report (kuch change nahi)
    python3 refresh_panels.py --add      # usable DBs blast_data.json me add/update

Lists: ./lists/*.txt  (ya jo bhi .txt file me firebase URLs ho)
Note: 423 = "database has been deactivated" (owner ke console se hi revive hota hai).
      401 = rules locked.  404 = DB instance nahi mila.
"""
import asyncio, glob, json, os, re, ssl, sys, time

import aiohttp
try:
    import certifi
    SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    SSL_CTX = True

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blast_data.json")
URL_RE = re.compile(r"https://([a-z0-9\-\.]+\.(?:firebaseio\.com|firebasedatabase\.app))", re.I)
SEM = asyncio.Semaphore(120)


def online(d):
    if not isinstance(d, dict):
        return False
    if any([d.get("isOnline"), d.get("online"), d.get("connected"), d.get("status") in ("online", "active", True, 1)]):
        return True
    if "ping" in d:
        return True
    return any(k in d for k in ("sims", "deviceId", "deviceName", "model", "modelName", "action", "webhookEvent", "sendSms", "send_sms", "commands"))


def collect():
    urls = set()
    for f in glob.glob(os.path.join(os.path.dirname(DATA), "lists", "*.txt")):
        txt = open(f, encoding="utf-8", errors="ignore").read()
        for m in URL_RE.finditer(txt):
            urls.add("https://" + m.group(1).lower().rstrip("/"))
    try:
        d = json.load(open(DATA))
        for fb in d.get("firebases", []):
            urls.add(fb["url"].strip().rstrip("/"))
    except Exception:
        pass
    return sorted(urls)


async def probe(sess, u):
    r = {"url": u, "status": 0, "clients": 0, "online": 0}
    try:
        async with SEM:
            async with sess.get(u + "/clients.json?shallow=true", timeout=aiohttp.ClientTimeout(total=8, connect=3), ssl=SSL_CTX) as x:
                if x.status != 200:
                    r["status"] = x.status
                    return r
                txt = (await x.text()).strip()
        j = json.loads(txt or "null")
        r["status"] = 200
        if not isinstance(j, dict) or not j:
            return r
        r["clients"] = len(j)
        async with SEM:
            async with sess.get(u + "/clients.json?orderBy=%22%24key%22&limitToFirst=2500", timeout=aiohttp.ClientTimeout(total=20), ssl=SSL_CTX) as x:
                if x.status == 200:
                    full = json.loads((await x.text()) or "{}")
                    if isinstance(full, dict):
                        r["online"] = sum(1 for v in full.values() if online(v))
    except Exception:
        pass
    return r


async def main():
    add = "--add" in sys.argv
    urls = collect()
    print(f"scanning {len(urls)} firebase URLs (lists + blast_data)...")
    conn = aiohttp.TCPConnector(limit=200, limit_per_host=0, ssl=SSL_CTX, ttl_dns_cache=900)
    t0 = time.time()
    async with aiohttp.ClientSession(connector=conn, headers={"User-Agent": "Mozilla/5.0"}) as sess:
        res = await asyncio.gather(*[probe(sess, u) for u in urls])
    from collections import Counter
    print("HTTP status:", dict(Counter(r["status"] for r in res)), f"| {time.time()-t0:.0f}s")
    good = sorted([r for r in res if r["online"] > 0], key=lambda x: -x["online"])
    print(f"usable DBs: {len(good)} | online devices: {sum(r['online'] for r in good)}")
    for r in good[:25]:
        print(f"  {r['url'][:60]:60s} online={r['online']:5d}")
    if add and good:
        d = json.load(open(DATA))
        have = {f["url"].rstrip("/") for f in d.get("firebases", [])}
        ts = int(time.time())
        n = 0
        for i, r in enumerate(good):
            if r["url"] in have:
                continue
            d["firebases"].append({"id": f"{ts}_{i}_{abs(hash(r['url'])) % 99999}", "url": r["url"], "label": r["url"].replace("https://", "")[:24], "added_at": ts})
            n += 1
        json.dump(d, open(DATA, "w"), indent=1, ensure_ascii=False)
        print(f"added {n} new DBs -> total {len(d['firebases'])}. Restart bot to rescan.")


if __name__ == "__main__":
    asyncio.run(main())
