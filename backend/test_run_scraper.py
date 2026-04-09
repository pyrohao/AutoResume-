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
        max_items=5  # 只获取5个岗位用于测试
    )
    
    print(f"\n【构造请求参数】")
    print(f"  - 关键词: {params.keyword}")
    print(f"  - 城市: {params.city}")
    print(f"  - 类型: {params.type.value}")
    print(f"  - 页码: {params.page}")
    print(f"  - 最大获取数量: {params.max_items}")
    
    async with ShixiSengScraper() as scraper:
        # 第一步：获取列表页并提取岗位链接
        print("\n" + "=" * 80)
        print("第一步：获取岗位列表和链接")
        print("=" * 80)
        
        from backend.scraper.url_builder import URLBuilder
        list_url = URLBuilder.build(params)
        print(f"\n【请求URL】\n  {list_url}")
        
        try:
            html = await scraper.fetch_page(list_url)
            print(f"\n【页面获取成功】HTML长度: {len(html)} 字符")
            
            # 提取岗位链接
            links = await scraper.extract_job_links(html)
            print(f"\n【提取到 {len(links)} 个岗位链接】")
            
            for i, link in enumerate(links[:5], 1):  # 只显示前5个
                print(f"  {i}. {link}")
            
            # 第二步：获取岗位详细信息
            print("\n" + "=" * 80)
            print("第二步：获取岗位详细信息 (JD)")
            print("=" * 80)
            
            # 从列表页提取基本信息
            jobs_from_list = await scraper.extract_job_details_from_list(html)
            print(f"\n【从列表页提取到 {len(jobs_from_list)} 个岗位基本信息】")
            
            # 获取详细页面信息
            for i, job in enumerate(jobs_from_list[:3], 1):  # 只获取前3个的详细信息
                print(f"\n{'─' * 60}")
                print(f"【岗位 {i}】")
                print(f"{'─' * 60}")
                print(f"  岗位名称: {job.title}")
                print(f"  公司名称: {job.company}")
                print(f"  薪资: {job.salary}")
                print(f"  工作地点: {job.location}")
                print(f"  截止日期: {job.deadline}")
                print(f"  链接: {job.url}")
                
                # 获取详细页面
                if job.url:
                    try:
                        detail_job = await scraper.fetch_job_detail(job.url)
                        print(f"\n  【详细JD信息】")
                        print(f"  职位描述: {detail_job.description[:200]}..." if len(detail_job.description) > 200 else f"  职位描述: {detail_job.description}")
                        print(f"  任职要求: {detail_job.requirement[:200]}..." if len(detail_job.requirement) > 200 else f"  任职要求: {detail_job.requirement}")
                    except Exception as e:
                        print(f"  获取详情失败: {e}")
            
            # 第三步：使用collect_jobs_with_details批量获取
            print("\n" + "=" * 80)
            print("第三步：使用 collect_jobs_with_details 批量获取完整信息")
            print("=" * 80)
            
            params.max_items = 2  # 只获取2个完整信息用于测试
            full_jobs = await scraper.collect_jobs_with_details(params)
            
            print(f"\n【成功获取 {len(full_jobs)} 个完整岗位信息】")
            
            for i, job in enumerate(full_jobs, 1):
                print(f"\n{'─' * 60}")
                print(f"【完整岗位信息 {i}】")
                print(f"{'─' * 60}")
                print(f"  岗位名称: {job.title}")
                print(f"  公司名称: {job.company}")
                print(f"  薪资: {job.salary}")
                print(f"  工作地点: {job.location}")
                print(f"  截止日期: {job.deadline}")
                print(f"  链接: {job.url}")
                print(f"\n  职位描述:\n  {job.description}")
                print(f"\n  任职要求:\n  {job.requirement}")
                
        except Exception as e:
            print(f"\n【错误】{e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("测试完成")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(test_scraper())
