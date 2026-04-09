from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class JobType(str, Enum):
    INTERN = "intern"
    CAMPUS = "campus"


class OfficialType(str, Enum):
    ENTRY = "entry"
    NO = "no"
    TALK = "talk"


class EnterpriseType(str, Enum):
    EMPTY = ""
    FAMOUS = "famous"
    INTERNET = "internet"


class JobSearchParams(BaseModel):
    keyword: str = Field(..., description="搜索关键词")
    city: str = Field(..., description="城市名称")
    type: JobType = Field(default=JobType.INTERN, description="岗位类型")
    page: int = Field(default=1, ge=1, description="页码")
    area: Optional[str] = Field(default=None, description="行政区域")
    months: Optional[int] = Field(default=None, ge=1, le=12, description="实习月数")
    days: Optional[int] = Field(default=None, ge=1, le=7, description="每周天数")
    degree: Optional[str] = Field(default=None, description="学历要求")
    official: OfficialType = Field(default=OfficialType.ENTRY, description="转正机会")
    enterprise: EnterpriseType = Field(default=EnterpriseType.EMPTY, description="企业筛选")
    salary: str = Field(default="-0", description="薪资范围")
    max_items: int = Field(default=20, ge=1, description="最大采集数量")


class JobDetail(BaseModel):
    title: str = Field(default="", description="岗位标题")
    company: str = Field(default="", description="公司名称")
    salary: str = Field(default="", description="薪资范围")
    location: str = Field(default="", description="工作地点")
    requirement: str = Field(default="", description="任职要求")
    description: str = Field(default="", description="职位描述")
    deadline: str = Field(default="", description="截止日期")
    url: str = Field(default="", description="详情页链接")


class JobListResponse(BaseModel):
    total: int = Field(default=0, description="总岗位数")
    jobs: List[JobDetail] = Field(default_factory=list, description="岗位列表")
    page: int = Field(default=1, description="当前页码")
    total_pages: int = Field(default=0, description="总页数")


class CollectResponse(BaseModel):
    code: int = Field(default=200, description="状态码")
    message: str = Field(default="", description="响应信息")
    data: Optional[JobListResponse] = Field(default=None, description="响应数据")
