import scrapy
from scrapy.crawler import CrawlerProcess
import os
import re

class TestBiqqccSpider(scrapy.Spider):
    name = 'test_biqqcc'
    allowed_domains = ['biqq.cc']
    start_urls = ['https://www.biqq.cc/157/157964/88083928.html']  # 测试第一章
    
    custom_settings = {
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'ROBOTSTXT_OBEY': False,
        'DOWNLOAD_DELAY': 1,
        'CONCURRENT_REQUESTS': 1,
        'CONCURRENT_REQUESTS_PER_DOMAIN': 1,
        'RANDOMIZE_DOWNLOAD_DELAY': False,
    }

    def parse(self, response):
        # 创建测试目录
        novel_dir = os.path.join('测试小说')
        os.makedirs(novel_dir, exist_ok=True)
        
        # 提取章节标题
        chapter_title = "第一章 山边小村"
        chapter_index = 1
        
        # 提取正文内容
        content = '\n'.join(response.css('#chaptercontent p::text').getall())
        if not content:
            content = '\n'.join(response.css('.content p::text').getall())
        if not content:
            content = '\n'.join(response.css('p::text').getall())
        
        # 查找分页链接 - 改进的分页检测逻辑
        pagination_links = response.css('#linkpager a::attr(href)').getall()
        
        # 如果没找到标准分页链接，尝试其他可能的分页元素
        if not pagination_links:
            pagination_links = response.css('.page a::attr(href)').getall()
        if not pagination_links:
            pagination_links = response.css('.pagination a::attr(href)').getall()
        
        # 检查页面URL是否有分页模式，如果有则生成分页链接
        current_url = response.url
        if '_' not in current_url and '.html' in current_url:
            # 生成可能的分页链接
            base_url = current_url.replace('.html', '')
            # 添加常见的分页链接
            for i in range(2, 11):  # 假设最多10页
                pagination_links.append(f"{base_url}_{i}.html")
        
        # 清理章节标题中的非法字符
        safe_chapter_title = re.sub(r'[\\/:*?"<>|]', '_', chapter_title).strip()
        
        # 生成文件名
        filename = os.path.join(novel_dir, f'{chapter_index:04d}_{safe_chapter_title}.txt')
        
        if pagination_links:
            # 如果有分页，先保存第一页内容，然后请求后续页面
            # 保存第一页内容
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(content)
            
            self.log(f'Saved first page of chapter {chapter_index}: {filename}')
            
            # 请求第二页（通常是 _2.html 格式）
            page_requested = False
            for page_idx, page_link in enumerate(pagination_links, start=2):
                # 特殊处理 _2.html 格式的链接
                if '_2.html' in page_link or str(page_idx) in page_link:
                    page_url = response.urljoin(page_link) if not page_link.startswith('http') else page_link
                    yield scrapy.Request(
                        url=page_url,
                        callback=self.parse_chapter_page,
                        meta={
                            'filename': filename,
                            'page_index': page_idx,
                            'chapter_title': chapter_title,
                            'chapter_index': chapter_index
                        }
                    )
                    page_requested = True
                    break  # 只请求下一页
            
            # 如果没有找到标准分页链接，但URL符合模式，则直接构造第二页链接
            if not page_requested and '_' not in current_url and '.html' in current_url:
                second_page_url = current_url.replace('.html', '_2.html')
                yield scrapy.Request(
                    url=second_page_url,
                    callback=self.parse_chapter_page,
                    meta={
                        'filename': filename,
                        'page_index': 2,
                        'chapter_title': chapter_title,
                        'chapter_index': chapter_index
                    }
                )
        else:
            # 没有分页，直接保存
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(content)
            
            self.log(f'Saved file {filename}')

    def parse_chapter_page(self, response):
        filename = response.meta['filename']
        page_index = response.meta['page_index']
        chapter_title = response.meta['chapter_title']
        chapter_index = response.meta['chapter_index']
        
        # 提取分页内容
        content = '\n'.join(response.css('#chaptercontent p::text').getall())
        
        # 如果没有找到内容，尝试其他选择器
        if not content:
            content = '\n'.join(response.css('.content p::text').getall())
            
        # 再次尝试其他可能的选择器
        if not content:
            content = '\n'.join(response.css('p::text').getall())
        
        # 追加到文件中
        with open(filename, 'a', encoding='utf-8') as f:
            f.write('\n\n')  # 添加分页分隔符
            f.write(content)
        
        self.log(f'Appended page {page_index} to file {filename}')
        
        # 检查是否还有更多分页 - 改进的分页检测逻辑
        pagination_links = response.css('#linkpager a::attr(href)').getall()
        if not pagination_links:
            pagination_links = response.css('.page a::attr(href)').getall()
        if not pagination_links:
            pagination_links = response.css('.pagination a::attr(href)').getall()
            
        # 如果当前页是第2页，尝试生成第3页链接
        if page_index == 2 and not pagination_links:
            current_url = response.url
            if '_2.html' in current_url:
                next_page_url = current_url.replace('_2.html', '_3.html')
                yield scrapy.Request(
                    url=next_page_url,
                    callback=self.parse_chapter_page,
                    meta={
                        'filename': filename,
                        'page_index': page_index + 1,
                        'chapter_title': chapter_title,
                        'chapter_index': chapter_index
                    }
                )
        elif pagination_links:
            # 请求后续页面
            for page_link in pagination_links:
                # 只处理下一页链接
                if str(page_index + 1) in page_link or f'_{page_index + 1}.html' in page_link:
                    page_url = response.urljoin(page_link)
                    yield scrapy.Request(
                        url=page_url,
                        callback=self.parse_chapter_page,
                        meta={
                            'filename': filename,
                            'page_index': page_index + 1,
                            'chapter_title': chapter_title,
                            'chapter_index': chapter_index
                        }
                    )
                    break  # 只请求下一页

# 运行测试爬虫
if __name__ == '__main__':
    process = CrawlerProcess()
    process.crawl(TestBiqqccSpider)
    process.start()