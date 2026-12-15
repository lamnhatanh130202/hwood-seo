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
    """Chấm điểm SEO 0-100 dựa trên số từ, heading, ảnh/alt, internal link và trình bày (stdlib, không cần bs4)."""
    clean_title = html.unescape(re.sub(r"<[^>]+>", "", title or "")).strip()
    raw_html = content_html or ""

    # Loại bỏ script/style trước khi đếm từ
    body_no_script = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.IGNORECASE | re.DOTALL)
    text = html.unescape(re.sub(r"<[^>]+>", " ", body_no_script))
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    word_count = len(words)

    h2_count = len(re.findall(r"<h2\b", raw_html, flags=re.IGNORECASE))
    h3_count = len(re.findall(r"<h3\b", raw_html, flags=re.IGNORECASE))

    img_tags = re.findall(r"<img\b[^>]*>", raw_html, flags=re.IGNORECASE)
    img_count = len(img_tags)
    missing_alt = 0
    for tag in img_tags:
        m_alt = re.search(r'\balt\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))', tag, flags=re.IGNORECASE)
        alt_val = (m_alt.group(1) or m_alt.group(2) or m_alt.group(3) or "").strip() if m_alt else ""
        if not alt_val:
            missing_alt += 1

    hrefs = re.findall(r'<a\b[^>]*\bhref\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', raw_html, flags=re.IGNORECASE)
    internal_links = sum(
        1 for h1, h2 in hrefs
        if "hwood.vn" in (h1 or h2 or "").lower() or (h1 or h2 or "").startswith("/")
    )
    has_list_or_table = bool(re.search(r"<(ul|ol|table)\b", raw_html, flags=re.IGNORECASE))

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


def _fetch_post_content_html(wp_site_url: str, post_type: str, pid: int, wp_username: str = "", royal_api_key: str = "") -> str:
    if not wp_site_url or not pid:
        return ""
    try:
        import requests
        headers_get = {
            "Authorization": f"Bearer {royal_api_key}",
            "X-Royal-MCP-API-Key": royal_api_key,
        } if royal_api_key else {}
        clean_pass = royal_api_key.replace(" ", "").strip() if royal_api_key else ""
        auth_item = (wp_username.strip(), clean_pass) if (wp_username and clean_pass) else None
        r = requests.get(
            f"{wp_site_url.rstrip('/')}/wp-json/wp/v2/{post_type}/{pid}",
            auth=auth_item,
            headers=headers_get,
            timeout=12,
        )
        if r.status_code == 200:
            return r.json().get("content", {}).get("rendered", "") or ""
    except Exception:
        pass
    return ""


def audit_wp_posts_batch(
    posts: list,
    post_type: str = "posts",
    wp_site_url: str = "",
    wp_username: str = "",
    royal_api_key: str = "",
) -> dict:
    """
    Trả về dict {pid: audit_result}.
    Bài nào đã có trong cache và cùng `modified` thì dùng lại ngay, không quét lại.
    """
    cache = load_audit_cache()
    results = {}
    to_fetch = []
    dirty = False

    for post in posts:
        pid = post.get("id")
        if pid is None:
            continue
        cache_key = f"{post_type}_{pid}"
        modified = post.get("modified", "") or post.get("date", "")
        cached = cache.get(cache_key)

        if isinstance(cached, dict) and cached.get("modified") == modified and cached.get("word_count", 0) > 0:
            results[pid] = cached
            continue

        content_html = post.get("content", {}).get("rendered", "")
        if content_html:
            title = post.get("title", {}).get("rendered", "")
            audit_res = score_wp_post_html(title, content_html)
            audit_res["modified"] = modified
            cache[cache_key] = audit_res
            results[pid] = audit_res
            dirty = True
        else:
            to_fetch.append(post)

    if to_fetch and wp_site_url:
        import concurrent.futures

        def _worker(p):
            pid = p.get("id")
            c_html = _fetch_post_content_html(wp_site_url, post_type, pid, wp_username, royal_api_key)
            return p, c_html

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
            for p, c_html in ex.map(_worker, to_fetch):
                pid = p.get("id")
                title = p.get("title", {}).get("rendered", "")
                modified = p.get("modified", "") or p.get("date", "")
                audit_res = score_wp_post_html(title, c_html)
                audit_res["modified"] = modified
                if c_html:
                    cache[f"{post_type}_{pid}"] = audit_res
                    dirty = True
                results[pid] = audit_res

    if dirty:
        save_audit_cache(cache)

    return results
