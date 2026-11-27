# data/ — Vision Brightness Calibration 확인용 이미지 (로컬 전용)

## 이 Tool이 쓰는 데이터
폴더 구조 규칙은 없다. 비전 카메라 이미지 1장을 열기 대화상자로 고른다.
- 형식: `*.png, *.jpg, *.jpeg, *.bmp, *.tif, *.tiff` (Pillow로 열어 RGB로 바꾼 뒤 분석).
- 확인용 이미지를 이 폴더에 모아 두면 된다.

## 보관 규칙 (2026-11-26 결정)
- 이 폴더의 데이터는 **로컬 전용**이다. git에 커밋하지 않는다. `.gitignore`가 `/data/*`를 무시하고 이 `README.md`만 추적한다.
  측정 파일에는 장비·고객 정보가 들어 있을 수 있다. 공유가 필요하면 git 대신 사내 자료실을 쓴다.
- worktree(`Pass\worktrees\<번호>__<브랜치>`)에는 `data/`가 없다(README만 있음).
  worktree에서 확인할 때는 열기 대화상자로 main 체크아웃(`Pass\repos\Vision_Brightness_Calibration\data`)의 이미지를 고른다.
