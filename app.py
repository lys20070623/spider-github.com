import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re

# 页面基本配置
st.set_page_config(
    page_title="Python 爬虫与数据分析 Web 应用",
    page_icon="🕷️",
    layout="wide"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
}

# ----------------- 爬虫函数 -----------------

@st.cache_data(show_spinner=False)
def scrape_movies(pages: int = 2):
    """爬取 SSR1 电影练习网站（中文、无反爬、适合教学部署）"""
    records = []
    base_url = "https://ssr1.scrape.center/page/{}"

    for page in range(1, pages + 1):
        url = base_url.format(page)
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            resp.encoding = "utf-8"
            soup = BeautifulSoup(resp.text, "html.parser")

            cards = soup.select(".el-card.item")
            for card in cards:
                # 电影名称
                name_tag = card.select_one("a.name") or card.select_one("h2")
                name = name_tag.get_text(strip=True) if name_tag else "未知"

                # 评分
                score_tag = card.select_one("p.score")
                score_text = score_tag.get_text(strip=True) if score_tag else ""
                score_match = re.search(r"\d+(\.\d+)?", score_text)
                score = float(score_match.group()) if score_match else None

                # 类别
                category_tags = card.select(".categories button")
                categories = " / ".join(
                    [c.get_text(strip=True) for c in category_tags if c.get_text(strip=True)]
                )

                # 信息（年份 / 地区 / 时长）
                info_tag = card.select_one(".info")
                info_text = info_tag.get_text(strip=True) if info_tag else ""
                parts = [p.strip() for p in info_text.split("/") if p.strip()]

                year = parts[0] if len(parts) > 0 else "未知"
                region = parts[1] if len(parts) > 1 else "未知"
                duration = parts[2] if len(parts) > 2 else "未知"

                # 封面图
                img_tag = card.select_one("img.cover")
                cover = img_tag.get("src", "") if img_tag else ""

                records.append({
                    "电影名称": name,
                    "评分": score,
                    "类别": categories,
                    "年份": year,
                    "地区": region,
                    "时长": duration,
                    "封面链接": cover,
                    "来源页码": page
                })
        except Exception as e:
            st.warning(f"第 {page} 页爬取失败：{e}")
            continue

        time.sleep(0.4)  # 礼貌延时

    return pd.DataFrame(records)


@st.cache_data(show_spinner=False)
def scrape_quotes(pages: int = 2):
    """爬取 Quotes to Scrape（英文名言，稳定无限制）"""
    records = []
    base_url = "https://quotes.toscrape.com/page/{}/"

    for page in range(1, pages + 1):
        url = base_url.format(page)
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            resp.encoding = "utf-8"
            soup = BeautifulSoup(resp.text, "html.parser")

            quotes = soup.select("div.quote")
            for q in quotes:
                text_tag = q.select_one("span.text")
                author_tag = q.select_one("small.author")
                tag_tags = q.select("div.tags a.tag")

                records.append({
                    "名言内容": text_tag.get_text(strip=True) if text_tag else "",
                    "作者": author_tag.get_text(strip=True) if author_tag else "未知",
                    "标签": " / ".join([t.get_text(strip=True) for t in tag_tags]),
                    "来源页码": page
                })
        except Exception as e:
            st.warning(f"第 {page} 页爬取失败：{e}")
            continue

        time.sleep(0.4)

    return pd.DataFrame(records)


# ----------------- 页面界面 -----------------

st.title("🕷️ Python 网络爬虫与数据分析 Web 应用")
st.caption("基于 Streamlit + Requests + BeautifulSoup 构建，支持在线爬取、清洗、可视化与导出")

with st.sidebar:
    st.header("⚙️ 爬虫配置")
    target = st.selectbox(
        "选择爬取目标",
        ["SSR1 中文电影数据", "Quotes to Scrape 英文名言"]
    )
    pages = st.slider("爬取页数", min_value=1, max_value=5, value=2)
    run_btn = st.button("🚀 开始爬取数据", use_container_width=True)
    st.markdown("---")
    st.info("提示：爬虫仅用于课程实验，已控制请求频率。")

if run_btn or True:
    with