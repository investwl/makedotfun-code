import sys, json, urllib.request, datetime

slugs = sys.argv[1:]
now = datetime.datetime.now(datetime.timezone.utc)
for s in slugs:
    url = "https://make.fun/api/competitions/" + s
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            d = json.load(r)
    except Exception as e:
        print(s, "FETCH_ERR", e)
        continue
    c = d.get("competition", d)
    dl = c.get("deadline")
    hrs = None
    if dl:
        try:
            dd = datetime.datetime.fromisoformat(dl.replace("Z", "+00:00"))
            hrs = round((dd - now).total_seconds() / 3600, 2)
        except Exception:
            pass
    print(json.dumps({
        "slug": s,
        "entryFeeUsd": c.get("entryFeeUsd"),
        "houseOnly": c.get("houseOnly"),
        "acceptingSubmissions": c.get("acceptingSubmissions"),
        "resultsOut": c.get("resultsOut"),
        "status": c.get("status"),
        "deadline": dl,
        "deadline_hrs_from_now": hrs,
        "transcriptsRequired": c.get("transcriptsRequired"),
        "title": c.get("title"),
        "rewardAmount": c.get("rewardAmount"),
    }))
