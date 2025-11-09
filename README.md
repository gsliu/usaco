# USACO Gold to Platinum 晋级数据爬虫

这个项目用于爬取USACO（美国计算机奥林匹克竞赛）从2023年起所有从Gold级别晋级到Platinum级别的选手信息，并将数据存储到MySQL数据库中。

## 功能特点

- 爬取从2023年至今的所有比赛数据
- 提取选手姓名、毕业年份、分数、比赛信息
- 数据去重，避免重复插入
- 支持批量数据插入
- 提供数据查询功能
- 完整的日志记录

## 数据字段

每条晋级记录包含以下信息：
- **姓名** (name): 选手姓名
- **毕业年份** (graduation_year): 预计毕业年份
- **分数** (score): 比赛得分
- **比赛名称** (contest_name): 如 "2023 December"
- **比赛年份** (contest_year): 比赛举办年份
- **比赛月份** (contest_month): jan/feb/open/dec
- **国家** (country): 国家代码（如USA, CHN）
- **是否高中生** (is_precollege): 是否为高中生

## 环境要求

- Python 3.7+
- MySQL 5.7+ 或 8.0+

## 安装步骤

### 1. 克隆或下载代码

```bash
cd /Users/gliu298@cable.comcast.com/src/usaco
```

### 2. 安装Python依赖

```bash
pip install -r requirements.txt
```

依赖包包括：
- `requests`: HTTP请求库
- `beautifulsoup4`: HTML解析库
- `mysql-connector-python`: MySQL数据库连接器
- `lxml`: XML/HTML解析器

### 3. 创建MySQL数据库

首先登录MySQL：
```bash
mysql -u root -p
```

然后执行schema.sql创建数据库和表：
```bash
mysql -u root -p < schema.sql
```

或者在MySQL中直接执行：
```sql
SOURCE schema.sql;
```

## 使用方法

### 爬取数据并保存到数据库

```bash
# 使用默认配置（localhost, root, 无密码）
python main.py --scrape

# 指定数据库配置
python main.py --scrape --host localhost --user root --password yourpassword
```

### 试运行（不保存到数据库）

```bash
python main.py --scrape --dry-run
```

这会爬取数据并显示统计信息，但不会保存到数据库。适合用于测试。

### 查询数据

查询指定年份的晋级记录：
```bash
python main.py --query --year 2024
```

查询最高分选手：
```bash
# 查询Top 10
python main.py --query --top 10

# 查询Top 20
python main.py --query --top 20
```

查看数据库中的总记录数：
```bash
python main.py --query
```

## 项目结构

```
usaco/
├── schema.sql          # 数据库schema
├── scraper.py          # 爬虫模块
├── database.py         # 数据库操作模块
├── main.py             # 主程序
├── requirements.txt    # Python依赖
├── README.md           # 项目文档
└── usaco_scraper.log   # 日志文件（运行后生成）
```

## 代码说明

### scraper.py - 爬虫模块

`USACOScraper`类负责：
- 构建比赛结果页面URL
- 发送HTTP请求获取HTML内容
- 解析HTML提取选手信息
- 返回结构化数据

主要方法：
- `scrape_all_contests()`: 爬取所有比赛数据
- `parse_promotion_data()`: 解析HTML提取数据
- `fetch_page()`: 获取网页内容

### database.py - 数据库模块

`DatabaseManager`类负责：
- 管理MySQL数据库连接
- 插入晋级记录（支持批量插入）
- 查询数据
- 数据去重

主要方法：
- `insert_promotions_batch()`: 批量插入记录
- `get_promotions_by_year()`: 查询指定年份记录
- `get_top_scorers()`: 获取最高分选手

### main.py - 主程序

提供命令行界面，支持：
- 数据爬取
- 数据查询
- 统计信息显示
- 日志记录

## 数据示例

爬取到的数据示例：

```
姓名: Kevin Wang
毕业年份: 2024
分数: 1000
比赛: 2023 January
国家: USA
```

## 注意事项

1. **网络连接**: 确保能够访问 usaco.org 网站
2. **数据库权限**: 确保MySQL用户有创建数据库和表的权限
3. **编码问题**: 数据库使用 utf8mb4 编码，支持所有Unicode字符
4. **去重机制**: 使用 (name, contest_year, contest_month) 作为唯一索引
5. **日志文件**: 所有运行日志保存在 `usaco_scraper.log` 文件中

## 数据库查询示例

```sql
-- 查询所有满分选手
SELECT * FROM gold_to_platinum WHERE score = 1000 ORDER BY contest_year DESC;

-- 查询2024年的晋级记录
SELECT * FROM gold_to_platinum WHERE contest_year = 2024;

-- 按国家统计晋级人数
SELECT country, COUNT(*) as count 
FROM gold_to_platinum 
GROUP BY country 
ORDER BY count DESC;

-- 查询某个选手的所有记录
SELECT * FROM gold_to_platinum WHERE name LIKE '%Kevin%';

-- 按比赛统计
SELECT contest_name, COUNT(*) as count, AVG(score) as avg_score
FROM gold_to_platinum
GROUP BY contest_name
ORDER BY contest_year DESC, contest_month;
```

## 故障排除

### 连接数据库失败

1. 检查MySQL服务是否运行：
   ```bash
   # macOS
   brew services list
   
   # 启动MySQL
   brew services start mysql
   ```

2. 检查数据库用户名和密码是否正确

3. 确保数据库已创建：
   ```sql
   SHOW DATABASES;
   ```

### 爬取数据失败

1. 检查网络连接
2. 查看日志文件 `usaco_scraper.log` 了解详细错误信息
3. USACO网站可能临时不可用，稍后重试

### 依赖包安装失败

```bash
# 升级pip
pip install --upgrade pip

# 使用国内镜像源
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 扩展功能建议

可以考虑添加的功能：
1. 数据导出（CSV/Excel格式）
2. 数据可视化（图表展示）
3. 定期自动爬取（cron job）
4. Web界面查询
5. 邮件通知新晋级选手

## 许可证

本项目仅供学习和个人使用。爬取的数据来自USACO官方网站，请遵守网站使用条款。

## 联系方式

如有问题或建议，请创建Issue或Pull Request。

---

最后更新: 2024年11月
