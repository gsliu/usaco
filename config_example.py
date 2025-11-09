# 数据库配置文件示例
# 复制此文件为 config.py 并修改为你的实际配置

DATABASE_CONFIG = {
    'host': 'localhost',         # 数据库主机地址
    'database': 'usaco_promotions',  # 数据库名称
    'user': 'root',              # 数据库用户名
    'password': ''               # 数据库密码（请修改为实际密码）
}

# 日志配置
LOG_LEVEL = 'INFO'
LOG_FILE = 'usaco_scraper.log'

# 爬虫配置
REQUEST_TIMEOUT = 30  # 请求超时时间（秒）
USER_AGENT = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
