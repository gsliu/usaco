#!/usr/bin/env python3
"""
USACO USA Student Progress Scraper
爬取美国选手从Gold升Platinum和Platinum升Finalist的完整信息
"""

import requests
from bs4 import BeautifulSoup
import re
from typing import List, Dict, Set, Tuple
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class USACOScraper:
    """USACO比赛结果爬虫类 - 仅爬取美国选手"""
    
    BASE_URL = "http://usaco.org/current/data/"
    FINALISTS_BASE = "http://www.usaco.org/index.php?page="
    
    # 从2015年起的所有比赛
    CONTESTS = [
        # 2014-2015赛季
        {"year": 2015, "month": "jan", "name": "2015_jan"},
        {"year": 2015, "month": "feb", "name": "2015_feb"},
        {"year": 2015, "month": "open", "name": "2015_open"},
        {"year": 2015, "month": "dec", "name": "2015_dec"},
        
        # 2015-2016赛季
        {"year": 2016, "month": "jan", "name": "2016_jan"},
        {"year": 2016, "month": "feb", "name": "2016_feb"},
        {"year": 2016, "month": "open", "name": "2016_open"},
        {"year": 2016, "month": "dec", "name": "2016_dec"},
        
        # 2016-2017赛季
        {"year": 2017, "month": "jan", "name": "2017_jan"},
        {"year": 2017, "month": "feb", "name": "2017_feb"},
        {"year": 2017, "month": "open", "name": "2017_open"},
        {"year": 2017, "month": "dec", "name": "2017_dec"},
        
        # 2017-2018赛季
        {"year": 2018, "month": "jan", "name": "2018_jan"},
        {"year": 2018, "month": "feb", "name": "2018_feb"},
        {"year": 2018, "month": "open", "name": "2018_open"},
        {"year": 2018, "month": "dec", "name": "2018_dec"},
        
        # 2018-2019赛季
        {"year": 2019, "month": "jan", "name": "2019_jan"},
        {"year": 2019, "month": "feb", "name": "2019_feb"},
        {"year": 2019, "month": "open", "name": "2019_open"},
        {"year": 2019, "month": "dec", "name": "2019_dec"},
        
        # 2019-2020赛季
        {"year": 2020, "month": "jan", "name": "2020_jan"},
        {"year": 2020, "month": "feb", "name": "2020_feb"},
        {"year": 2020, "month": "open", "name": "2020_open"},
        {"year": 2020, "month": "dec", "name": "2020_dec"},
        
        # 2020-2021赛季
        {"year": 2021, "month": "jan", "name": "2021_jan"},
        {"year": 2021, "month": "feb", "name": "2021_feb"},
        {"year": 2021, "month": "open", "name": "2021_open"},
        {"year": 2021, "month": "dec", "name": "2021_dec"},
        
        # 2021-2022赛季
        {"year": 2022, "month": "jan", "name": "2022_jan"},
        {"year": 2022, "month": "feb", "name": "2022_feb"},
        {"year": 2022, "month": "open", "name": "2022_open"},
        {"year": 2022, "month": "dec", "name": "2022_dec"},
        
        # 2022-2023赛季
        {"year": 2023, "month": "jan", "name": "2023_jan"},
        {"year": 2023, "month": "feb", "name": "2023_feb"},
        {"year": 2023, "month": "open", "name": "2023_open"},
        {"year": 2023, "month": "dec", "name": "2023_dec"},
        
        # 2023-2024赛季
        {"year": 2024, "month": "jan", "name": "2024_jan"},
        {"year": 2024, "month": "feb", "name": "2024_feb"},
        {"year": 2024, "month": "open", "name": "2024_open"},
        {"year": 2024, "month": "dec", "name": "2024_dec"},
        
        # 2024-2025赛季
        {"year": 2025, "month": "jan", "name": "2025_jan"},
        {"year": 2025, "month": "feb", "name": "2025_feb"},
        {"year": 2025, "month": "open", "name": "2025_open"},
    ]
    
    # Finalists页面
    FINALISTS = [
        {"year": 2015, "page": "finalists15"},
        {"year": 2016, "page": "finalists16"},
        {"year": 2017, "page": "finalists17"},
        {"year": 2018, "page": "finalists18"},
        {"year": 2019, "page": "finalists19"},
        {"year": 2020, "page": "finalists20"},
        {"year": 2021, "page": "finalists21"},
        {"year": 2022, "page": "finalists22"},
        {"year": 2023, "page": "finalists23"},
        {"year": 2024, "page": "finalists24"},
        {"year": 2025, "page": "finalists25"},
    ]
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
    
    def get_gold_results_url(self, contest: Dict) -> str:
        """构建Gold升Platinum结果页面URL"""
        month = contest['month']
        year = str(contest['year'])[2:]  # 取后两位
        return f"{self.BASE_URL}{month}{year}_gold_results.html"
    
    def get_finalists_url(self, year_info: Dict) -> str:
        """构建Finalists页面URL"""
        return f"{self.FINALISTS_BASE}{year_info['page']}"
    
    def fetch_page(self, url: str) -> str:
        """获取网页内容"""
        try:
            logger.info(f"正在获取: {url}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            logger.error(f"获取页面失败: {url}, 错误: {e}")
            return None
    
    def parse_gold_promotions(self, html: str, contest: Dict) -> List[Dict]:
        """
        解析Gold升Platinum的数据（仅美国选手）
        
        返回格式:
        [
            {
                'name': '选手姓名',
                'graduation_year': 毕业年份,
                'score': 分数,
                'contest': '2023_jan'
            },
            ...
        ]
        """
        if not html:
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        promotions = []
        
        # 查找"Pre-College Participants (USA only)"部分
        usa_section_found = False
        tables = soup.find_all('table')
        
        for table in tables:
            # 检查表格前面的标题
            prev_element = table.find_previous(['h2', 'h3', 'p'])
            if prev_element and 'USA only' in prev_element.get_text():
                usa_section_found = True
                logger.info(f"找到USA-only部分")
            
            # 如果还没找到USA部分，检查表格内容是否只有USA
            rows = table.find_all('tr')
            for row in rows:
                cols = row.find_all('td')
                if len(cols) >= 4:
                    try:
                        country = cols[0].get_text(strip=True)
                        grad_year_text = cols[1].get_text(strip=True)
                        name = cols[2].get_text(strip=True)
                        score_text = cols[3].get_text(strip=True)
                        
                        # 只处理USA选手
                        if country != 'USA':
                            continue
                        
                        # 跳过表头和无效数据
                        if not score_text.isdigit() or not name:
                            continue
                        
                        graduation_year = None
                        if grad_year_text.isdigit():
                            graduation_year = int(grad_year_text)
                        
                        score = int(score_text)
                        
                        promotion = {
                            'name': name,
                            'graduation_year': graduation_year,
                            'score': score,
                            'contest': contest['name']
                        }
                        
                        promotions.append(promotion)
                        
                    except (ValueError, IndexError) as e:
                        continue
        
        logger.info(f"从 {contest['name']} 解析到 {len(promotions)} 条美国选手晋级记录")
        return promotions
    
    def parse_finalists(self, html: str, year: int) -> List[Dict]:
        """
        解析Finalists数据（仅美国选手）
        
        返回格式:
        [
            {
                'name': '选手姓名',
                'graduation_year': 毕业年份,
                'school_name': '学校名称',
                'state': '州'
            },
            ...
        ]
        """
        if not html:
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        finalists = []
        
        # 查找包含Finalists信息的表格
        # 表格格式: 毕业年份 | 姓名 | 学校 | 州
        tables = soup.find_all('table')
        
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cols = row.find_all('td')
                if len(cols) >= 4:
                    try:
                        grad_year_text = cols[0].get_text(strip=True)
                        name = cols[1].get_text(strip=True)
                        school = cols[2].get_text(strip=True)
                        state = cols[3].get_text(strip=True)
                        
                        # 验证数据有效性
                        if not grad_year_text.isdigit() or not name:
                            continue
                        
                        graduation_year = int(grad_year_text)
                        
                        # 简单的州验证（2-3个字母的大写缩写）
                        if not state or len(state) > 10:
                            state = None
                        
                        finalist = {
                            'name': name,
                            'graduation_year': graduation_year,
                            'school_name': school if school else None,
                            'state': state,
                            'year': year
                        }
                        
                        finalists.append(finalist)
                        
                    except (ValueError, IndexError) as e:
                        continue
        
        logger.info(f"从 {year} 年Finalists解析到 {len(finalists)} 条记录")
        return finalists
    
    def scrape_all_gold_promotions(self) -> Dict[str, List[Dict]]:
        """
        爬取所有Gold升Platinum数据
        返回: {contest_name: [promotions]}
        """
        all_promotions = {}
        
        for contest in self.CONTESTS:
            url = self.get_gold_results_url(contest)
            html = self.fetch_page(url)
            
            if html:
                promotions = self.parse_gold_promotions(html, contest)
                if promotions:
                    all_promotions[contest['name']] = promotions
            else:
                logger.warning(f"跳过比赛: {contest['name']}")
        
        total = sum(len(p) for p in all_promotions.values())
        logger.info(f"总共爬取到 {total} 条Gold升Platinum记录")
        return all_promotions
    
    def scrape_all_finalists(self) -> Dict[int, List[Dict]]:
        """
        爬取所有Finalists数据
        返回: {year: [finalists]}
        """
        all_finalists = {}
        
        for finalist_info in self.FINALISTS:
            url = self.get_finalists_url(finalist_info)
            html = self.fetch_page(url)
            
            if html:
                finalists = self.parse_finalists(html, finalist_info['year'])
                if finalists:
                    all_finalists[finalist_info['year']] = finalists
            else:
                logger.warning(f"跳过Finalists: {finalist_info['year']}")
        
        total = sum(len(f) for f in all_finalists.values())
        logger.info(f"总共爬取到 {total} 条Finalists记录")
        return all_finalists
    
    def scrape_all(self) -> Tuple[Dict, Dict]:
        """
        爬取所有数据
        返回: (gold_promotions_dict, finalists_dict)
        """
        logger.info("=" * 60)
        logger.info("开始爬取Gold升Platinum数据...")
        logger.info("=" * 60)
        gold_data = self.scrape_all_gold_promotions()
        
        logger.info("\n" + "=" * 60)
        logger.info("开始爬取Finalists数据...")
        logger.info("=" * 60)
        finalists_data = self.scrape_all_finalists()
        
        return gold_data, finalists_data


def main():
    """主函数 - 测试"""
    scraper = USACOScraper()
    gold_data, finalists_data = scraper.scrape_all()
    
    # 显示示例数据
    logger.info("\n" + "=" * 60)
    logger.info("Gold升Platinum示例数据:")
    for contest, promotions in list(gold_data.items())[:2]:
        logger.info(f"\n{contest}:")
        for promo in promotions[:3]:
            logger.info(f"  - {promo['name']} ({promo['graduation_year']}) - {promo['score']}分")
    
    logger.info("\n" + "=" * 60)
    logger.info("Finalists示例数据:")
    for year, finalists in finalists_data.items():
        logger.info(f"\n{year}年:")
        for finalist in finalists[:3]:
            logger.info(f"  - {finalist['name']} ({finalist['graduation_year']}) - "
                       f"{finalist['school_name']} ({finalist['state']})")


if __name__ == "__main__":
    main()
