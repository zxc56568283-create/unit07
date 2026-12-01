import time
import pandas as pd
import requests

BASE_URL = "https://www.scrapethissite.com/pages/ajax-javascript/"
YEARS = [2015, 2014, 2013, 2012, 2011, 2010]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "X-Requested-With": "XMLHttpRequest",
    "Referer": BASE_URL,
}


def fetch_films_by_year(year: int) -> list[dict]:
  """依指定年份抓取 AJAX JSON 資料並附上年份欄位。"""
  params = {
      "ajax": "true",
      "year": str(year),
  }
  resp = requests.get(BASE_URL, params=params, headers=HEADERS, timeout=15)
  resp.raise_for_status()

  data = resp.json()
  for row in data:
    row["query_year"] = year
  return data


def main() -> None:
  all_films: list[dict] = []

  for y in YEARS:
    films = fetch_films_by_year(y)
    print(f"已抓取 {y} 年：{len(films)} 筆資料")
    all_films.extend(films)
    time.sleep(0.5)  # 適度間隔，避免頻繁請求

  df = pd.DataFrame(all_films)

  # 調整欄位順序（若存在）
  preferred_cols = [
      "query_year",
      "year",
      "title",
      "nominations",
      "awards",
      "best_picture",
  ]
  cols = [c for c in preferred_cols if c in df.columns] + [
      c for c in df.columns if c not in preferred_cols
  ]
  df = df[cols]

  print("\n=== 總覽前 15 筆 ===")
  print(df.head(15).to_string(index=False))

  output_csv = "oscar_winning_films.csv"
  df.to_csv(output_csv, index=False, encoding="utf-8-sig")
  print(f"\n共 {len(df)} 筆資料已儲存至 {output_csv}")


if __name__ == "__main__":
  main()