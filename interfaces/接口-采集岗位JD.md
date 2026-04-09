# 接口-采集岗位JD.md

## 基本信息

- **接口路径**: `/api/v1/jobs/collect`
- **请求方法**: `POST`
- **接口描述**: 采集实习僧岗位列表和详情信息

## 请求参数

### 请求体参数

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| keyword | string | 是 | 搜索关键词（如：后端开发） |
| city | string | 是 | 城市名称（如：广州） |
| type | string | 否 | 岗位类型：intern(实习)/campus(校招)，默认 intern |
| page | int | 否 | 页码，默认 1 |
| area | string | 否 | 行政区域（如：越秀区） |
| months | int | 否 | 实习月数：1-12 |
| days | int | 否 | 每周天数：1-7 |
| degree | string | 否 | 学历要求（如：本科） |
| official | string | 否 | 转正机会：entry/no/talk |
| enterprise | string | 否 | 企业筛选：空(不限)/famous(知名企业)/internet(互联网300强) |
| salary | string | 否 | 薪资范围，默认 -0（不限） |
| max_items | int | 否 | 最大采集数量，默认 20 |

### 请求示例

```json
{
  "keyword": "后端开发",
  "city": "广州",
  "type": "intern",
  "page": 1,
  "area": "越秀区",
  "months": 3,
  "days": 5,
  "degree": "本科",
  "official": "entry",
  "enterprise": "",
  "salary": "-0",
  "max_items": 20
}
```

## 响应参数

| 参数名 | 类型 | 说明 |
|--------|------|------|
| code | int | 状态码：200成功，400参数错误，500服务器错误 |
| message | string | 响应信息 |
| data | object | 响应数据 |
| data.total | int | 总岗位数 |
| data.jobs | array | 岗位列表 |
| data.jobs[].title | string | 岗位标题 |
| data.jobs[].company | string | 公司名称 |
| data.jobs[].salary | string | 薪资范围 |
| data.jobs[].location | string | 工作地点 |
| data.jobs[].requirement | string | 任职要求 |
| data.jobs[].description | string | 职位描述 |
| data.jobs[].deadline | string | 截止日期 |
| data.jobs[].url | string | 详情页链接 |
| data.page | int | 当前页码 |
| data.total_pages | int | 总页数 |

### 响应示例

```json
{
  "code": 200,
  "message": "采集成功",
  "data": {
    "total": 100,
    "jobs": [
      {
        "title": "后端开发实习生",
        "company": "某科技有限公司",
        "salary": "150-200/天",
        "location": "广州市越秀区",
        "requirement": "本科及以上学历，熟悉Python",
        "description": "负责公司后端服务开发",
        "deadline": "2026-04-30",
        "url": "/intern/inn_abc123"
      }
    ],
    "page": 1,
    "total_pages": 5
  }
}
```

## 错误码

| 错误码 | 说明 |
|--------|------|
| 200 | 成功 |
| 400 | 参数错误（缺少必填参数或参数格式错误） |
| 500 | 服务器错误（网络请求失败或解析错误） |

## CSS选择器映射

| 字段 | CSS选择器 |
|------|-----------|
| 职位描述 | `.job_detail[style*="pre-wrap"]` |
| 任职要求 | `.job_til + .custom_font` |
| 截止日期 | `.cor-job .custom_font` |
| 工作地点 | `.job_city .com_position` |
| 岗位标题 | `.job-header .job-title` |
| 薪资 | `.job_money cutom_font` |
| 岗位链接 | `.cor-job .job_detail a[href]` |
