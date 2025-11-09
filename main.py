#!/usr/bin/env python3
"""
USACO USA Students Progress Tracker - 主程序
追踪美国选手从Gold到Platinum再到Finalist的完整路径
"""

import sys
import argparse
import logging
from scraper import USACOScraper
from database import DatabaseManager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('usaco_scraper.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def scrape_and_save(db_config: dict, dry_run: bool = False, clear_first: bool = False):
    """
    爬取数据并保存到数据库
    
    参数:
        db_config: 数据库配置字典
        dry_run: 是否为试运行（不保存到数据库）
        clear_first: 是否先清空数据库
    """
    # 1. 爬取数据
    logger.info("=" * 60)
    logger.info("开始爬取美国USACO选手数据...")
    logger.info("=" * 60)
    
    scraper = USACOScraper()
    gold_data, finalists_data = scraper.scrape_all()
    
    if not gold_data and not finalists_data:
        logger.error("未能爬取到任何数据，程序退出")
        return
    
    # 显示统计信息
    show_statistics(gold_data, finalists_data)
    
    if dry_run:
        logger.info("\n这是试运行模式，不会保存到数据库")
        return
    
    # 2. 保存到数据库
    logger.info("\n" + "=" * 60)
    logger.info("开始保存数据到MySQL数据库...")
    logger.info("=" * 60)
    
    db = DatabaseManager(**db_config)
    
    if not db.connect():
        logger.error("无法连接到数据库，程序退出")
        return
    
    try:
        # 清空数据库（如果需要）
        if clear_first:
            logger.info("\n正在清空数据库...")
            if db.clear_all_data():
                logger.info("数据库已清空")
            else:
                logger.error("清空数据库失败，程序退出")
                return
        
        # 继续保存数据
        # 保存Gold升Platinum数据
        if gold_data:
            gold_count = db.batch_upsert_gold_promotions(gold_data)
            logger.info(f"Gold升Platinum数据处理完成: {gold_count} 个学生")
        
        # 保存Finalists数据
        if finalists_data:
            finalists_count = db.batch_upsert_finalists(finalists_data)
            logger.info(f"Finalists数据处理完成: {finalists_count} 个学生")
        
        # 显示数据库统计
        stats = db.get_statistics()
        logger.info(f"\n数据库统计信息:")
        logger.info(f"  总学生数: {stats.get('total_students', 0)}")
        logger.info(f"  Finalists总数: {stats.get('total_finalists', 0)}")
        
        if stats.get('by_graduation_year'):
            logger.info(f"\n按毕业年份统计:")
            for item in stats['by_graduation_year']:
                logger.info(f"  {item['graduation_year']}年: {item['count']} 人")
        
        # 显示最高分学生
        logger.info("\n最高分学生（Top 10）:")
        top_students = db.get_top_scores(10)
        for i, student in enumerate(top_students, 1):
            logger.info(f"{i}. {student['name']} ({student['graduation_year']}) - "
                       f"{student['highest_score']}分")
        
        # 显示Finalists
        logger.info("\nFinalists统计:")
        finalist_counts = db.get_finalists_count()
        for year, count in sorted(finalist_counts.items()):
            logger.info(f"  {year}年: {count} 人")
        
    finally:
        db.disconnect()
    
    logger.info("\n数据爬取和保存完成！")


def show_statistics(gold_data: dict, finalists_data: dict):
    """显示爬取数据的统计信息"""
    
    # Gold升Platinum统计
    if gold_data:
        total_gold = sum(len(promotions) for promotions in gold_data.values())
        logger.info(f"\nGold升Platinum统计:")
        logger.info(f"  总记录数: {total_gold}")
        logger.info(f"  比赛数: {len(gold_data)}")
        
        logger.info(f"\n按比赛统计:")
        for contest, promotions in sorted(gold_data.items()):
            logger.info(f"  {contest}: {len(promotions)} 人")
    
    # Finalists统计
    if finalists_data:
        total_finalists = sum(len(finalists) for finalists in finalists_data.values())
        logger.info(f"\nFinalists统计:")
        logger.info(f"  总人数: {total_finalists}")
        
        for year, finalists in sorted(finalists_data.items()):
            logger.info(f"  {year}年: {len(finalists)} 人")


def query_data(db_config: dict, args):
    """查询数据库中的数据"""
    db = DatabaseManager(**db_config)
    
    if not db.connect():
        logger.error("无法连接到数据库")
        return
    
    try:
        if args.graduation_year:
            # 查询指定毕业年份
            logger.info(f"查询毕业年份为 {args.graduation_year} 的学生...")
            students = db.get_students_by_year(args.graduation_year)
            
            if students:
                logger.info(f"找到 {len(students)} 个学生:")
                for i, student in enumerate(students, 1):
                    finalist_years = student.get('finalist_years')
                    finalist_tag = f" [FINALIST: {finalist_years}]" if finalist_years else ""
                    logger.info(f"{i}. {student['name']}{finalist_tag}")
            else:
                logger.info("未找到学生")
        
        elif args.finalists:
            # 查询Finalists
            year = args.finalists if args.finalists != 'all' else None
            logger.info(f"查询Finalists{f' ({year}年)' if year else ''}...")
            
            finalists = db.get_finalists(year)
            
            if finalists:
                logger.info(f"找到 {len(finalists)} 个Finalists:")
                for i, student in enumerate(finalists, 1):
                    logger.info(f"{i}. {student['name']} ({student['graduation_year']}) - "
                              f"{student.get('school_name', 'N/A')} ({student.get('state', 'N/A')})")
            else:
                logger.info("未找到Finalists")
        
        elif args.top:
            # 查询最高分
            logger.info(f"查询最高分学生 (Top {args.top})...")
            students = db.get_top_scores(args.top)
            
            if students:
                for i, student in enumerate(students, 1):
                    logger.info(f"{i}. {student['name']} ({student['graduation_year']}) - "
                              f"{student['highest_gold_score']}分")
        
        else:
            # 显示统计信息
            stats = db.get_statistics()
            logger.info(f"数据库统计信息:")
            logger.info(f"  总学生数: {stats.get('total_students', 0)}")
            logger.info(f"  Finalists总数: {stats.get('total_finalists', 0)}")
            
            if stats.get('by_graduation_year'):
                logger.info(f"\n按毕业年份统计:")
                for item in stats['by_graduation_year']:
                    logger.info(f"  {item['graduation_year']}年: {item['count']} 人")
    
    finally:
        db.disconnect()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='USACO美国选手进度追踪系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 爬取数据并保存到数据库
  python main.py --scrape
  
  # 试运行（不保存到数据库）
  python main.py --scrape --dry-run
  
  # 查询2025届毕业生
  python main.py --query --graduation-year 2025
  
  # 查询所有Finalists
  python main.py --query --finalists all
  
  # 查询2024年Finalists
  python main.py --query --finalists 2024
  
  # 查询最高分Top 20
  python main.py --query --top 20
  
  # 指定数据库配置
  python main.py --scrape --host localhost --user root --password yourpass
        """
    )
    
    # 操作模式
    parser.add_argument('--scrape', action='store_true', help='爬取数据')
    parser.add_argument('--query', action='store_true', help='查询数据')
    parser.add_argument('--dry-run', action='store_true', help='试运行（不保存到数据库）')
    parser.add_argument('--clear', action='store_true', help='爬取前先清空数据库')
    
    # 查询参数
    parser.add_argument('--graduation-year', type=int, help='查询指定毕业年份的学生')
    parser.add_argument('--finalists', help='查询Finalists (指定年份或"all")')
    parser.add_argument('--top', type=int, help='查询最高分学生数量')
    
    # 数据库配置
    parser.add_argument('--host', default='localhost', help='数据库主机 (默认: localhost)')
    parser.add_argument('--database', default='usaco_promotions', help='数据库名称')
    parser.add_argument('--user', default='root', help='数据库用户名 (默认: root)')
    parser.add_argument('--password', default='', help='数据库密码')
    
    args = parser.parse_args()
    
    # 数据库配置
    db_config = {
        'host': args.host,
        'database': args.database,
        'user': args.user,
        'password': args.password
    }
    
    # 执行操作
    if args.scrape:
        scrape_and_save(db_config, args.dry_run, args.clear)
    elif args.query:
        query_data(db_config, args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
