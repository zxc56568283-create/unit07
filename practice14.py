from datetime import datetime
from pathlib import Path
import sqlite3
import time
import pandas as pd
import requests

YOUBIKE_URL = "https://tcgbusfs.blob.core.windows.net/dotapp/youbike/v2/youbike_immediate.json"
DB_NAME = "youbike.db"
TABLE_NAME = "snapshots"

INTERVAL_SECONDS = 30
DURATION_SECONDS = 180  # 3 分鐘

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
}


def get_db_path() -> Path:
  try:
    return Path(__file__).resolve().parent / DB_NAME
  except NameError:
    return Path(DB_NAME)


def fetch_youbike_data() -> list[dict]:
  """向臺北市 YouBike 2.0 JSON API 取得即時站點資料。"""
  resp = requests.get(YOUBIKE_URL, headers=HEADERS, timeout=15)
  resp.raise_for_status()
  data = resp.json()

  fetched_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  for item in data:
    item["fetched_at"] = fetched_at
  return data


def save_to_sqlite(rows: list[dict], db_path: Path, table_name: str) -> int:
  """將單次抓取的站點資料寫入 SQLite 資料表。"""
  if not rows:
    return 0

  df = pd.DataFrame(rows)

  # 若有巢狀 dict/list 欄位，轉成 JSON 字串避免 SQLite 綁定失敗
  for col in df.columns:
    if df[col].apply(lambda v: isinstance(v, (dict, list))).any():
      df[col] = df[col].astype(str)

  with sqlite3.connect(db_path) as conn:
    df.to_sql(table_name, conn, if_exists="append", index=False)

  return len(df)


def main() -> None:
  db_path = get_db_path()
  start_time = time.monotonic()
  end_time = start_time + DURATION_SECONDS

  round_num = 0
  total_inserted = 0

  print(f"開始抓取 YouBike 2.0 即時資料 -> {db_path} ({TABLE_NAME})")
  print(f"規則：每 {INTERVAL_SECONDS} 秒抓一次，共執行 {DURATION_SECONDS} 秒（3 分鐘）\n")

  while True:
    now = time.monotonic()
    if now >= end_time:
      break

    round_num += 1
    loop_start = time.monotonic()

    try:
      rows = fetch_youbike_data()
      inserted = save_to_sqlite(rows, db_path, TABLE_NAME)
      total_inserted += inserted
      print(f"[第 {round_num} 次] 時間：{datetime.now().strftime('%H:%M:%S')}｜寫入 {inserted} 筆（累計 {total_inserted} 筆）")
    except Exception as exc:
      print(f"[第 {round_num} 次] 抓取或寫入失敗：{exc}")

    # 計算距離下次或結束時間還剩多久
    remaining_total = end_time - time.monotonic()
    if remaining_total <= 0:
      break

    elapsed_in_round = time.monotonic() - loop_start
    sleep_time = min(max(0.0, INTERVAL_SECONDS - elapsed_in_round), remaining_total)
    if sleep_time > 0:
      time.sleep(sleep_time)

  print(f"\n完成！共執行 {round_num} 次，總計寫入 {total_inserted} 筆資料至 {db_path} 的 `{TABLE_NAME}` 資料表。")

  # 驗證寫入結果
  with sqlite3.connect(db_path) as conn:
    count = conn.execute(f"SELECT COUNT(*) FROM {TABLE_NAME}").fetchone()[0]
    preview = pd.read_sql_query(f"SELECT * FROM {TABLE_NAME} LIMIT 5", conn)
  print(f"目前資料表 `{TABLE_NAME}` 總筆數：{count}")
  print("\n=== 資料表前 5 筆預覽 ===")
  print(preview.to_string(index=False))


if __name__ == "__main__":
  main()