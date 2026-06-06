#!/usr/bin/env python3
"""Rewrite show_references() with clean frontmatter parsing."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "app.py")

with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# Find the broken function
marker = "def show_references():"
start = content.find(marker)
if start < 0:
    print("ERROR: function not found")
    sys.exit(1)

# Find end of function (next top-level def or EOF)
rest = content[start + len(marker):]
end = len(content)
for sep in ["\ndef show_grad_paths", "\ndef goto(", "\ndef show_hot_jobs"]:
    pos = content.find(sep, start + len(marker))
    if pos > 0 and pos < end:
        end = pos

old_func = content[start:end]

clean_func = """def show_references():
    '''参考文章 — 用户提供的行业趋势/政策收集文章。'''
    import os as _os, glob as _glob

    _ref_dir = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "references")
    if not _os.path.isdir(_ref_dir):
        st.warning("暂无参考文章")
        return

    st.markdown("# 参考文章")
    st.caption("收集的行业趋势、政策分析、职业规划参考文章")

    _files = sorted(_glob.glob(_os.path.join(_ref_dir, "*.md")))
    _articles = []
    for _fp in _files:
        _basename = _os.path.basename(_fp)
        if _basename == "README.md":
            continue
        with open(_fp, "r", encoding="utf-8") as _f:
            _raw = _f.read()
        # Parse frontmatter (split by ---)
        _body = _raw.strip()
        _fm = {"title": _basename.replace(".md", ""), "tags": []}
        if _raw.startswith("---"):
            _parts = _raw.split("---", 2)
            if len(_parts) >= 3:
                for _line in _parts[1].strip().split("\\n"):
                    _kv = _line.split(":", 1)
                    if len(_kv) == 2:
                        _k = _kv[0].strip()
                        _v = _kv[1].strip()
                        if _v.startswith("[") and _v.endswith("]"):
                            _v = [t.strip().strip("'") for t in _v[1:-1].split(",")]
                        _fm[_k] = _v
                _body = _parts[2].strip()

        _articles.append({
            "file": _basename,
            "title": _fm.get("title", _basename),
            "date": _fm.get("date", ""),
            "source": _fm.get("source", ""),
            "tags": _fm.get("tags", []),
            "body": _body,
        })

    if not _articles:
        st.info("暂无参考文章")
        return

    for _a in _articles:
        _tags = _a["tags"] if isinstance(_a["tags"], list) else [_a["tags"]]
        _tag_html = ""
        for t in _tags:
            _tag_html += (
                '<span style="display:inline-block;background:#e8e4dc;color:#5c5a54;border-radius:4px;'
                'padding:0.1rem 0.5rem;margin:0.1rem 0.2rem;font-size:0.78rem;">' + str(t) + '</span>'
            )
        with st.container(border=True):
            c1, c2 = st.columns([1, 20])
            with c1:
                st.markdown(":page_facing_up:")
            with c2:
                st.markdown("**" + _a["title"] + "**")
                _meta = []
                if _a["date"]:
                    _meta.append(":calendar: " + _a["date"])
                if _a["source"]:
                    _meta.append(":pushpin: " + _a["source"])
                if _meta:
                    st.caption(" | ".join(_meta))
                if _tag_html:
                    st.markdown(_tag_html, unsafe_allow_html=True)

            with st.expander("阅读全文", expanded=False):
                st.markdown(_a["body"])
                st.caption("文章来源: " + _a["file"])

"""

content = content[:start] + clean_func + content[end:]

with open(path, "w", encoding="utf-8") as f:
    f.write(content)

print("OK: show_references() rewritten")
