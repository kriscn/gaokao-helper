"""一次性脚本：将域名缩写命名的图片重命名为大学中文名。"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

IMG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "uni_images")

def safe_name(name):
    return re.sub(r'[\\/:*?"<>|]', '_', name)

# 域名前缀 → 中文名映射
PREFIX_MAP = {
    "pku": "北京大学", "tsinghua": "清华大学", "zju": "浙江大学",
    "fudan": "复旦大学", "sjtu": "上海交通大学", "nju": "南京大学",
    "whu": "武汉大学", "hust": "华中科技大学", "xjtu": "西安交通大学",
    "hit": "哈尔滨工业大学", "sysu": "中山大学", "scu": "四川大学",
    "nankai": "南开大学", "tju": "天津大学", "sdu": "山东大学",
    "seu": "东南大学", "xmu": "厦门大学", "bnu": "北京师范大学",
    "jlu": "吉林大学", "tongji": "同济大学", "csu": "中南大学",
    "ruc": "中国人民大学", "buaa": "北京航空航天大学", "bit": "北京理工大学",
    "ustc": "中国科学技术大学", "lzu": "兰州大学", "dlut": "大连理工大学",
    "cqu": "重庆大学", "nwpu": "西北工业大学", "neu": "东北大学",
    "ecnu": "华东师范大学", "cau": "中国农业大学", "uestc": "电子科技大学",
    "hnu": "湖南大学", "scut": "华南理工大学", "ustb": "北京科技大学",
    "bjtu": "北京交通大学", "bupt": "北京邮电大学", "bjut": "北京工业大学",
    "buct": "北京化工大学", "bjfu": "北京林业大学", "cufe": "中央财经大学",
    "uibe": "对外经济贸易大学", "cupl": "中国政法大学", "cuc": "中国传媒大学",
    "muc": "中央民族大学", "ncepu": "华北电力大学", "upc": "中国石油大学",
    "cug": "中国地质大学", "cumt": "中国矿业大学", "hhu": "河海大学",
    "jiangnan": "江南大学", "nuaa": "南京航空航天大学", "njust": "南京理工大学",
    "suda": "苏州大学", "njnu": "南京师范大学", "hfut": "合肥工业大学",
    "cpu": "中国药科大学", "whut": "武汉理工大学", "ccnu": "华中师范大学",
    "hzau": "华中农业大学", "zuel": "中南财经政法大学", "hunnu": "湖南师范大学",
    "scnu": "华南师范大学", "jnu": "暨南大学", "swjtu": "西南交通大学",
    "swufe": "西南财经大学", "swu": "西南大学", "chd": "长安大学",
    "xidian": "西安电子科技大学", "snnu": "陕西师范大学", "nwu": "西北大学",
    "shufe": "上海财经大学", "shu": "上海大学", "ecust": "华东理工大学",
    "dhu": "东华大学", "shisu": "上海外国语大学", "bfsu": "北京外国语大学",
    "bucm": "北京中医药大学", "tmu": "天津医科大学", "hebut": "河北工业大学",
    "tyut": "太原理工大学", "imu": "内蒙古大学", "lnu": "辽宁大学",
    "dlmu": "大连海事大学", "nenu": "东北师范大学", "ybu": "延边大学",
    "nefu": "东北林业大学", "hrbeu": "哈尔滨工程大学", "neau": "东北农业大学",
    "njau": "南京农业大学", "ahu": "安徽大学", "fzu": "福州大学",
    "ncu": "南昌大学", "zzu": "郑州大学", "hainanu": "海南大学",
    "gxu": "广西大学", "sicau": "四川农业大学", "gzu": "贵州大学",
    "ynu": "云南大学", "nwafu": "西北农林科技大学", "xju": "新疆大学",
    "shzu": "石河子大学", "nxu": "宁夏大学", "qhu": "青海大学",
    "utibet": "西藏大学", "nudt": "国防科技大学",
}

renamed = 0
for f in os.listdir(IMG_DIR):
    if not f.endswith('.jpg'):
        continue
    prefix = os.path.splitext(f)[0]
    if prefix in PREFIX_MAP:
        cn_name = PREFIX_MAP[prefix]
        new_name = safe_name(cn_name) + '.jpg'
        old_path = os.path.join(IMG_DIR, f)
        new_path = os.path.join(IMG_DIR, new_name)
        if old_path == new_path:
            continue
        if os.path.exists(new_path):
            print(f"SKIP (exists): {f} -> {new_name}")
            os.remove(old_path)  # remove duplicate
            print(f"  removed duplicate {f}")
            continue
        os.rename(old_path, new_path)
        renamed += 1
        print(f"OK: {f} -> {new_name}")
    else:
        print(f"UNKNOWN: {f}")

print(f"\nRenamed {renamed} files")
print(f"Total: {len([f for f in os.listdir(IMG_DIR) if f.endswith('.jpg')])}")
