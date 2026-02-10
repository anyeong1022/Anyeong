import argparse
import shutil
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import pyperclip
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

KOR_WEEKDAY = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
DEFAULT_WEATHER = "맑음"


def normalize_text(value) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def find_header_row(preview: pd.DataFrame) -> int:
    target = ["발생", "현장", "상황", "조치"]
    for i in range(min(25, len(preview))):
        row_text = " ".join(normalize_text(v) for v in preview.iloc[i].tolist())
        if all(token in row_text for token in target):
            return i
    return 4


def pick_column(columns, *keywords):
    for column in columns:
        normalized = column.replace(" ", "")
        if all(keyword in normalized for keyword in keywords):
            return column
    return None


def parse_date_kor(date_value, weather: str) -> str:
    if isinstance(date_value, (datetime, pd.Timestamp)):
        dt = pd.to_datetime(date_value)
    else:
        source = normalize_text(date_value)
        parsed = None

        if source:
            # e.g. "02월09일", "02월 09일"
            try:
                year = datetime.now().year
                cleaned = source.replace(" ", "")
                parsed = datetime.strptime(f"{year}년{cleaned}", "%Y년%m월%d일")
            except ValueError:
                parsed = pd.to_datetime(source, errors="coerce")

        dt = parsed if parsed is not None and not pd.isna(parsed) else datetime.now()

    return f"{dt.month}월 {dt.day}일 {KOR_WEEKDAY[dt.weekday()]}({weather})"


def excel_to_output_text(path: Path, weather: str, sheet_name: str | None = None) -> str:
    preview = pd.read_excel(path, header=None, sheet_name=sheet_name)
    header_row = find_header_row(preview)

    df = pd.read_excel(path, header=header_row, sheet_name=sheet_name)
    df.columns = [normalize_text(c) for c in df.columns]

    col_date = pick_column(df.columns, "발생", "일자") or pick_column(df.columns, "발생")
    col_site = pick_column(df.columns, "현장", "명") or pick_column(df.columns, "현장")
    col_status = pick_column(df.columns, "현장", "상황") or pick_column(df.columns, "상황")
    col_action = pick_column(df.columns, "조치", "내용") or pick_column(df.columns, "조치")

    if not all([col_date, col_site, col_status, col_action]):
        raise ValueError(
            "필수 컬럼(발생일자/현장명/현장상황/조치내용)을 찾지 못했습니다. "
            f"감지된 컬럼: {list(df.columns)}"
        )

    lines = []
    first_date = None

    for _, row in df.iterrows():
        site = normalize_text(row.get(col_site))
        status = normalize_text(row.get(col_status))
        action = normalize_text(row.get(col_action))
        date_value = row.get(col_date)

        if not site and not status and not action:
            continue

        if first_date is None and normalize_text(date_value):
            first_date = date_value

        lines.append(f"{site} => {status} ⇒ {action}")

    if not lines:
        raise ValueError("엑셀에 변환 가능한 데이터 행이 없습니다.")

    header = parse_date_kor(first_date, weather)
    return header + "\n\n\n" + "\n".join(lines)


def move_processed_file(source: Path, processed_dir: Path) -> Path:
    processed_dir.mkdir(parents=True, exist_ok=True)
    destination = processed_dir / source.name

    if destination.exists():
        destination = processed_dir / f"{source.stem}_{int(time.time())}{source.suffix}"

    shutil.move(str(source), destination)
    return destination


class ExcelCreatedHandler(FileSystemEventHandler):
    def __init__(self, watch_dir: Path, weather: str, sheet_name: str | None):
        self.watch_dir = watch_dir
        self.weather = weather
        self.sheet_name = sheet_name
        self.processed_dir = watch_dir / "processed"

    def process_path(self, file_path: Path):
        if not file_path.is_file() or file_path.suffix.lower() not in {".xlsx", ".xls"}:
            return

        time.sleep(1.2)

        output_text = excel_to_output_text(file_path, weather=self.weather, sheet_name=self.sheet_name)
        pyperclip.copy(output_text)
        moved = move_processed_file(file_path, self.processed_dir)

        print(f"[완료] 클립보드 복사: {file_path.name}")
        print(f"[이동] {moved}")

    def on_created(self, event):
        if event.is_directory:
            return

        file_path = Path(event.src_path)
        try:
            self.process_path(file_path)
        except Exception as exc:
            print(f"[오류] {file_path.name}: {exc}")


def process_first_existing_file(watch_dir: Path, handler: ExcelCreatedHandler):
    existing_files = sorted(
        p for p in watch_dir.iterdir() if p.is_file() and p.suffix.lower() in {".xlsx", ".xls"}
    )
    if existing_files:
        handler.process_path(existing_files[0])


def parse_args():
    parser = argparse.ArgumentParser(
        description="폴더에 들어온 엑셀 파일을 지정 포맷 텍스트로 변환해 자동 클립보드 복사합니다."
    )
    parser.add_argument("--watch-dir", default="excel_inbox", help="감시할 폴더 경로")
    parser.add_argument("--weather", default=DEFAULT_WEATHER, help="헤더 날씨 텍스트 (예: 맑음)")
    parser.add_argument("--sheet-name", default=None, help="읽을 시트명. 기본값은 첫 시트")
    return parser.parse_args()


def main():
    args = parse_args()
    watch_dir = Path(args.watch_dir).expanduser().resolve()
    watch_dir.mkdir(parents=True, exist_ok=True)

    handler = ExcelCreatedHandler(watch_dir=watch_dir, weather=args.weather, sheet_name=args.sheet_name)

    print(f"감시 시작: {watch_dir}")
    process_first_existing_file(watch_dir, handler)

    observer = Observer()
    observer.schedule(handler, str(watch_dir), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    finally:
        observer.join()


if __name__ == "__main__":
    main()
