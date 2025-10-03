import scrapy
from novel_scraper.items import NovelScraperItem
import os
import re


class BiqqccSpider(scrapy.Spider):
    name = 'biqqcc'
    allowed_domains = ['biqq.cc']
    start_urls = ['https://www.biqq.cc/157/157964/']
    
    custom_settings = {
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'ROBOTSTXT_OBEY': False,
        'DOWNLOAD_DELAY': 1,
        # 多开可注释，
        'CONCURRENT_REQUESTS': 1,  # 设置并发请求数为1，确保顺序处理
        'CONCURRENT_REQUESTS_PER_DOMAIN': 1,  # 每个域名的并发请求数为1
        'RANDOMIZE_DOWNLOAD_DELAY': False,  # 禁用下载延迟随机化
    }

    def parse(self, response):
        # 获取小说标题
        novel_title = response.css('div.info h1::text').get()
        if not novel_title:
            novel_title = response.css('h1::text').get()
        if not novel_title:
            novel_title = response.css('div.mulu h2 a::text').get()  # 从章节列表标题中获取
        if not novel_title:
            novel_title = 'Unknown_Novel'
        
        # 清理文件名中的非法字符
        novel_title = re.sub(r'[\\/:*?"<>|]', '_', novel_title).strip()
        
        # 创建小说目录
        novel_dir = os.path.join('小说库', novel_title)
        os.makedirs(novel_dir, exist_ok=True)
        
        # 只获取章节列表里的小说章节，排除"最新章节"部分
        # 找到包含"章节列表"的div，然后获取其中的所有章节链接
        chapter_divs = response.css('div.mulu')
        chapters = []
        for div in chapter_divs:
            if '章节列表' in div.css('h2').get():
                chapters = div.css('ul li a')
                break
        
        # 如果没有找到包含"章节列表"的div，则获取所有章节链接
        if not chapters:
            chapters = response.css('div.mulu ul li a')
            
        # 打印找到的章节数量用于调试
        self.log(f'Found {len(chapters)} chapters for novel: {novel_title}')
        
        # 按照页面顺序处理章节
        for idx, chapter in enumerate(chapters, start=1):
            chapter_title = chapter.css('::text').get()
            chapter_url = response.urljoin(chapter.css('::attr(href)').get())
            
            # 跳过无效章节
            if not chapter_title or not chapter_url:
                continue
                
            # 传递小说标题和目录信息到下一个请求
            yield scrapy.Request(
                url=chapter_url,
                callback=self.parse_chapter,
                meta={
                    'novel_title': novel_title,
                    'novel_dir': novel_dir,
                    'chapter_title': chapter_title,
                    'chapter_index': idx  # 添加章节索引
                }
            )

    def parse_chapter(self, response):
        novel_title = response.meta['novel_title']
        novel_dir = response.meta['novel_dir']
        chapter_title = response.meta['chapter_title']
        chapter_index = response.meta['chapter_index']
        
        # 提取正文内容 - 尝试多种选择器
        content_parts = response.css('#chaptercontent p::text').getall()
        
        # 如果没有找到内容，尝试其他选择器
        if not content_parts:
            content_parts = response.css('.content p::text').getall()
            
        # 再次尝试其他可能的选择器
        if not content_parts:
            content_parts = response.css('p::text').getall()
        
        # 过滤掉版权信息和免责声明
        filtered_content_parts = []
        for part in content_parts:
            # 过滤掉包含版权信息的内容
            if not any(keyword in part for keyword in ['本站所有小说', '版权', '小说由网友上传', '立即予以处理', 'Copyright']):
                filtered_content_parts.append(part)
        
        content = '\n'.join(filtered_content_parts)
        
        # 查找分页链接 - 改进的分页检测逻辑
        pagination_links = response.css('#linkpager a::attr(href)').getall()
        
        # 如果没找到标准分页链接，尝试其他可能的分页元素
        if not pagination_links:
            pagination_links = response.css('.page a::attr(href)').getall()
        if not pagination_links:
            pagination_links = response.css('.pagination a::attr(href)').getall()
        
        # 清理章节标题中的非法字符
        safe_chapter_title = re.sub(r'[\\/:*?"<>|]', '_', chapter_title).strip()
        
        # 生成文件名
        filename = os.path.join(novel_dir, f'{chapter_index:04d}_{safe_chapter_title}.txt')
        
        # 保存第一页内容
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        
        self.log(f'Saved first page of chapter {chapter_index}: {filename}')
        
        # 处理分页 - 使用页面上实际存在的分页链接
        if pagination_links:
            # 如果页面上有分页链接，则使用这些链接
            for page_idx, page_link in enumerate(pagination_links, start=2):
                page_url = response.urljoin(page_link) if not page_link.startswith('http') else page_link
                yield scrapy.Request(
                    url=page_url,
                    callback=self.parse_chapter_page,
                    meta={
                        'filename': filename,
                        'page_index': page_idx,
                        'novel_title': novel_title,
                        'chapter_title': chapter_title,
                        'chapter_index': chapter_index
                    },
                    errback=self.handle_page_error  # 处理页面不存在的错误
                )
        else:
            # 如果没有分页链接，尝试构造分页URL（但只构造第2页）
            current_url = response.url
            if '.html' in current_url and '_' not in current_url:
                # 对于形如 https://www.biqq.cc/157/157964/88083928.html 的URL
                # 构造分页链接 https://www.biqq.cc/157/157964/88083928_2.html
                base_url = current_url.replace('.html', '')
                page_url = f"{base_url}_2.html"
                
                yield scrapy.Request(
                    url=page_url,
                    callback=self.parse_chapter_page,
                    meta={
                        'filename': filename,
                        'page_index': 2,
                        'novel_title': novel_title,
                        'chapter_title': chapter_title,
                        'chapter_index': chapter_index
                    },
                    errback=self.handle_page_error  # 处理页面不存在的错误
                )
        
        # 返回item
        item = NovelScraperItem()
        item['title'] = novel_title
        item['chapter_title'] = chapter_title
        item['content'] = content
        yield item

    def parse_chapter_page(self, response):
        filename = response.meta['filename']
        page_index = response.meta['page_index']
        novel_title = response.meta['novel_title']
        chapter_title = response.meta['chapter_title']
        chapter_index = response.meta['chapter_index']
        
        # 检查响应状态码，如果不是200则说明页面不存在
        if response.status != 200:
            self.log(f'Page {page_index} not found (status {response.status}) for chapter {chapter_index}, stopping pagination')
            return
        
        # 提取分页内容 - 改进内容提取逻辑
        content_parts = response.css('#chaptercontent p::text').getall()
        if not content_parts:
            content_parts = response.css('.content p::text').getall()
        if not content_parts:
            content_parts = response.css('p::text').getall()
            
        # 过滤掉版权信息和免责声明
        filtered_content_parts = []
        for part in content_parts:
            # 过滤掉包含版权信息的内容
            if not any(keyword in part for keyword in ['本站所有小说', '版权', '小说由网友上传', '立即予以处理', 'Copyright']):
                filtered_content_parts.append(part.strip())
        
        # 过滤掉空内容
        filtered_content_parts = [part for part in filtered_content_parts if part.strip()]
        content = '\n'.join(filtered_content_parts)
        
        # 如果内容为空，可能是页面不存在或没有内容
        if not content:
            self.log(f'No content found on page {page_index} for chapter {chapter_index}, stopping pagination')
            return
        
        # 追加到文件中
        with open(filename, 'a', encoding='utf-8') as f:
            f.write('\n\n')  # 添加分页分隔符
            f.write(content)
        
        self.log(f'Appended page {page_index} to file {filename} (content length: {len(content)})')
        
        # 继续检查是否还有更多分页（只处理下一页）
        pagination_links = response.css('#linkpager a::attr(href)').getall()
        if not pagination_links:
            pagination_links = response.css('.page a::attr(href)').getall()
        if not pagination_links:
            pagination_links = response.css('.pagination a::attr(href)').getall()
            
        # 查找下一页链接
        next_page_link = None
        for link in pagination_links:
            if str(page_index + 1) in link or f'_{page_index + 1}.html' in link:
                next_page_link = link
                break
        
        if next_page_link:
            next_page_url = response.urljoin(next_page_link) if not next_page_link.startswith('http') else next_page_link
            yield scrapy.Request(
                url=next_page_url,
                callback=self.parse_chapter_page,
                meta={
                    'filename': filename,
                    'page_index': page_index + 1,
                    'novel_title': novel_title,
                    'chapter_title': chapter_title,
                    'chapter_index': chapter_index
                },
                errback=self.handle_page_error  # 处理页面不存在的错误
            )

    def handle_page_error(self, failure):
        # 处理页面请求错误，通常是页面不存在
        request = failure.request
        self.log(f'Page not found or error occurred: {request.url}, stopping pagination for this chapter')
        # 不需要做其他处理，错误回调只是防止爬虫因为404等错误而停止