# -*- coding: utf-8 -*-
"""
Tự động quét & chấm điểm SEO cơ bản cho bài viết WordPress (0-100 điểm).
Lưu kết quả vào wp_seo_audit_cache.json theo (post_type_id, modified) để:
- Bài nào đã quét rồi (và chưa sửa trên WP) sẽ hiển thị ngay từ cache, KHÔNG quét lại.
- Không tốn API AI cho bước chấm điểm & lọc bài yếu.
"""
import html
import json
import os
import re
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIT_CACHE_FILE = os.path.join(BASE_DIR, "wp_seo_audit_cache.json")


def load_audit_cache() -> dict:
    if os.path.exists(AUDIT_CACHE_FILE):
        try:
            with open(AUDIT_CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def save_audit_cache(cache: dict) -> None:
    try:
        tmp_path = f"{AUDIT_CACHE_FILE}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, AUDIT_CACHE_FILE)
    except Exception:
        pass


def score_wp_post_html(title: str, content_html: str) -> dict:
    """Chấm điểm SEO 0-100 dựa trên số từ, heading, ảnh/alt, internal link và trình bày."""
    clean_title = html.unescape(re.sub(r"<[^>]+>", "", title or "")).strip()
    soup = BeautifulSoup(content_html or "", "html.parser")

    text = soup.get_text(" ", strip=True)
    words = [w for w in re.split(r"\s+", text) if w]
    word_count = len(words)

    h2_count = len(soup.find_all("h2"))
    h3_count = len(soup.find_all("h3"))

    imgs = soup.find_all("img")
    img_count = len(imgs)
    missing_alt = sum(1 for img in imgs if not (img.get("alt") or "").strip())

    links = soup.find_all("a", href=True)
    internal_links = sum(
        1 for a in links
        if "hwood.vn" in (a.get("href") or "").lower() or (a.get("href") or "").startswith("/")
    )
    has_list_or_table = bool(soup.find(["ul", "ol", "table"]))

    score = 0
    issues = []

    # 1. Độ dài nội dung (30đ)
    if word_count >= 1200:
        score += 30
    elif word_count >= 800:
        score += 22
    elif word_count >= 400:
        score += 12
        issues.append(f"Bài hơi ngắn ({word_count} từ)")
    else:
        score += 4
        issues.append(f"Bài quá ngắn ({word_count} từ)")

    # 2. Cấu trúc Heading H2/H3 (25đ)
    if h2_count >= 3:
        score += 20
    elif h2_count >= 1:
        score += 12
        issues.append(f"Ít thẻ H2 ({h2_count})")
    else:
        issues.append("Thiếu thẻ H2")

    if h3_count >= 1:
        score += 5

    # 3. Hình ảnh & Alt text (20đ)
    if img_count >= 1:
        score += 10
        if missing_alt == 0:
            score += 10
        else:
            score += 4
            issues.append(f"{missing_alt}/{img_count} ảnh thiếu Alt")
    else:
        issues.append("Chưa có hình ảnh")

    # 4. Internal link (15đ)
    if internal_links >= 2:
        score += 15
    elif internal_links == 1:
        score += 8
        issues.append("Ít link nội bộ (1)")
    else:
        issues.append("Thiếu link nội bộ")

    # 5. Trình bày danh sách / bảng (10đ)
    if has_list_or_table:
        score += 10
    else:
        issues.append("Thiếu danh sách/bảng")

    if score >= 80:
        status = "good"
        status_label = "✅ Chuẩn SEO"
    elif score >= 55:
        status = "warn"
        status_label = "⚠️ Cần cải thiện"
    else:
        status = "weak"
        status_label = "❌ Yếu"

    return {
        "score": min(100, score),
        "word_count": word_count,
        "h2_count": h2_count,
        "img_count": img_count,
        "missing_alt": missing_alt,
        "internal_links": internal_links,
        "status": status,
        "status_label": status_label,
        "issues": issues,
        "title_len": len(clean_title),
    }


def audit_wp_posts_batch(posts: list, post_type: str = "posts") -> dict:
    """
    Trả về dict {pid: audit_result}.
    Bài nào đã có trong cache và cùng `modified` thì dùng lại ngay, không quét lại.
    """
    cache = load_audit_cache()
    results = {}
    dirty = False

    for post in posts:
        pid = post.get("id")
        if pid is None:
            continue
        cache_key = f"{post_type}_{pid}"
        modified = post.get("modified", "") or post.get("date", "")
        cached = cache.get(cache_key)

        if isinstance(cached, dict) and cached.get("modified") == modified and "score" in cached:
            results[pid] = cached
            continue

        title = post.get("title", {}).get("rendered", "")
        content_html = post.get("content", {}).get("rendered", "")
        audit_res = score_wp_post_html(title, content_html)
        audit_res["modified"] = modified
        cache[cache_key] = audit_res
        results[pid] = audit_res
        dirty = True

    if dirty:
        save_audit_cache(cache)

    return results
