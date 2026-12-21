import asyncio, aiohttp, ssl, time
try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    CTX = True
STORE = """www.thesouledstore.com www.boat-lifestyle.com www.fabindia.com www.sleepycat.in
www.chumbak.com www.bombayshirts.com www.jaywalking.in www.beyoung.in www.rareism.com
www.thehouseofrare.com www.powerlook.in www.aachho.com www.vajor.com www.snitch.com
www.lebrown.in www.tistabene.com www.thewhozoo.com www.urbanmonkey.in www.turmsnitch.com
www.allbirds.com www.gymshark.com www.fashionnova.com www.colourpop.com www.glossier.com
www.skims.com www.kyliecosmetics.com www.stevemadden.in www.mango.com www.zara.com
www.hm.com www.uniqlo.com www.nykaafashion.com www.tatacliq.com www.myntra.com
www.lifestylestores.com www.shoppersstop.com www.joyalukkas.in www.kalyanjewellers.net
www.bluestone.com www.caratlane.com www.tanishq.co.in"""
DOMAINS = STORE.split()

async def probe(s, d):
    url=f"https://{d}/account/recover"
    data={"form_type":"recover_customer_password","utf8":"✓","email":f"probe{int(time.time())}@gmail.com"}
    try:
        async with s.post(url, data=data, allow_redirects=False, timeout=aiohttp.ClientTimeout(total=8, connect=4), ssl=CTX) as r:
            body = (await r.text(errors="ignore"))[:200]
            return d, r.status, body.replace("\n"," ")[:80]
    except Exception as e:
        return d, 0, type(e).__name__

async def main():
    async with aiohttp.ClientSession(headers={"User-Agent":"Mozilla/5.0 (Linux; Android 13) Chrome/120 Mobile Safari/537.36"}) as s:
        res = await asyncio.gather(*[probe(s,d) for d in DOMAINS])
    for d, st, b in res:
        print(f"{d:32s} {st:3d} {b}")

asyncio.run(main())
