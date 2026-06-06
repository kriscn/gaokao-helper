#!/usr/bin/env python3
"""初始化数据库 — 建表。"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import init_db

if __name__ == "__main__":
    init_db()
    print(f"[OK] 数据库初始化完成")
