import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

TW_TZ = timezone(timedelta(hours=8))

def fetch_latest_tw_volume(title, keyword, current_latest):
    query = urllib.parse.quote(keyword)
    url = f"https://books.com.tw{query}/cat/BKA"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"[跳過] {title} 查詢失敗: {e}")
        return current_latest

    clean_title = re.escape(title.replace("！！", "").replace("SPY×FAMILY ", ""))
    pattern = re.compile(
        rf"{clean_title}[^\n<>]{{0,18}}?[\(（\s第]?0?(\d{{1,2}})[\)）集完\s]",
        re.IGNORECASE,
    )
    found_vols = [int(m.group(1)) for m in pattern.finditer(html)]
    valid_vols = [v for v in found_vols if current_latest <= v <= current_latest + 3]
    return max(valid_vols) if valid_vols else current_latest

def main():
    with open("books.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    updated = False
    for item in data["series"]:
        if item.get("status") == "已完結":
            continue
        old_vol = item["twLatestVol"]
        new_vol = fetch_latest_tw_volume(
            item["title"], item.get("searchKeyword", item["title"]), old_vol
        )
        if new_vol > old_vol:
            print(f"[新刊發現] 《{item['title']}》台版更新：第 {old_vol} 集 -> 第 {new_vol} 集")
            item["twLatestVol"] = new_vol
            updated = True
        time.sleep(1.5)

    data["lastUpdated"] = datetime.now(TW_TZ).strftime("%Y-%m-%d")
    with open("books.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("同步完成，更新狀態：", updated)

if __name__ == "__main__":
    main()
