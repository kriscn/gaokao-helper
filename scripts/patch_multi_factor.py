"""Add multi-factor weighted scoring to 天津推荐 results page."""
import os

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "app.py")

with open(APP_FILE, "r", encoding="utf-8") as f:
    content = f.read()

if "multi_factor_score" in content:
    print("SKIP: already exists")
else:
    marker = '            # 统计摘要\n            st.markdown("#### \U0001f4ca 方案速览")'

    insert = '''
            # ── 多因子加权评分 ────────────────────────────
            with st.expander("\U00002699️ 多因子加权评分 — 自定义偏好排序", expanded=False):
                st.markdown('<div style="font-size:0.85rem;color:var(--text-secondary);margin-bottom:0.5rem;">\\u8c03\\u6574\\u5404\\u56e0\\u5b50\\u6743\\u91cd\\uff0c\\u7cfb\\u7edf\\u5c06\\u6839\\u636e\\u60a8\\u7684\\u504f\\u597d\\u91cd\\u65b0\\u6392\\u5e8f\\u63a8\\u8350\\u7ed3\\u679c\\u3002</div>', unsafe_allow_html=True)

                w_cols = st.columns(5)
                w_prob = w_cols[0].slider("\\u5f55\\u53d6\\u6982\\u7387", 0, 100, 40, 5, help="\\u5f55\\u53d6\\u6982\\u7387\\u8d8a\\u9ad8\\u8d8a\\u597d")
                w_tier = w_cols[1].slider("\\u9662\\u6821\\u5c42\\u6b21", 0, 100, 25, 5, help="985/211/\\u53cc\\u4e00\\u6d41\\u4f18\\u5148")
                w_baoyan = w_cols[2].slider("\\u4fdd\\u7814\\u7387", 0, 100, 15, 5, help="\\u4fdd\\u7814\\u7387\\u8d8a\\u9ad8\\u8d8a\\u597d")
                w_career = w_cols[3].slider("\\u5c31\\u4e1a\\u6807\\u7b7e", 0, 100, 15, 5, help="\\u9009\\u8c03\\u751f/\\u56fd\\u7f51/\\u534e\\u4e3a\\u6821\\u62db\\u4f18\\u5148")
                w_rank = w_cols[4].slider("\\u4f4d\\u6b21\\u6c34\\u5e73", 0, 100, 5, 5, help="\\u5f55\\u53d6\\u4f4d\\u6b21\\u8d8a\\u9ad8(\\u6570\\u5b57\\u8d8a\\u5c0f)\\u8d8a\\u597d")

                total_w = w_prob + w_tier + w_baoyan + w_career + w_rank
                if total_w > 0:
                    # Calculate scores
                    score_rows = []
                    for _, row in df.iterrows():
                        score = 0.0
                        # Probability score (0-100 normalized)
                        prob_val = row["\\u6982\\u7387%"] if pd.notna(row["\\u6982\\u7387%"]) else 0
                        score += w_prob * (prob_val / 100.0)

                        # Tier score
                        tier_val = row.get("\\u9662\\u6821\\u6c34\\u5e73", "")
                        tier_score = 0
                        if "985" in str(tier_val): tier_score = 1.0
                        elif "211" in str(tier_val): tier_score = 0.7
                        elif "\\u53cc\\u4e00\\u6d41" in str(tier_val): tier_score = 0.5
                        else: tier_score = 0.3
                        score += w_tier * tier_score / 100.0

                        # Baoyan score
                        br_str = row.get("\\u4fdd\\u7814\\u7387", "\\u2014")
                        br_val = 0
                        if br_str != "\\u2014":
                            try: br_val = float(br_str.replace("%", "")) / 100.0
                            except: pass
                        score += w_baoyan * min(br_val, 1.0)

                        # Career tag score
                        tag_str = row.get("\\u5c31\\u4e1a\\u6807\\u7b7e", "")
                        tag_count = len([t for t in ["\\u9009\\u8c03\\u751f", "\\u7535\\u7f51", "\\u534e\\u4e3a"] if t in str(tag_str)])
                        tag_score = min(tag_count / 3.0, 1.0)
                        score += w_career * tag_score / 100.0

                        # Rank score (lower rank = better)
                        rank_val = row.get("2025\\u6700\\u4f4e\\u4f4d\\u6b21", None)
                        if pd.notna(rank_val) and rank_val > 0:
                            rank_score = max(0, 1.0 - (rank_val / 50000.0))
                        else:
                            rank_score = 0.5
                        score += w_rank * rank_score / 100.0

                        score_rows.append(score)

                    df["\\u7efc\\u5408\\u5f97\\u5206"] = [f"{s:.2f}" for s in score_rows]
                    df_sorted = df.sort_values("\\u7efc\\u5408\\u5f97\\u5206", ascending=False).reset_index(drop=True)
                    df_sorted["\\u6392\\u5e8f"] = range(1, len(df_sorted) + 1)

                    st.dataframe(
                        df_sorted[["\\u6392\\u5e8f", "\\u9662\\u6821", "\\u4e13\\u4e1a", "\\u6982\\u7387%", "\\u4fdd\\u7814\\u7387", "\\u5c31\\u4e1a\\u6807\\u7b7e", "\\u7efc\\u5408\\u5f97\\u5206"]],
                        use_container_width=True, hide_index=True,
                        column_config={"\\u7efc\\u5408\\u5f97\\u5206": st.column_config.NumberColumn(format="%.2f")},
                    )

                    csv2 = df_sorted.to_csv(index=False, encoding="utf-8-sig")
                    st.download_button("\\u2b07 \\u5bfc\\u51fa\\u6743\\u91cd\\u6392\\u5e8f\\u7ed3\\u679c", data=csv2,
                                       file_name=f"\\u6743\\u91cd\\u6392\\u5e8f_{candidate_rank}\\u4f4d\\u6b21.csv",
                                       mime="text/csv", use_container_width=True)
                else:
                    st.info("\\u8bf7\\u81f3\\u5c11\\u8c03\\u6574\\u4e00\\u4e2a\\u56e0\\u5b50\\u7684\\u6743\\u91cd\\u5927\\u4e8e0")

'''

    content = content.replace(marker, insert + "\n" + marker)
    with open(APP_FILE, "w", encoding="utf-8") as f:
        f.write(content)
    print("OK: Multi-factor scoring inserted")
