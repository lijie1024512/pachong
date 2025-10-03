import requests
from bs4 import BeautifulSoup

# 设置请求头，模拟浏览器访问
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

# 获取页面内容
url = "https://www.biqq.cc/157/157964/88083928.html"
response = requests.get(url, headers=headers)
response.encoding = 'utf-8'

# 解析HTML
soup = BeautifulSoup(response.text, 'html.parser')

# 查找分页相关的元素
print("查找包含'pager'的元素:")
pager_elements = soup.find_all(attrs={"id": lambda x: x and 'pager' in x.lower()})
for elem in pager_elements:
    print(elem)

print("\n查找包含'page'的元素:")
page_elements = soup.find_all(attrs={"id": lambda x: x and 'page' in x.lower()})
for elem in page_elements:
    print(elem)

print("\n查找所有链接元素:")
links = soup.find_all('a')
for link in links:
    href = link.get('href', '')
    if '_' in href and ('html' in href):
        print(f"可能的分页链接: {link}")

# 查找显示分页信息的文本:
all_strings = soup.find_all(string=True)
for s in all_strings:
    if s and isinstance(s, str) and '/' in s and '第' in s:
        print(f"分页文本: {s}")