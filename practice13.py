from pathlib import Path
import time
import pandas as pd
import requests

BASE_URL = "https://www.scrapethissite.com/pages/ajax-javascript/"
YEARS = [2010, 2011, 2012, 2013, 2014, 2015]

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
  """依指定年份抓取 AJAX JSON 資料。"""
  params = {
      "ajax": "true",
      "year": str(year),
  }
  resp = requests.get(BASE_URL, params=params, headers=HEADERS, timeout=15)
  resp.raise_for_status()
  return resp.json()


def main() -> None:
  all_films: list[dict] = []

  for y in YEARS:
    films = fetch_films_by_year(y)
    print(f"已抓取 {y} 年：{len(films)} 筆資料")
    all_films.extend(films)
    time.sleep(0.5)

  df = pd.DataFrame(all_films)

  print("\n=== 總覽前 15 筆 ===")
  print(df.head(15).to_string(index=False))

  # 若在本機 .py 執行則存到同目錄；若在 Colab / 互動式環境則存到目前工作目錄
  try:
    output_path = Path(__file__).resolve().parent / "oscar_films.csv"
  except NameError:
    output_path = Path("oscar_films.csv")

  df.to_csv(output_path, index=False, encoding="utf-8-sig")
  print(f"\n共 {len(df)} 筆資料已儲存至：{output_path}")


if __name__ == "__main__":
  main()