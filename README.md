# Economic Knowledge Base

경제 지식 정리 및 매매 일지 관리를 위한 저장소입니다.

## 카테고리

- **경제 이론** (`economics/economic-theory/`) - 경제 개념, 이론, 원리 정리
- **경제 뉴스** (`economics/economic-news/`) - 경제 뉴스 분석 및 정리
- **매매 일지** (`economics/trading-journal/`) - 매매 기록 및 복기

## 사용 방법

### 글 작성
각 카테고리 폴더에 마크다운(`.md`) 파일을 작성합니다.

### 매매 일지 작성
`economics/trading-journal/` 폴더에 날짜 기반으로 파일을 생성합니다.
템플릿: `economics/trading-journal/_template.md`

### HTML 자동 생성
`main` 브랜치에 머지하면 GitHub Actions가 자동으로:
1. 모든 마크다운 파일을 HTML로 변환
2. 목차(TOC) 자동 업데이트
3. 사이드바 네비게이션(SNB) 자동 생성
4. `docs/` 폴더에 결과물 배포
