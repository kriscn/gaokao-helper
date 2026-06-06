"""中国政法大学定制爬虫。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department
from core.crawler import register


@register("中国政法大学")
def crawl_cupl(session, university):
    uid = university.id
    dept_map = {}
    known = ["法学院", "民商经济法学院", "刑事司法学院", "国际法学院",
        "政治与公共管理学院", "商学院", "人文学院", "外国语学院",
        "马克思主义学院", "社会学院", "光明新闻传播学院",
        "法律硕士学院", "国际教育学院", "继续教育学院",
        "中欧法学院", "比较法学研究院", "证据科学研究院",
        "法治政府研究院", "人权研究院", "数据法治研究院"]
    for name in known:
        session.add(Department(university_id=uid, name=name, website=""))
        session.flush()
        dept_map[name] = 1
    print(f"    [学院] {len(dept_map)} 个")

    majors = set()
    known_majors = [
        "法学", "法学（法学人才培养模式改革实验班）",
        "法学（涉外法治人才培养实验班）",
        "法学（西班牙语特色实验班）",
        "法学（英语特色实验班）",
        "政治学与行政学", "国际政治", "公共管理类",
        "工商管理", "经济学", "金融工程",
        "国际商务", "信息管理与信息系统",
        "哲学", "社会学", "社会工作",
        "汉语言文学", "英语", "德语", "翻译",
        "新闻学", "网络与新媒体",
        "应用心理学",
        "社会体育指导与管理",
    ]
    for m in known_majors:
        majors.add(m)
    for name in sorted(majors):
        session.add(UndergradMajor(university_id=uid, name=name, category="专业"))
    print(f"    [本科专业] {len(majors)} 个")
    session.commit()
    return {"majors": len(majors), "depts": len(dept_map), "profs": 0, "grad": 0}
