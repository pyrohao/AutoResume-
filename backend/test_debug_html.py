import asyncio
import sys
sys.path.insert(0, 'e:\\_AI项目研究\\AutoResume')

from backend.scraper import ShixiSengScraper, JobSearchParams, JobType


async def debug_html():
    print("=" * 80)
    print("调试HTML结构")
    print("=" * 80)
    
    params = JobSearchParams(
        keyword="后端开发",
        city="广州",
        type=JobType.INTERN,
        page=1,
        max_items=5
    )
    
    async with ShixiSengScraper() as scraper:
        from backend.scraper.url_builder import URLBuilder
        list_url = URLBuilder.build(params)
        print(f"\n请求URL: {list_url}")
        
        html = await scraper.fetch_page(list_url)
        print(f"HTML长度: {len(html)} 字符")
        
        # 保存HTML到文件以便分析
        with open('debug_page.html', 'w', encoding='utf-8') as f:
            f.write(html)
        print("HTML已保存到 debug_page.html")
        
        # 使用BeautifulSoup分析
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "lxml")
        
        # 检查当前选择器
        print("\n" + "=" * 80)
        print("检查当前选择器: .intern-wrap.intern-item")
        print("=" * 80)
        job_items = soup.select(".intern-wrap.intern-item")
        print(f"找到 {len(job_items)} 个元素")
        
        # 尝试其他可能的选择器
        print("\n" + "=" * 80)
        print("尝试其他可能的选择器")
        print("=" * 80)
        
        selectors_to_try = [
            ".intern-item",
            ".intern-wrap",
            "[class*='intern']",
            ".job-item",
            ".position-item",
            ".list-item",
            ".job-list .item",
            ".position-list .item",
        ]
        
        for selector in selectors_to_try:
            elements = soup.select(selector)
            if elements:
                print(f"  ✓ '{selector}' -> 找到 {len(elements)} 个元素")
            else:
                print(f"  ✗ '{selector}' -> 未找到")
        
        # 查找包含"后端"或"开发"的元素
        print("\n" + "=" * 80)
        print("查找包含岗位信息的元素")
        print("=" * 80)
        
        # 查找所有链接
        all_links = soup.find_all('a', href=True)
        print(f"\n页面中共有 {len(all_links)} 个链接")
        
        # 查找包含实习相关关键词的链接
        intern_links = []
        for link in all_links:
            href = link.get('href', '')
            text = link.get_text(strip=True)
            if '/intern/' in href or 'shixiseng.com/intern' in href:
                intern_links.append((text[:50], href))
        
        print(f"\n找到 {len(intern_links)} 个实习岗位相关链接（前10个）:")
        for text, href in intern_links[:10]:
            print(f"  - {text} -> {href}")


if __name__ == "__main__":
    asyncio.run(debug_html())
