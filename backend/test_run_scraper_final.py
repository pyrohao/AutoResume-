import asyncio
import sys
sys.path.insert(0, 'e:\\_AI项目研究\\AutoResume')

from backend.scraper import ShixiSengScraper, JobSearchParams, JobType


async def test_scraper():
    print("=" * 80)
    print("开始测试爬虫 - 搜索条件: 广州, 后端开发")
    print("=" * 80)
    
    # 构造搜索参数
    params = JobSearchParams(
        keyword="后端开发",
        city="广州",
        type=JobType.INTERN,
        page=1,
        max_items=3  # 只获取3个岗位用于测试
    )
    
    print(f"\n【构造请求参数】")
    print(f"  - 关键词: {params.keyword}")
    print(f"  - 城市: {params.city}")
    print(f"  - 类型: {params.type.value}")
    print(f"  - 页码: {params.page}")
    print(f"  - 最大获取数量: {params.max_items}")
    
    async with ShixiSengScraper() as scraper:
        from backend.scraper.url_builder import URLBuilder
        list_url = URLBuilder.build(params)
        print(f"\n【请求URL】\n  {list_url}")
        
        print("\n" + "=" * 80)
        print("开始爬取岗位信息（包含详细JD）")
        print("=" * 80)
        
        try:
            # 使用collect_jobs_with_details获取完整信息
            jobs = await scraper.collect_jobs_with_details(params)
            
            print(f"\n【成功获取 {len(jobs)} 个岗位信息】\n")
            
            for i, job in enumerate(jobs, 1):
                print("=" * 80)
                print(f"【岗位 {i}】")
                print("=" * 80)
                print(f"  岗位名称: {job.title}")
                print(f"  公司名称: {job.company}")
                print(f"  薪资: {job.salary}")
                print(f"  工作地点: {job.location}")
                print(f"  截止日期: {job.deadline}")
                print(f"  链接: {job.url}")
                print(f"\n  【职位描述】\n  {job.description}")
                print(f"\n  【任职要求】\n  {job.requirement}")
                print()
                
        except Exception as e:
            print(f"\n【错误】{e}")
            import traceback
            traceback.print_exc()
    
    print("=" * 80)
    print("测试完成")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(test_scraper())
