#!/usr/bin/env python3
"""Web 搜索：优先真实搜索，不可用时用 LLM 知识库。"""

import re
import html as html_mod
import urllib.parse
import requests
from typing import Optional


def _real_search(query: str, max_results: int) -> list[dict]:
    """DuckDuckGo HTML 搜索（海外可用）。"""
    if not query.strip():
        return []
    encoded = urllib.parse.quote(query.strip())
    url = f"https://html.duckduckgo.com/html/?q={encoded}"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        resp = requests.get(url, headers=headers, timeout=3)
        resp.raise_for_status()
    except Exception:
        return []
    return _parse_ddg_html(resp.text, max_results)


def _llm_search(query: str, max_results: int, llm_client=None, model_config=None) -> list[dict]:
    """用 LLM 知识库回答搜索查询。"""
    if llm_client is None:
        return []
    try:
        from llm_client import generate_chat_completion as _sync_gen
        import asyncio
        prompt = (
            f"请针对以下问题，提供 {max_results} 条客观、具体的事实信息。\n"
            f"问题：{query}\n\n"
            f"要求：\n"
            f"1. 每条信息作为独立条目\n"
            f"2. 标注信息来源（如引用特定报告、文章、人物）\n"
            f"3. 优先数据、案例，避免空泛评论\n"
            f"4. 如果没有确切信息，请如实说明而非编造\n\n"
            f"请用以下 JSON 格式回复：\n"
            f'[{{"title": "简短标题", "snippet": "事实信息", "url": "来源说明"}}]'
        )
        loop = asyncio.new_event_loop()
        raw = loop.run_until_complete(_sync_gen(model_config, prompt))
        loop.close()
        # 尝试解析 JSON
        import json
        data = json.loads(_extract_json(raw))
        return data[:max_results] if isinstance(data, list) else []
    except Exception:
        return []


def search(
    query: str,
    max_results: int = 5,
    llm_client=None,
    model_config=None,
) -> list[dict]:
    """执行搜索，优先真实搜索，不可用时回退 LLM。"""
    # 尝试真实搜索
    results = _real_search(query, max_results)
    if results:
        return results
    # 回退 LLM
    return _llm_search(query, max_results, llm_client, model_config)


def _parse_ddg_html(html_text: str, max_results: int) -> list[dict]:
    """解析 DuckDuckGo HTML 搜索结果页面。"""
    results = []
    # 提取结果链接和摘要
    link_pattern = re.compile(
        r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        re.DOTALL
    )
    snippet_pattern = re.compile(
        r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>',
        re.DOTALL
    )
    links = link_pattern.findall(html_text)
    snippets = snippet_pattern.findall(html_text)

    for i in range(min(len(links), len(snippets), max_results)):
        url_raw, title_raw = links[i]
        snippet_raw = snippets[i]

        title = re.sub(r'<[^>]+>', '', title_raw).strip()
        snippet = re.sub(r'<[^>]+>', '', snippet_raw).strip()

        title = html_mod.unescape(title)
        snippet = html_mod.unescape(snippet)

        url = _extract_real_url(url_raw.strip())

        if title and snippet:
            results.append({"title": title, "url": url, "snippet": snippet})

    return results


def _extract_json(text: str) -> str:
    """从文本中提取 JSON 部分。"""
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end > start:
        return text[start:end + 1]
    start = text.find('[')
    end = text.rfind(']')
    if start != -1 and end > start:
        return text[start:end + 1]
    return text


def _extract_real_url(ddg_url: str) -> str:
    """从 DuckDuckGo 重定向 URL 中提取真实 URL。"""
    parsed = urllib.parse.urlparse(ddg_url)
    params = urllib.parse.parse_qs(parsed.query)
    real = params.get("uddg", [ddg_url])[0]
    return real
