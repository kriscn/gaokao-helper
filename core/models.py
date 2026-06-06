"""数据库模型 — 高考选校助手的核心数据结构。"""
import json
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Text, DateTime,
    ForeignKey, JSON, create_engine, UniqueConstraint
)
from sqlalchemy.orm import declarative_base, relationship, Session

from core.config import DB_PATH

Base = declarative_base()
engine = create_engine(f"sqlite:///{DB_PATH}", echo=False, connect_args={"timeout": 30})


# ─── 大学 ─────────────────────────────────────────────────
class University(Base):
    __tablename__ = "universities"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, index=True)           # 天津大学
    name_en = Column(String(200))                                    # Tianjin University
    alias = Column(String(100))                                      # 天大
    level_985 = Column(Integer, default=0)                           # 1=是 0=否
    level_211 = Column(Integer, default=0)
    level_dual = Column(Integer, default=0)                          # 双一流
    is_dual_first_class = Column(Integer, default=0)                 # 双一流A类
    province = Column(String(50))                                    # 天津市
    city = Column(String(50))                                        # 天津市
    website = Column(String(200))                                    # www.tju.edu.cn
    enrollment_website = Column(String(200))                         # zs.tju.edu.cn 本科招生
    graduate_website = Column(String(200))                           # yzb.tju.edu.cn 研究生招生
    employment_website = Column(String(200))                         # 就业质量报告页
    logo_url = Column(String(500))
    intro = Column(Text)                                             # 简介
    established_year = Column(Integer)                               # 1895
    notes = Column(Text)

    # ── 以下字段来自购买的天津商用数据集 ──
    university_code = Column(String(20))                             # 院校代码
    baoyan_rate = Column(Float)                                      # 保研率
    ruanke_grade = Column(String(10))                                # 软科评级
    ruanke_rank = Column(Integer)                                    # 软科排名
    city_level = Column(String(30))                                  # 城市水平(一线/二线...)
    affiliation = Column(String(50))                                 # 隶属单位(教育部/工信部/省属...)
    uni_type = Column(String(20))                                    # 类型(综合/理工/财经/师范...)
    ownership = Column(String(10))                                   # 公办/民办
    edu_level = Column(String(10))                                   # 本科/专科
    transfer_policy = Column(Text)                                   # 转专业政策
    master_count = Column(Integer)                                   # 全校硕士专业数
    master_majors = Column(Text)                                     # 全校硕士专业列表
    doctor_count = Column(Integer)                                   # 全校博士专业数
    doctor_majors = Column(Text)                                     # 全校博士专业列表
    enrollment_plan_url = Column(String(500))                        # 招生章程链接
    history_renamed = Column(String(100))                            # 更名合并转设历史
    uni_rank = Column(Integer)                                       # 院校排名

    # 关系
    departments = relationship("Department", back_populates="university", lazy="selectin")
    subject_evaluations = relationship("SubjectEvaluation", back_populates="university", lazy="selectin")
    employment_reports = relationship("EmploymentReport", back_populates="university", lazy="selectin")
    admission_scores = relationship("AdmissionScore", back_populates="university", lazy="selectin")

    @property
    def level_tags(self):
        tags = []
        if self.level_985:
            tags.append("985")
        if self.level_211:
            tags.append("211")
        if self.level_dual:
            tags.append("双一流")
        return "、".join(tags)

    def __repr__(self):
        return f"<University {self.name}>"


# ─── 学院 / 院系 ─────────────────────────────────────────
class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)                       # 智能与计算学部
    website = Column(String(200))                                    # 学院官网
    intro = Column(Text)

    university = relationship("University", back_populates="departments")
    professors = relationship("Professor", back_populates="department", lazy="selectin")
    undergrad_majors = relationship("UndergradMajor", back_populates="department", lazy="selectin")
    graduate_majors = relationship("GraduateMajor", back_populates="department", lazy="selectin")

    def __repr__(self):
        return f"<Dept {self.name}>"


# ─── 学科评估 ────────────────────────────────────────────
class SubjectEvaluation(Base):
    """教育部学科评估结果（第四轮 / 第五轮）。"""
    __tablename__ = "subject_evaluations"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities.id"), nullable=False, index=True)
    subject_name = Column(String(100), nullable=False)              # 计算机科学与技术
    round_number = Column(Integer, nullable=False)                  # 4 或 5
    grade = Column(String(5), nullable=False)                       # A+, A, A-, B+ ...
    year = Column(Integer)
    rank = Column(String(50))                                       # 全国第X名 / 前X%

    university = relationship("University", back_populates="subject_evaluations")

    __table_args__ = (
        UniqueConstraint("university_id", "subject_name", "round_number", name="uq_subject_eval"),
    )

    def __repr__(self):
        return f"<Eval {self.subject_name} {self.grade} ({self.round_number}轮)>"


# ─── 教授 / 导师 ─────────────────────────────────────────
class Professor(Base):
    __tablename__ = "professors"

    id = Column(Integer, primary_key=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True, index=True)
    name = Column(String(50), nullable=False)                        # 姓名
    title = Column(String(50))                                      # 教授 / 副教授 / 讲师
    is_doctoral_supervisor = Column(Integer, default=0)             # 博导
    is_master_supervisor = Column(Integer, default=0)              # 硕导
    research_directions = Column(Text)                              # 研究方向（逗号分隔）
    research_keywords = Column(JSON)                                # 关键词列表
    email = Column(String(200))
    personal_page = Column(String(500))                             # 个人主页
    industry_cooperation = Column(Text)                             # 校企合作 / 产业化项目
    profile_json = Column(JSON)                                     # 完整档案(教育/项目/论文等结构化数据)

    department = relationship("Department", back_populates="professors")

    def __repr__(self):
        return f"<Prof {self.name} {self.title}>"


# ─── 本科专业 ────────────────────────────────────────────
class UndergradMajor(Base):
    """本科招生专业 / 大类。"""
    __tablename__ = "undergrad_majors"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities.id"), nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    name = Column(String(100), nullable=False)                       # 智能与计算类
    category = Column(String(50))                                   # 大类 / 专业 / 试验班
    is_direct_enrollment = Column(Integer, default=1)              # 是否高考直接招生
    years = Column(Integer, default=4)                              # 学制
    intro = Column(Text)

    department = relationship("Department", back_populates="undergrad_majors")

    def __repr__(self):
        return f"<Major {self.name}>"


# ─── 研究生专业 ──────────────────────────────────────────
class GraduateMajor(Base):
    """硕 / 博招生专业。"""
    __tablename__ = "graduate_majors"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities.id"), nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    name = Column(String(100), nullable=False)
    degree_type = Column(String(20))                                 # 硕士 / 博士 / 直博 / 专硕
    research_directions = Column(Text)                               # 主要研究方向
    intro = Column(Text)

    department = relationship("Department", back_populates="graduate_majors")

    def __repr__(self):
        return f"<GradMajor {self.name} {self.degree_type}>"


# ─── 就业 / 保研数据 ─────────────────────────────────────
class EmploymentReport(Base):
    """毕业生就业质量报告关键数据（每年一份）。"""
    __tablename__ = "employment_reports"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities.id"), nullable=False, index=True)
    year = Column(Integer, nullable=False)                           # 2024
    total_undergrad = Column(Integer)                                # 本科毕业生总数
    employment_rate = Column(Float)                                  # 毕业去向落实率 %
    domestic_graduate_rate = Column(Float)                           # 国内深造率 %
    overseas_rate = Column(Float)                                    # 出国率 %
    baoyan_rate = Column(Float)                                      # 保研率 %
    baoyan_count = Column(Integer)                                   # 保研人数
    top_employers = Column(JSON)                                     # [{"name":"华为","count":202}, ...]
    industry_distribution = Column(JSON)                             # 行业分布
    report_url = Column(String(500))                                 # 报告原文链接
    notes = Column(Text)

    university = relationship("University", back_populates="employment_reports")

    __table_args__ = (
        UniqueConstraint("university_id", "year", name="uq_employment_year"),
    )

    def __repr__(self):
        return f"<Employment {self.year} 保研{self.baoyan_rate}%>"


# ─── 录取分数 ────────────────────────────────────────────
class AdmissionScore(Base):
    """各省历年录取分数和排名。"""
    __tablename__ = "admission_scores"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities.id"), nullable=False, index=True)
    province = Column(String(20), nullable=False)                    # 河南省
    year = Column(Integer, nullable=False)                           # 2025
    category = Column(String(20))                                    # 物理类 / 历史类 / 综合
    batch = Column(String(30))                                       # 本科一批 / 提前批
    major_name = Column(String(100))                                 # 具体专业（大类时可为空）
    major_group = Column(String(100))                                # 专业组名称（新高考招生单位）
    subject_requirement = Column(String(50))                         # 选科要求 e.g."物理+化学", "不限"
    planned_count = Column(Integer)                                  # 计划招生人数
    actual_count = Column(Integer)                                   # 实际录取人数
    min_score = Column(Integer)                                      # 最低分
    min_rank = Column(Integer)                                       # 最低位次
    avg_score = Column(Float)                                        # 平均分
    avg_rank = Column(Float)                                         # 平均位次
    max_score = Column(Integer)                                      # 最高分
    max_rank = Column(Integer)                                       # 最高位次
    score_line = Column(Integer)                                     # 批次线
    group_min_score = Column(Integer)                                # 专业组最低分（投档线）
    group_min_rank = Column(Integer)                                 # 专业组最低位次
    source = Column(String(20), default="manual")                    # 数据来源: manual / purchased / csv
    notes = Column(Text)                                             # 专业备注(中外合作/师范/定向等)

    university = relationship("University", back_populates="admission_scores")

    def __repr__(self):
        return f"<Score {self.province} {self.year} {self.min_score}>"


# ─── 爬虫配置 ────────────────────────────────────────────
class CrawlConfig(Base):
    """每个学校用什么爬虫脚本。"""
    __tablename__ = "crawl_configs"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities.id"), nullable=False, index=True)
    crawler_name = Column(String(50), default="generic")              # generic / tju / tsinghua ...
    notes = Column(Text)

    def __repr__(self):
        return "<CrawlConfig %s=%s>" % (self.university_id, self.crawler_name)


# ─── 爬虫运行日志 ─────────────────────────────────────────
class CrawlLog(Base):
    """每次爬虫运行记录。"""
    __tablename__ = "crawl_logs"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities.id"), nullable=False, index=True)
    crawler_name = Column(String(50))                                  # 用的哪个爬虫
    started_at = Column(DateTime, default=datetime.now)                # 开始时间
    finished_at = Column(DateTime)                                     # 结束时间
    status = Column(String(20), default="running")                     # running / success / failed
    majors_count = Column(Integer, default=0)                          # 抓到几个本科专业
    depts_count = Column(Integer, default=0)                           # 几个学院
    profs_count = Column(Integer, default=0)                           # 几个教师
    grad_count = Column(Integer, default=0)                            # 几个研究生专业
    error_message = Column(Text)

    def __repr__(self):
        return "<CrawlLog %s %s %s>" % (self.university_id, self.crawler_name, self.status)


# ─── 大学标签 ────────────────────────────────────────────
class UniversityTag(Base):
    """大学特色标签：选调生资格、校招重点校等。"""
    __tablename__ = "university_tags"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities.id"), nullable=False, index=True)
    tag = Column(String(50), nullable=False)                           # 选调生 / 国家电网校招 / 华为校招
    category = Column(String(20), default="recruitment")               # recruitment / feature

    def __repr__(self):
        return "<Tag %s=%s>" % (self.university_id, self.tag)


# ─── 高校招聘信息 ─────────────────────────────────────
class FacultyRecruitment(Base):
    """高校教师招聘 / 人才引进信息。"""
    __tablename__ = "faculty_recruitments"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)                          # 招聘标题
    department = Column(String(100))                                     # 招聘院系
    discipline = Column(String(100))                                     # 学科方向
    position = Column(String(100))                                       # 岗位类别（教授/副教授/讲师/博士后）
    requirements = Column(Text)                                          # 任职要求
    published_at = Column(String(50))                                    # 发布日期
    url = Column(String(500))                                            # 原文链接
    source_note = Column(Text)                                           # 备注
    created_at = Column(DateTime, default=datetime.now)

    university = relationship("University", lazy="selectin")

    def __repr__(self):
        return f"<Recruit {self.title}>"


# ─── 购买数据 — 大学维度表 ─────────────────────────────────
class UniversityPurchased(Base):
    """购买的天津录取数据集：大学维度（1036所）。"""
    __tablename__ = "universities_purchased"

    id = Column(Integer, primary_key=True)
    university_code = Column(String(20), unique=True, index=True)
    university_name = Column(String(100), index=True)
    uni_province = Column(String(20))
    uni_city = Column(String(50))
    city_level = Column(String(30))
    uni_tags = Column(String(100))                     # 院校标签（985/211/双一流...）
    uni_level = Column(String(200))                    # 院校水平（"原电力部直属/卓越工程师...")
    history_renamed = Column(String(100))               # 更名合并转设
    affiliation = Column(String(50))                    # 隶属单位
    uni_type = Column(String(20))                       # 类型（综合/理工/财经...）
    ownership = Column(String(10))                      # 公私性质
    edu_level = Column(String(10))                      # 本科/专科
    baoyan_rate = Column(Float)
    uni_rank = Column(Integer)
    transfer_policy = Column(Text)                      # 转专业情况
    master_count = Column(Integer)
    master_majors = Column(Text)
    doctor_count = Column(Integer)
    doctor_majors = Column(Text)
    enrollment_plan_url = Column(String(500))
    ruanke_grade = Column(String(10))
    ruanke_rank = Column(Integer)

    def __repr__(self):
        return f"<UnivPurchased {self.university_name}>"


# ─── 购买数据 — 专业维度表 ─────────────────────────────────
class MajorPurchased(Base):
    """购买的天津录取数据集：专业维度（每所大学的每个招生专业一条）。"""
    __tablename__ = "majors_purchased"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities_purchased.id"), index=True)
    major_code = Column(String(20))
    major_full_name = Column(String(200))
    major_name = Column(String(100), index=True)
    major_notes = Column(Text)
    subject_requirement = Column(String(50))
    major_level = Column(String(20))                    # 本科/专科
    discipline = Column(String(50))                     # 门类
    major_category = Column(String(50))                 # 专业类
    is_new = Column(String(10))
    major_level_tag = Column(String(50))                # 专业水平
    major_master = Column(String(200))                  # 本专业硕士点
    major_doctor = Column(String(200))                  # 本专业博士点

    university = relationship("UniversityPurchased", lazy="selectin")

    __table_args__ = (
        UniqueConstraint("university_id", "major_code", name="uq_major_purchased"),
    )

    def __repr__(self):
        return f"<MajorPurchased {self.major_name}>"


# ─── 购买数据 — 录取事实表 ─────────────────────────────────
class AdmissionDataPurchased(Base):
    """购买的天津录取数据集：录取事实表（12,100行）。
    每行是一个大学×专业×批次×年份的录取记录。
    """
    __tablename__ = "admission_data_purchased"

    id = Column(Integer, primary_key=True)
    university_id = Column(Integer, ForeignKey("universities_purchased.id"), index=True)
    major_id = Column(Integer, ForeignKey("majors_purchased.id"), index=True)

    # 招生计划属性
    student_type = Column(String(20))                    # 普通类
    year = Column(Integer, index=True)
    province = Column(String(20))
    subject_category = Column(String(20))
    batch = Column(String(30), index=True)
    plan_category = Column(String(50))
    planned_count = Column(Integer)
    years = Column(Integer)
    tuition = Column(Integer)
    group_majors = Column(Text)                          # 组内专业（冗余，方便展示）
    group_planned_count = Column(Integer)

    # 专业组级 2025
    g2025_admit_count = Column(Integer)
    g2025_min_score = Column(Integer)
    g2025_min_rank = Column(Integer)

    # 专业级 2025
    y2025_admit_count = Column(Integer)
    y2025_min_score = Column(Integer)
    y2025_min_rank = Column(Integer)
    y2025_avg_score = Column(Float)
    y2025_avg_rank = Column(Float)
    y2025_max_score = Column(Integer)
    y2025_max_rank = Column(Integer)

    # 专业级 2024
    y2024_admit_count = Column(Integer)
    y2024_min_score = Column(Integer)
    y2024_min_rank = Column(Integer)
    y2024_old_batch = Column(String(30))
    y2024_plan_result = Column(Integer)

    # 专业级 2023
    y2023_admit_count = Column(Integer)
    y2023_min_score = Column(Integer)
    y2023_min_rank = Column(Integer)
    y2023_old_batch = Column(String(30))
    y2023_plan_result = Column(Integer)

    # 关系（懒加载）
    university = relationship("UniversityPurchased", lazy="selectin")
    major = relationship("MajorPurchased", lazy="selectin")

    def __repr__(self):
        return f"<AdmData {self.university_id} major={self.major_id} {self.year}>"


# ─── 列名映射（英→中，用于界面展示）────────────────────────
PURCHASED_COLUMNS_CN = {
    "university_name": "院校名称",
    "major_full_name": "专业全称",
    "major_name": "专业名称",
    "batch": "批次",
    "subject_requirement": "选科要求",
    "planned_count": "计划人数",
    "years": "学制",
    "tuition": "学费",
    "discipline": "门类",
    "major_category": "专业类",
    "y2025_min_score": "2025最低分",
    "y2025_min_rank": "2025最低位次",
    "y2025_avg_score": "2025平均分",
    "y2025_avg_rank": "2025平均位次",
    "y2025_max_score": "2025最高分",
    "y2025_max_rank": "2025最高位次",
    "y2024_min_score": "2024最低分",
    "y2024_min_rank": "2024最低位次",
    "y2023_min_score": "2023最低分",
    "y2023_min_rank": "2023最低位次",
    "g2025_min_score": "2025专业组最低分",
    "g2025_min_rank": "2025专业组最低位次",
    "uni_city": "城市",
    "city_level": "城市水平",
    "uni_type": "院校类型",
    "ownership": "公私性质",
    "edu_level": "层次",
    "baoyan_rate": "保研率",
    "uni_tags": "院校标签",
    "uni_level": "院校水平",
    "ruanke_rank": "软科排名",
    "major_level_tag": "专业水平",
}


# ─── 数据库初始化 ─────────────────────────────────────────
def init_db():
    """创建所有表（幂等）。"""
    Base.metadata.create_all(engine)


def get_session():
    """获取数据库会话。"""
    return Session(engine)
