# 应用配置
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "gaokao.db")

# 学科评估轮次
EVALUATION_ROUNDS = {
    5: "第五轮",
    4: "第四轮"
}

# 大学层次
UNIVERSITY_LEVELS = {
    "985": "985工程",
    "211": "211工程",
    "双一流": "双一流建设高校",
}
