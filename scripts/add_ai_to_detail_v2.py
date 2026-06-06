#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add AI evaluation section to show_future_outlook's detail area (after suggestions)."""
import os, sys
path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "app.py")
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# Find the end of the suggestions block
marker = 'st.error("\\u274c **综合建议**：需谨慎选择。该专业在多个维度得分偏低，建议深入了解就业情况后再决定。")'
idx = content.find(marker)
if idx < 0:
    print("ERROR: marker not found")
    sys.exit(1)

# Find end of this line
eol = content.find("\n", idx)
insert_pos = eol + 1  # Insert after the newline

ai_block = '''
            # ── AI 专业前景分析 ──
            st.divider()
            st.markdown("### \\U0001f916 AI 专业前景分析")
            st.caption("调用 AI 对专业前景进行综合研判，每次点击重新生成，结果可能不同。")
            if st.button("\\U0001f916 AI 分析该专业前景", type="primary", use_container_width=True):
                from core.ai_advisor import call_deepseek as _ai_ds
                import time as _tti
                _ft_ai = "\\n".join([
                    f"- {k}: {v['score']}/100 (权重 {v['weight']*100:.0f}%)"
                    for k, v in r["factors"].items()
                ])
                _prompt_ai = f"""请以高考志愿规划专家的身份，分析以下专业在未来7-10年的前景。

专业名称：{_sel}
综合前景指数：{r['overall']}/100（评级：{r['level']}，趋势：{r['trend']}）

七维评分详情：
{_ft_ai}

请从以下角度进行深入分析（300-500字）：
1. 该专业的核心优势和主要短板
2. 未来7-10年的就业市场变化趋势
3. 对学生能力和兴趣的要求
4. 给正在准备高考的高二学生的具体建议"""
                with st.spinner(f"AI 正在分析 {_sel}..."):
                    _result_ai = _ai_ds(
                        "你是一位资深高考志愿规划专家，熟悉中国高校专业设置、就业市场和行业趋势。请给出客观、有数据支撑的分析。",
                        _prompt_ai
                    )
                if "error" in _result_ai:
                    st.error(_result_ai["error"])
                else:
                    st.markdown("---")
                    st.markdown(_result_ai["text"])
                    st.caption(f"—— AI 分析 \\u00b7 {_result_ai.get('provider', 'deepseek')} \\u00b7 {_tti.strftime('%Y-%m-%d %H:%M')}")
            else:
                st.info("\\U0001f446 点击上方按钮，AI 将结合七维算法评分 + 自身知识分析该专业前景")
'''

content = content[:insert_pos] + ai_block.strip("\n") + "\n" + content[insert_pos:]

with open(path, "w", encoding="utf-8") as f:
    f.write(content)
print("OK: AI section inserted after suggestions in show_future_outlook detail area")

import py_compile
try:
    py_compile.compile(path, doraise=True)
    print("Syntax: OK")
except py_compile.PyCompileError as e:
    print(f"SYNTAX ERROR: {e}")
    sys.exit(1)
