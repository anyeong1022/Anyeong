## Excel 자동 클립보드 복사 도구

폴더에 엑셀 파일(`.xlsx`, `.xls`)이 들어오면 자동으로 아래 형식 텍스트를 만들어 클립보드에 복사하는 도구입니다.

```text
2월 9일 월요일(맑음)


마산마을입구 => 전체 카메라 화각 불량 ⇒ 카메라 전체 화각 조정 및 렌즈 청소, 포커스 재설정
...
```

처리 완료된 파일은 중복 처리 방지를 위해 `processed` 폴더로 이동됩니다.

---

## 1) EXE 만들기 (Windows)

1. 이 폴더를 PC로 옮깁니다.
2. `build_exe.bat` 더블클릭
3. 완료 후 `dist\excel-auto-clipboard.exe` 생성

---

## 2) 실행 방법

### EXE 실행

```powershell
dist\excel-auto-clipboard.exe --watch-dir C:\excel_inbox --weather 맑음
```

- `--watch-dir`: 감시할 폴더
- `--weather`: 헤더의 날씨 텍스트
- `--sheet-name`: 특정 시트명(선택)

### Python으로 직접 실행

```bash
pip install -r requirements.txt
python excel_auto_clipboard.py --watch-dir ./excel_inbox --weather 맑음
```

---

## 3) 엑셀 형식

헤더 행에서 다음 컬럼(또는 유사 컬럼명)을 찾습니다.

- 발생일자
- 현장명
- 현장상황
- 조치내용

예: `현 장 명`, `현장 상황`, `조치 내용`처럼 띄어쓰기가 달라도 인식하도록 구현되어 있습니다.

---

## 4) 동작 규칙

- 감시 폴더에 **새 파일 생성** 시 자동 처리
- 실행 시 감시 폴더에 이미 파일이 있으면 **첫 번째 파일 1개**를 먼저 처리
- 처리 후 파일은 `processed` 폴더로 이동
- 클립보드 복사는 `Ctrl+C` 키 입력이 아니라 실제 OS 클립보드 데이터 갱신 방식
