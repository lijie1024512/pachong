# 爬虫项目

## 使用说明

1. 进入爬虫目录：
   ```bash
   cd /e/git/pachong/novel_scraper/spiders
   ```

2. 运行爬虫：
   ```bash
   uv run scrapy crawl biqqcc
   ```

## 项目结构

- `novel_scraper/`: 主要的爬虫代码目录
- `novel_scraper/spiders/`: 爬虫脚本目录
- `novel_scraper/items.py`: 数据模型定义
- `novel_scraper/settings.py`: 爬虫配置文件
- `scrapy.cfg`: Scrapy 项目配置文件