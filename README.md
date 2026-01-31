# 네이버 블로그 크롤러 - qjmoney 2025년 글

네이버 블로그 `qjmoney`의 2025년 글을 수집하는 크롤러입니다.

## 기능

- RSS 피드 기반 포스트 목록 수집
- 웹 페이지 크롤링으로 추가 포스트 탐색
- JSON/Markdown 형식으로 결과 저장

## 설치

```bash
pip install -r requirements.txt
```

## 사용법

```bash
python crawler.py
```

## 출력

`output/` 폴더에 결과 저장:
- `qjmoney_2025_posts.json` - 전체 데이터 (JSON)
- `qjmoney_2025_posts.md` - 목록 (Markdown)
- `qjmoney_post_ids.txt` - 포스트 ID 목록

## 구조

```
.
├── crawler.py          # 메인 크롤러
├── requirements.txt    # 의존성
├── README.md
└── output/            # 결과 출력 (git 무시)
```

## 주의사항

- 네이버 서버에 부담을 주지 않도록 요청 간 0.5초 딜레이 적용
- 개인 용도로만 사용 권장
