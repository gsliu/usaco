# USACO Student Progress Tracker - Web UI

## 功能特性

### 🥇 Gold to Platinum 标签页
- **数据展示**: 显示所有Gold升Platinum的晋级记录
- **多维度筛选**:
  - 比赛年份 (Contest Year)
  - 比赛月份 (Jan, Feb, Open, Dec)
  - 毕业年份 (Graduation Year)
  - 分数范围 (Score Range)
  - 州 (State)
- **搜索功能**: 按选手名字搜索
- **统计信息**: 总记录数、学生数、平均分、最高分
- **选手详情**: 点击选择学生查看完整历史记录

### 🏆 Finalists 标签页
- **数据展示**: 显示所有USACO Finalists
- **筛选功能**:
  - Finalist年份
  - 毕业年份
  - 州
- **按年份分组**: 每年的Finalists分开显示
- **统计信息**: 总人数、各年度人数
- **选手详情**: 查看Finalist的完整晋级历史

### 📊 选手详细信息
- 基本信息: 毕业年份、学校、州
- Finalist状态及年份
- 所有晋级记录及分数
- 分数趋势图表
- 统计数据: 总晋级次数、最高分、平均分

## 运行方法

### 启动Web UI
```bash
streamlit run app.py
```

或指定端口：
```bash
streamlit run app.py --server.port 8501
```

### 访问界面
浏览器会自动打开，或手动访问：
```
http://localhost:8501
```

## 使用说明

1. **启动应用**: 运行上述命令后，界面会在浏览器中打开

2. **切换标签页**: 点击顶部的标签在"Gold to Platinum"和"Finalists"之间切换

3. **筛选数据**: 
   - 使用左侧边栏的筛选器
   - 可以多选年份、月份、州等
   - 使用滑动条调整分数范围

4. **搜索选手**: 在搜索框中输入选手名字（支持部分匹配）

5. **查看详情**: 
   - 在下拉框中选择学生名字
   - 查看该学生的完整历史记录和统计信息

6. **数据刷新**: 页面会缓存5分钟，可以点击右上角的菜单 → "Rerun" 强制刷新

## 技术栈

- **Streamlit**: Python Web框架，快速构建数据应用
- **Pandas**: 数据处理和分析
- **MySQL Connector**: 数据库连接
- **Python 3.x**: 编程语言

## 配置

数据库配置在 `app.py` 中的 `DatabaseConnection` 类：
```python
DatabaseConnection(
    host='localhost',
    database='usaco_promotions',
    user='root',
    password=''
)
```

如需修改，编辑 `app.py` 第516行附近的配置。

## 注意事项

1. 确保MySQL数据库正在运行
2. 确保已经运行 `python main.py --scrape` 导入数据
3. 首次启动可能需要几秒钟加载数据
4. 数据会被缓存5分钟以提高性能
