import asyncio
import sys
sys.path.insert(0, 'e:\\_AI项目研究\\AutoResume')

from backend.scraper import ShixiSengScraper


async def debug_detail():
    print("=" * 80)
    print("调试详情页HTML结构")
    print("=" * 80)
    
    async with ShixiSengScraper() as scraper:
        # 获取一个详情页
        detail_url = "https://www.shixiseng.com/intern/inn_zui4rxqyfui4"
        print(f"\n请求URL: {detail_url}")
        
        html = await scraper.fetch_page(detail_url)
        print(f"HTML长度: {len(html)} 字符")
        
        # 保存HTML到文件以便分析
        with open('debug_detail.html', 'w', encoding='utf-8') as f:
            f.write(html)
        print("HTML已保存到 debug_detail.html")
        
        # 使用BeautifulSoup分析
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "lxml")
        
        # 查找岗位标题
        print("\n" + "=" * 80)
        print("查找岗位标题")
        print("=" * 80)
        
        title_selectors = [
            '.job-title',
            '.job-header h1',
            '.job-header .title',
            'h1',
            '.position-title',
            '.job-name',
        ]
        
        for selector in title_selectors:
            elem = soup.select_one(selector)
            if elem:
                print(f"  ✓ '{selector}' -> {elem.get_text(strip=True)}")
            else:
                print(f"  ✗ '{selector}' -> 未找到")
        
        # 查找公司名称
        print("\n" + "=" * 80)
        print("查找公司名称")
        print("=" * 80)
        
        company_selectors = [
            '.company-name',
            '.company-info .name',
            '.company-title',
            '.company',
        ]
        
        for selector in company_selectors:
            elem = soup.select_one(selector)
            if elem:
                print(f"  ✓ '{selector}' -> {elem.get_text(strip=True)}")
            else:
                print(f"  ✗ '{selector}' -> 未找到")
        
        # 查找职位描述
        print("\n" + "=" * 80)
        print("查找职位描述")
        print("=" * 80)
        
        desc_selectors = [
            '.job_detail',
            '.job-description',
            '.position-desc',
            '.description',
            '[class*="desc"]',
            '[class*="detail"]',
        ]
        
        for selector in desc_selectors:
            elem = soup.select_one(selector)
            if elem:
                text = elem.get_text(strip=True)[:100]
                print(f"  ✓ '{selector}' -> {text}...")
            else:
                print(f"  ✗ '{selector}' -> 未找到")
        
        # 查找所有包含特定文本的元素
        print("\n" + "=" * 80)
        print("查找包含'职位描述'、'任职要求'等关键词的元素")
        print("=" * 80)
        
        import re
        keywords = ['职位描述', '任职要求', '工作职责', '岗位要求']
        
        for keyword in keywords:
            print(f"\n  查找 '{keyword}':")
            for elem in soup.find_all(string=re.compile(keyword)):
                parent = elem.parent
                print(f"    <{parent.name}> class={parent.get('class')}: {elem.strip()[:50]}")


if __name__ == "__main__":
    asyncio.run(debug_detail())
