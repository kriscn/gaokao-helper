#!/usr/bin/env python3
"""Replace dataframe + selectbox with clickable-table row selection in show_future_outlook."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "app.py")

with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# ── Replace the dataframe block ──
old_df = """    st.dataframe(_df, use_container_width=True, hide_index=True,
                 column_config={
                     "前景指数": st.column_config.NumberColumn(format="%.1f"),
                     "企业需求": st.column_config.NumberColumn(format="%d"),
                     "政策热度": st.column_config.NumberColumn(format="%d"),
                     "行业增长": st.column_config.NumberColumn(format="%d"),
                     "考公友好": st.column_config.NumberColumn(format="%d"),
                     "深造压力": st.column_config.NumberColumn(format="%d"),
                     "AI风险": st.column_config.NumberColumn(format="%d"),
                     "薪资潜力": st.column_config.NumberColumn(format="%d"),
                 })"""

# Build the same config using unicode escapes for Chinese chars
old_df_literal = """    st.dataframe(_df, use_container_width=True, hide_index=True,
                 column_config={
                     "前景指数": st.column_config.NumberColumn(format="%.1f"),
                     "企业需求": st.column_config.NumberColumn(format="%d"),
                     "政策热度": st.column_config.NumberColumn(format="%d"),
                     "行业增长": st.column_config.NumberColumn(format="%d"),
                     "考公友好": st.column_config.NumberColumn(format="%d"),
                     "深造压力": st.column_config.NumberColumn(format="%d"),
                     "AI风险": st.column_config.NumberColumn(format="%d"),
                     "薪资潜力": st.column_config.NumberColumn(format="%d"),
                 })"""

new_df = """    # 可点击表格：选中行自动更新下方详情
    _sel_ev = st.dataframe(_df, use_container_width=True, hide_index=True,
                           on_select="rerun", selection_mode="single-row",
                           column_config={
                               "前景指数": st.column_config.NumberColumn(format="%.1f"),
                               "企业需求": st.column_config.NumberColumn(format="%d"),
                               "政策热度": st.column_config.NumberColumn(format="%d"),
                               "行业增长": st.column_config.NumberColumn(format="%d"),
                               "考公友好": st.column_config.NumberColumn(format="%d"),
                               "深造压力": st.column_config.NumberColumn(format="%d"),
                               "AI风险": st.column_config.NumberColumn(format="%d"),
                               "薪资潜力": st.column_config.NumberColumn(format="%d"),
                           })
    # 处理表格行点击
    try:
        _sel_rows = _sel_ev["selection"]["rows"]
        if _sel_rows:
            st.session_state["fo_detail"] = _df.iloc[_sel_rows[0]]["专业"]
    except (TypeError, KeyError, AttributeError, IndexError):
        pass"""

if old_df_literal in content:
    content = content.replace(old_df_literal, new_df)
    print("OK: dataframe replaced (literal match)")
elif old_df in content:
    content = content.replace(old_df, new_df)
    print("OK: dataframe replaced (unicode match)")
else:
    print("ERROR: dataframe pattern not found")
    # Try to find the exact text
    import re
    matches = list(re.finditer(r"st\.dataframe\(_df.*?column_config.*?\)", content, re.DOTALL))
    if matches:
        for m in matches:
            print(f"  Found at {m.start()}: {m.group()[:80]}...")
    sys.exit(1)

# ── Remove the selectbox (keep detail section but driven by session_state) ──
old_sel = """    # ── 单个专业详情查询 ──
    st.markdown("## 专业详情分析")
    _sel = st.selectbox("选择专业查看详细分析", [""] + _filtered, key="fo_detail")
    if _sel:"""

new_sel = """    # ── 单个专业详情查询（从表格点击或下拉选择） ──
    st.markdown("## 专业详情分析")
    _sel = st.selectbox("也可从下拉选择", [""] + _filtered, key="fo_detail")
    if _sel:"""

if old_sel in content:
    content = content.replace(old_sel, new_sel)
    print("OK: selectbox updated")
else:
    print("ERROR: selectbox pattern not found")

with open(path, "w", encoding="utf-8") as f:
    f.write(content)

print("DONE")
