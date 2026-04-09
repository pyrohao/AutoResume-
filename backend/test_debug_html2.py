import asyncio
import sys
sys.path.insert(0, 'e:\\_AI项目研究\\AutoResume')

from backend.scraper import ShixiSengScraper, JobSearchParams, JobType


async def debug_html():
    print("=" * 80)
    print("调试HTML结构 - 分析岗位列表")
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
        
        # 使用BeautifulSoup分析
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "lxml")
        
        # 查找包含"实习"或"工程师"等关键词的文本
        import re
        
        print("\n" + "=" * 80)
        print("查找包含'后端'或'Java'等关键词的元素")
        print("=" * 80)
        
        # 查找所有包含特定文本的元素
        keywords = ['后端', 'Java', 'Python', '开发', '工程师', '实习']
        found_elements = []
        
        for elem in soup.find_all(text=re.compile('|'.join(keywords))):
            parent = elem.parent
            if parent.name in ['a', 'span', 'div', 'p', 'h1', 'h2', 'h3', 'h4']:
                found_elements.append((parent.name, elem.strip()[:50], parent.get('class'), parent.get('href')))
        
        print(f"\n找到 {len(found_elements)} 个包含关键词的元素（显示前20个）:")
        for tag, text, classes, href in found_elements[:20]:
            print(f"  <{tag}> class={classes} href={href}: {text}")
        
        # 查找所有div并检查其类名
        print("\n" + "=" * 80)
        print("查找所有包含'intern'或'job'的div类名")
        print("=" * 80)
        
        div_classes = set()
        for div in soup.find_all('div'):
            classes = div.get('class')
            if classes:
                class_str = ' '.join(classes)
                if 'intern' in class_str.lower() or 'job' in class_str.lower():
                    div_classes.add(class_str)
        
        print(f"\n找到 {len(div_classes)} 个相关div类名:")
        for cls in sorted(div_classes):
            count = len(soup.find_all('div', class_=cls.split()))
            print(f"  .{cls.replace(' ', '.')} -> {count} 个元素")
        
        # 查找所有a标签的href包含/intern/的
        print("\n" + "=" * 80)
        print("查找所有岗位详情链接")
        print("=" * 80)
        
        intern_links = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            if '/intern/' in href:
                text = a.get_text(strip=True)
                intern_links.append((text[:60], href))
        
        print(f"\n找到 {len(intern_links)} 个岗位链接（显示前10个）:")
        for text, href in intern_links[:10]:
            print(f"  {text}")
            print(f"    -> {href}")


if __name__ == "__main__":
    asyncio.run(debug_html())
