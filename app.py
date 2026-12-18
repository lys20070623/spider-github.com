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
    run_btn = st.button("开始爬取数据", use_container_width=True)
    st.markdown("---")
    st.info("提示：爬虫仅用于课程实验，已控制请求频率。")

if run_btn or True:
    with st.spinner("正在爬取网页数据，请稍候..."):
        if target == "SSR1 中文电影数据":
            df = scrape_movies(pages)
        else:
            df = scrape_quotes(pages)

    if df.empty:
        st.error("未获取到数据，请检查网络或稍后重试。")
        st.stop()

    st.success(f"爬取完成！共获取 {len(df)} 条记录。")

    # ---------- 电影数据展示 ----------
    if target == "SSR1 中文电影数据":
        # 指标卡
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("总电影数", len(df))
        col2.metric("平均评分", f"{df['评分'].dropna().mean():.2f}" if not df['评分'].dropna().empty else "N/A")
        col3.metric("最高评分", f"{df['评分'].dropna().max():.1f}" if not df['评分'].dropna().empty else "N/A")
        col4.metric("覆盖年份数", df["年份"].nunique())

        st.markdown("---")
        st.subheader("数据筛选")

        col_a, col_b = st.columns(2)
        with col_a:
            keyword = st.text_input("按电影名称关键词搜索", "")
        with col_b:
            min_score = st.slider("最低评分筛选", 0.0, 10.0, 0.0, 0.5)

        filtered = df.copy()
        if keyword:
            filtered = filtered[filtered["电影名称"].str.contains(keyword, case=False, na=False)]
        filtered = filtered[filtered["评分"].fillna(0) >= min_score]

        # 图表展示
        st.subheader(" 数据分析可视化")
        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            st.write("**各地区电影数量 Top 10**")
            region_counts = (
                filtered["地区"]
                .replace("未知", pd.NA)
                .dropna()
                .value_counts()
                .head(10)
            )
            if not region_counts.empty:
                st.bar_chart(region_counts)
            else:
                st.info("暂无地区数据")

        with chart_col2:
            st.write("**电影评分分布**")
            score_series = filtered["评分"].dropna()
            if not score_series.empty:
                hist, bins = pd.cut(score_series, bins=8, retbins=True)
                dist = hist.value_counts().sort_index()
                dist.index = [str(i) for i in dist.index]
                st.bar_chart(dist)
            else:
                st.info("暂无评分数据")

        st.subheader("爬取结果表格")
        display_cols = ["电影名称", "评分", "类别", "年份", "地区", "时长"]
        st.dataframe(filtered[display_cols], use_container_width=True, hide_index=True)

        csv_data = filtered[display_cols].to_csv(index=False).encode("utf-8-sig")

    # ---------- 名言数据展示 ----------
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric("名言总数", len(df))
        col2.metric("作者数量", df["作者"].nunique())
        col3.metric("标签种类（去重）", len(set(tag.strip() for tags in df["标签"] for tag in tags.split("/") if tag.strip())))

        st.markdown("---")
        st.subheader(" 筛选名言")
        author_keyword = st.text_input("按作者名搜索", "")
        filtered = df.copy()
        if author_keyword:
            filtered = filtered[filtered["作者"].str.contains(author_keyword, case=False, na=False)]

        st.subheader(" 作者名言数量 Top 10")
        author_counts = filtered["作者"].value_counts().head(10)
        st.bar_chart(author_counts)

        st.subheader("爬取结果表格")
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        csv_data = filtered.to_csv(index=False).encode("utf-8-sig")

    # 下载按钮
    st.download_button(
        label="下载当前数据为 CSV",
        data=csv_data,
        file_name="spider_result.csv",
        mime="text/csv"
    )
    