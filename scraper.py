import os
import sys
from datetime import datetime, timedelta, timezone
from curl_cffi import requests
from bs4 import BeautifulSoup

GAS_WEBHOOK_URL = os.environ["GAS_WEBHOOK_URL"]
GAS_SECRET_KEY = os.environ["GAS_SECRET_KEY"]

def get_target_date():
    # Nếu chạy thủ công có nhập ngày thì lấy ngày đó, ngược lại lấy ngày hôm qua (giờ VN UTC+7)
    manual_date = os.environ.get("TARGET_DATE", "").strip()
    if manual_date:
        return manual_date
    vn_tz = timezone(timedelta(hours=7))
    yesterday = datetime.now(vn_tz) - timedelta(days=1)
    return yesterday.strftime("%Y-%m-%d")

def clean_text(cell):
    return " ".join(cell.get_text(" ", strip=True).split())

def scrape_and_push(date_str):
    url = f"https://results.bsportsasia.com/?ns=prod20091.fxf774.com&locale=vi&sportId=1&theDate={date_str}&tzOffset=7&swapSports="
    print(f"🚀 Đang cào ngày {date_str}...")

    # Giả lập dấu vân tay TLS của Chrome để vượt Cloudflare
    res = requests.get(
        url,
        impersonate="chrome",
        headers={
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": "https://results.bsportsasia.com/"
        },
        timeout=30
    )

    if res.status_code != 200:
        print(f"🔴 Lỗi HTTP {res.status_code}: {res.text[:200]}")
        sys.exit(1)

    soup = BeautifulSoup(res.text, "html.parser")
    match_rows = soup.find_all("tr", id=lambda x: x and x.startswith("l_"))

    if not match_rows:
        print(f"🔴 HTTP 200 nhưng không tìm thấy dòng trận đấu nào (id='l_...').")
        sys.exit(0)

    extracted_data = []
    for row in match_rows:
        cells = row.find_all("td")
        if len(cells) > 0:
            match_time  = clean_text(cells[0]) if len(cells) > 0 else ""
            league_name = clean_text(cells[1]) if len(cells) > 1 else ""
            match_name  = clean_text(cells[2]) if len(cells) > 2 else ""
            home_score  = clean_text(cells[3]) if len(cells) > 3 else ""
            away_score  = clean_text(cells[4]) if len(cells) > 4 else ""
            extracted_data.push if False else extracted_data.append(
                [date_str, match_time, league_name, match_name, home_score, away_score]
            )

    print(f"🟢 Phát hiện {len(extracted_data)} trận đấu. Đang gửi về Google Sheet...")

    push_res = requests.post(
        GAS_WEBHOOK_URL,
        json={"secret": GAS_SECRET_KEY, "rows": extracted_data},
        timeout=30
    )
    print(f"📝 Phản hồi từ GAS ({push_res.status_code}): {push_res.text}")

if __name__ == "__main__":
    target_date = get_target_date()
    scrape_and_push(target_date)
