#!/usr/bin/env python3
"""爬取985/211大学官网图片，用于详情页英雄区背景。

目标：约116所985/211高校，只取首页banner/hero图。
失败则用渐变色兜底。
"""
import sys, os, re, time, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import urllib.request
from core.models import get_session, University

IMG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "uni_images")
os.makedirs(IMG_DIR, exist_ok=True)

# 985/211大学域名映射（手动整理的常用域名）
DOMAINS = {
    "北京大学": "pku.edu.cn", "清华大学": "tsinghua.edu.cn",
    "浙江大学": "zju.edu.cn", "复旦大学": "fudan.edu.cn",
    "上海交通大学": "sjtu.edu.cn", "南京大学": "nju.edu.cn",
    "武汉大学": "whu.edu.cn", "华中科技大学": "hust.edu.cn",
    "西安交通大学": "xjtu.edu.cn", "哈尔滨工业大学": "hit.edu.cn",
    "中山大学": "sysu.edu.cn", "四川大学": "scu.edu.cn",
    "南开大学": "nankai.edu.cn", "天津大学": "tju.edu.cn",
    "山东大学": "sdu.edu.cn", "东南大学": "seu.edu.cn",
    "厦门大学": "xmu.edu.cn", "北京师范大学": "bnu.edu.cn",
    "吉林大学": "jlu.edu.cn", "同济大学": "tongji.edu.cn",
    "中南大学": "csu.edu.cn", "中国人民大学": "ruc.edu.cn",
    "北京航空航天大学": "buaa.edu.cn", "北京理工大学": "bit.edu.cn",
    "中国科学技术大学": "ustc.edu.cn", "兰州大学": "lzu.edu.cn",
    "大连理工大学": "dlut.edu.cn", "重庆大学": "cqu.edu.cn",
    "西北工业大学": "nwpu.edu.cn", "东北大学": "neu.edu.cn",
    "华东师范大学": "ecnu.edu.cn", "中国农业大学": "cau.edu.cn",
    "电子科技大学": "uestc.edu.cn", "湖南大学": "hnu.edu.cn",
    "华南理工大学": "scut.edu.cn", "北京科技大学": "ustb.edu.cn",
    "北京交通大学": "bjtu.edu.cn", "北京邮电大学": "bupt.edu.cn",
    "北京工业大学": "bjut.edu.cn", "北京化工大学": "buct.edu.cn",
    "北京林业大学": "bjfu.edu.cn", "中央财经大学": "cufe.edu.cn",
    "对外经济贸易大学": "uibe.edu.cn", "中国政法大学": "cupl.edu.cn",
    "中国传媒大学": "cuc.edu.cn", "中央民族大学": "muc.edu.cn",
    "华北电力大学": "ncepu.edu.cn", "中国石油大学": "upc.edu.cn",
    "中国地质大学": "cug.edu.cn", "中国矿业大学": "cumt.edu.cn",
    "河海大学": "hhu.edu.cn", "江南大学": "jiangnan.edu.cn",
    "南京航空航天大学": "nuaa.edu.cn", "南京理工大学": "njust.edu.cn",
    "苏州大学": "suda.edu.cn", "南京师范大学": "njnu.edu.cn",
    "合肥工业大学": "hfut.edu.cn", "中国药科大学": "cpu.edu.cn",
    "武汉理工大学": "whut.edu.cn", "华中师范大学": "ccnu.edu.cn",
    "华中农业大学": "hzau.edu.cn", "中南财经政法大学": "zuel.edu.cn",
    "湖南师范大学": "hunnu.edu.cn", "华南师范大学": "scnu.edu.cn",
    "暨南大学": "jnu.edu.cn", "西南交通大学": "swjtu.edu.cn",
    "西南财经大学": "swufe.edu.cn", "西南大学": "swu.edu.cn",
    "长安大学": "chd.edu.cn", "西安电子科技大学": "xidian.edu.cn",
    "陕西师范大学": "snnu.edu.cn", "西北大学": "nwu.edu.cn",
    "上海财经大学": "shufe.edu.cn", "上海大学": "shu.edu.cn",
    "华东理工大学": "ecust.edu.cn", "东华大学": "dhu.edu.cn",
    "上海外国语大学": "shisu.edu.cn", "北京外国语大学": "bfsu.edu.cn",
    "北京中医药大学": "bucm.edu.cn", "天津医科大学": "tmu.edu.cn",
    "河北工业大学": "hebut.edu.cn", "太原理工大学": "tyut.edu.cn",
    "内蒙古大学": "imu.edu.cn", "辽宁大学": "lnu.edu.cn",
    "大连海事大学": "dlmu.edu.cn", "东北师范大学": "nenu.edu.cn",
    "延边大学": "ybu.edu.cn", "东北林业大学": "nefu.edu.cn",
    "哈尔滨工程大学": "hrbeu.edu.cn", "东北农业大学": "neau.edu.cn",
    "南京农业大学": "njau.edu.cn", "安徽大学": "ahu.edu.cn",
    "福州大学": "fzu.edu.cn", "南昌大学": "ncu.edu.cn",
    "郑州大学": "zzu.edu.cn", "海南大学": "hainanu.edu.cn",
    "广西大学": "gxu.edu.cn", "四川农业大学": "sicau.edu.cn",
    "贵州大学": "gzu.edu.cn", "云南大学": "ynu.edu.cn",
    "西北农林科技大学": "nwafu.edu.cn", "新疆大学": "xju.edu.cn",
    "石河子大学": "shzu.edu.cn", "宁夏大学": "nxu.edu.cn",
    "青海大学": "qhu.edu.cn", "西藏大学": "utibet.edu.cn",
    "国防科技大学": "nudt.edu.cn",
}

REQ_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def safe_name(name):
    return re.sub(r'[\\/:*?"<>|]', '_', name)


def img_path(name):
    return os.path.join(IMG_DIR, f"{safe_name(name)}.jpg")


def already_has(name):
    return os.path.exists(img_path(name))


def dl(url, path):
    try:
        req = urllib.request.Request(url, headers=REQ_HEADERS)
        with urllib.request.urlopen(req, timeout=8) as r:
            d = r.read()
            if len(d) > 2000 and d[:4] in (b'\xff\xd8\xff\xe0', b'\xff\xd8\xff\xe1', b'\x89PNG'):
                with open(path, 'wb') as f:
                    f.write(d)
                return True
    except: pass
    return False


def scrape(domain, uni_name):
    """尝试从域名获取banner图片，以中文名保存。"""
    tried = set()
    base = f"https://www.{domain}"
    p = img_path(uni_name)

    # 1. 直接猜常见banner路径
    for path in ["/images/banner.jpg", "/images/bg.jpg", "/banner.jpg",
                  "/images/banner.png", "/img/banner.jpg", "/upload/banner.jpg",
                  "/images/top.jpg", "/images/header.jpg"]:
        url = f"{base}{path}"
        tried.add(url)
        if dl(url, p): return True

    # 2. 爬首页找大图
    try:
        req = urllib.request.Request(base, headers=REQ_HEADERS)
        with urllib.request.urlopen(req, timeout=8) as r:
            html = r.read().decode('utf-8', errors='ignore')

        # 找banner/hero类图片
        for m in re.finditer(r'<img[^>]+src=["\']([^"\']+\.(?:jpg|jpeg|png))["\']', html, re.I):
            url = m.group(1)
            if url.startswith('//'): url = 'https:' + url
            elif url.startswith('/'): url = base + url
            elif not url.startswith('http'): url = base + '/' + url
            if url in tried: continue
            tried.add(url)
            if dl(url, p):
                return True
    except: pass

    return False


def main():
    session = get_session()
    names = set()

    # 985/211
    for u in session.query(University).filter(
        (University.level_985 == 1) | (University.level_211 == 1)
    ).all():
        names.add(u.name)

    todo = sorted(n for n in names if not already_has(n) and n in DOMAINS)
    print(f"985/211共{len(names)}所，已有{len(names)-len(todo)}张缓存，需爬{len(todo)}张")

    ok, fail = 0, 0
    for name in todo:
        domain = DOMAINS.get(name, "")
        if not domain:
            fail += 1; continue
        if scrape(domain, name):
            ok += 1
            print(f"  ✅ {name}")
        else:
            fail += 1
            print(f"  ❌ {name}")
        time.sleep(1)

    print(f"\n完成: 成功{ok}, 失败{fail}")


if __name__ == "__main__":
    main()
