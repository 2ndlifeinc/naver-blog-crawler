#!/usr/bin/env python3
"""
네이버 블로그 qjmoney 2025년 글 크롤러
- RSS 피드와 웹 크롤링을 조합하여 2025년 글 전체 수집
- 결과는 JSON과 Markdown으로 저장
"""

import requests
import json
import re
import time
import os
from datetime import datetime
from xml.etree import ElementTree
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BLOG_ID = "qjmoney"
RSS_URL = f"https://rss.blog.naver.com/{BLOG_ID}.xml"
OUTPUT_DIR = "output"
YEAR = 2025

def get_posts_from_rss():
    """RSS 피드에서 포스트 목록 가져오기"""
    print(f"[*] RSS 피드 수집 중: {RSS_URL}")
    response = requests.get(RSS_URL, timeout=30)
    response.raise_for_status()
    
    root = ElementTree.fromstring(response.content)
    posts = []
    
    for item in root.findall(".//item"):
        title = item.find("title").text or ""
        link = item.find("link").text or ""
        pub_date = item.find("pubDate").text or ""
        description = item.find("description").text or ""
        category = item.find("category")
        category_text = category.text if category is not None else ""
        
        # CDATA 제거
        title = title.replace("<![CDATA[", "").replace("]]>", "").strip()
        
        # 날짜 파싱
        try:
            dt = datetime.strptime(pub_date, "%a, %d %b %Y %H:%M:%S %z")
            year = dt.year
            date_str = dt.strftime("%Y-%m-%d")
        except:
            year = None
            date_str = pub_date
        
        # 포스트 ID 추출
        post_id_match = re.search(r'/(\d+)\?', link)
        post_id = post_id_match.group(1) if post_id_match else None
        
        posts.append({
            "title": title,
            "link": link,
            "post_id": post_id,
            "pub_date": pub_date,
            "date": date_str,
            "year": year,
            "category": category_text,
            "description": description[:500] if description else ""
        })
    
    return posts


def get_post_list_page(page=1):
    """블로그 포스트 목록 페이지 크롤링"""
    url = f"https://blog.naver.com/PostList.naver?blogId={BLOG_ID}&categoryNo=0&currentPage={page}&from=postList"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    response = requests.get(url, headers=headers, timeout=30)
    return response.text


def parse_post_ids_from_list(html):
    """포스트 목록에서 포스트 ID 추출"""
    soup = BeautifulSoup(html, "html.parser")
    post_ids = []
    
    # 다양한 패턴으로 포스트 ID 추출 시도
    patterns = [
        r'logNo=(\d+)',
        r'/qjmoney/(\d+)',
        r"'(\d{12,})'",
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, html)
        post_ids.extend(matches)
    
    return list(set(post_ids))


def get_post_content(post_id):
    """개별 포스트 내용 가져오기"""
    # 모바일 버전이 크롤링하기 더 쉬움
    url = f"https://m.blog.naver.com/{BLOG_ID}/{post_id}"
    headers = {
        "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        soup = BeautifulSoup(response.text, "html.parser")
        
        # 제목
        title_elem = soup.find("div", class_="se-title-text") or soup.find("h3", class_="se_textarea")
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # 본문
        content_elem = soup.find("div", class_="se-main-container") or soup.find("div", id="postViewArea")
        content = content_elem.get_text(separator="\n", strip=True) if content_elem else ""
        
        # 날짜
        date_elem = soup.find("span", class_="se_publishDate") or soup.find("p", class_="date")
        date = date_elem.get_text(strip=True) if date_elem else ""
        
        return {
            "title": title,
            "content": content[:5000],  # 내용 일부만
            "date": date,
            "url": url
        }
    except Exception as e:
        print(f"    [!] 포스트 {post_id} 수집 실패: {e}")
        return None


def crawl_all_2025_posts():
    """2025년 모든 포스트 크롤링"""
    print(f"\n{'='*60}")
    print(f"네이버 블로그 '{BLOG_ID}' - {YEAR}년 글 크롤러")
    print(f"{'='*60}\n")
    
    # 1. RSS에서 기본 정보 수집
    rss_posts = get_posts_from_rss()
    print(f"[+] RSS에서 {len(rss_posts)}개 포스트 발견")
    
    # 2025년 글만 필터링
    posts_2025 = [p for p in rss_posts if p.get("year") == YEAR]
    print(f"[+] {YEAR}년 글: {len(posts_2025)}개")
    
    # 2. 추가 페이지 크롤링 (RSS에 없는 글 찾기)
    print(f"\n[*] 추가 포스트 검색 중...")
    all_post_ids = set(p["post_id"] for p in posts_2025 if p.get("post_id"))
    
    for page in range(1, 20):  # 최대 20페이지까지 확인
        print(f"    페이지 {page} 확인 중...", end="")
        try:
            html = get_post_list_page(page)
            new_ids = parse_post_ids_from_list(html)
            before_count = len(all_post_ids)
            all_post_ids.update(new_ids)
            added = len(all_post_ids) - before_count
            print(f" +{added}개")
            
            if added == 0 and page > 5:
                print("    더 이상 새로운 포스트 없음, 중단")
                break
                
            time.sleep(0.5)  # 요청 간격
        except Exception as e:
            print(f" 에러: {e}")
            break
    
    print(f"\n[+] 총 {len(all_post_ids)}개 포스트 ID 발견")
    
    # 3. 각 포스트 상세 정보 수집 (필요시)
    # RSS에서 이미 가져온 정보 사용
    
    return posts_2025, list(all_post_ids)


def save_results(posts, all_ids):
    """결과 저장"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # JSON 저장
    json_path = os.path.join(OUTPUT_DIR, f"{BLOG_ID}_{YEAR}_posts.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "blog_id": BLOG_ID,
            "year": YEAR,
            "crawled_at": datetime.now().isoformat(),
            "post_count": len(posts),
            "posts": posts
        }, f, ensure_ascii=False, indent=2)
    print(f"[+] JSON 저장: {json_path}")
    
    # Markdown 저장
    md_path = os.path.join(OUTPUT_DIR, f"{BLOG_ID}_{YEAR}_posts.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# {BLOG_ID} 블로그 - {YEAR}년 글 목록\n\n")
        f.write(f"수집일시: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"총 {len(posts)}개 글\n\n")
        f.write("---\n\n")
        
        for i, post in enumerate(posts, 1):
            f.write(f"## {i}. {post['title']}\n\n")
            f.write(f"- **날짜**: {post['date']}\n")
            f.write(f"- **카테고리**: {post['category']}\n")
            f.write(f"- **링크**: {post['link']}\n")
            if post.get('description'):
                desc = post['description'][:300].replace('\n', ' ')
                f.write(f"- **요약**: {desc}...\n")
            f.write("\n---\n\n")
    
    print(f"[+] Markdown 저장: {md_path}")
    
    # 포스트 ID 목록
    ids_path = os.path.join(OUTPUT_DIR, f"{BLOG_ID}_post_ids.txt")
    with open(ids_path, "w", encoding="utf-8") as f:
        for pid in sorted(all_ids):
            f.write(f"{pid}\n")
    print(f"[+] 포스트 ID 목록: {ids_path}")


def main():
    posts, all_ids = crawl_all_2025_posts()
    save_results(posts, all_ids)
    
    print(f"\n{'='*60}")
    print(f"크롤링 완료!")
    print(f"  - {YEAR}년 글: {len(posts)}개")
    print(f"  - 전체 포스트 ID: {len(all_ids)}개")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
