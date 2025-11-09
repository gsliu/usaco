#!/usr/bin/env python3
"""
USACO Student Progress Tracker - Web UI
使用Streamlit构建的数据展示和分析界面
"""

import streamlit as st
import pandas as pd
import mysql.connector
from mysql.connector import Error
import logging
from typing import List, Dict, Tuple

# 配置页面
st.set_page_config(
    page_title="USACO Student Tracker",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseConnection:
    """数据库连接管理"""
    
    def __init__(self, host='localhost', database='usaco_promotions', 
                 user='root', password=''):
        self.host = host
        self.database = database
        self.user = user
        self.password = password
        self.connection = None
    
    def connect(self):
        """建立数据库连接"""
        try:
            if self.connection is None or not self.connection.is_connected():
                self.connection = mysql.connector.connect(
                    host=self.host,
                    database=self.database,
                    user=self.user,
                    password=self.password,
                    charset='utf8mb4',
                    collation='utf8mb4_unicode_ci'
                )
            return self.connection
        except Error as e:
            logger.error(f"Failed to connect to database: {e}")
            st.error(f"Database connection failed: {e}")
            return None
    
    def disconnect(self):
        """关闭数据库连接"""
        if self.connection and self.connection.is_connected():
            self.connection.close()


@st.cache_data(ttl=300)
def get_promotions_data(_db_conn) -> pd.DataFrame:
    """获取Gold to Platinum晋级数据"""
    query = """
        SELECT 
            s.id as student_id,
            s.name,
            s.graduation_year,
            s.school_name,
            s.state,
            gp.year as contest_year,
            gp.month as contest_month,
            gp.score
        FROM usa_students s
        JOIN gold_to_platinum gp ON s.id = gp.student_id
        ORDER BY gp.year DESC, gp.month, s.name
    """
    
    try:
        conn = _db_conn.connect()
        if conn:
            df = pd.read_sql(query, conn)
            # 创建比赛列
            df['contest'] = df['contest_year'].astype(str) + ' ' + df['contest_month']
            return df
    except Error as e:
        logger.error(f"Failed to fetch promotions data: {e}")
        st.error(f"Failed to load data: {e}")
    
    return pd.DataFrame()


@st.cache_data(ttl=300)
def get_finalists_data(_db_conn) -> pd.DataFrame:
    """获取Finalists数据"""
    query = """
        SELECT 
            s.id as student_id,
            s.name,
            s.graduation_year,
            s.school_name,
            s.state,
            f.year as finalist_year
        FROM usa_students s
        JOIN finalists f ON s.id = f.student_id
        ORDER BY f.year DESC, s.graduation_year, s.name
    """
    
    try:
        conn = _db_conn.connect()
        if conn:
            df = pd.read_sql(query, conn)
            return df
    except Error as e:
        logger.error(f"Failed to fetch finalists data: {e}")
        st.error(f"Failed to load data: {e}")
    
    return pd.DataFrame()


@st.cache_data(ttl=300)
def get_student_history(_db_conn, student_id: int) -> Tuple[Dict, pd.DataFrame, List[int]]:
    """获取学生的完整历史记录"""
    try:
        conn = _db_conn.connect()
        if not conn:
            return {}, pd.DataFrame(), []
        
        cursor = conn.cursor(dictionary=True)
        
        # 获取学生基本信息
        cursor.execute("""
            SELECT * FROM usa_students WHERE id = %s
        """, (student_id,))
        student_info = cursor.fetchone()
        
        # 获取所有晋级记录
        cursor.execute("""
            SELECT year, month, score 
            FROM gold_to_platinum 
            WHERE student_id = %s
            ORDER BY year, FIELD(month, 'Jan', 'Feb', 'Open', 'Dec')
        """, (student_id,))
        promotions = cursor.fetchall()
        promotions_df = pd.DataFrame(promotions)
        
        # 获取Finalist年份
        cursor.execute("""
            SELECT year FROM finalists WHERE student_id = %s ORDER BY year
        """, (student_id,))
        finalist_years = [row['year'] for row in cursor.fetchall()]
        
        cursor.close()
        
        return student_info, promotions_df, finalist_years
        
    except Error as e:
        logger.error(f"Failed to fetch student history: {e}")
        return {}, pd.DataFrame(), []


def show_promotions_tab(db_conn):
    """显示Gold to Platinum标签页"""
    st.header("🥇 Gold to Platinum Promotions")
    
    # 获取数据
    df = get_promotions_data(db_conn)
    
    if df.empty:
        st.warning("No promotion data available.")
        return
    
    # 侧边栏筛选
    st.sidebar.subheader("Filter Options")
    
    # 年份筛选
    years = sorted(df['contest_year'].unique(), reverse=True)
    selected_years = st.sidebar.multiselect(
        "Contest Year",
        options=years,
        default=years
    )
    
    # 月份筛选
    months = ['Jan', 'Feb', 'Open', 'Dec']
    available_months = [m for m in months if m in df['contest_month'].unique()]
    selected_months = st.sidebar.multiselect(
        "Contest Month",
        options=available_months,
        default=available_months
    )
    
    # 毕业年份筛选
    grad_years = sorted(df['graduation_year'].unique(), reverse=True)
    selected_grad_years = st.sidebar.multiselect(
        "Graduation Year",
        options=grad_years,
        default=grad_years[:5] if len(grad_years) > 5 else grad_years
    )
    
    # 分数范围筛选
    min_score, max_score = int(df['score'].min()), int(df['score'].max())
    score_range = st.sidebar.slider(
        "Score Range",
        min_value=min_score,
        max_value=max_score,
        value=(min_score, max_score)
    )
    
    # 州筛选
    states = sorted([s for s in df['state'].dropna().unique() if s])
    if states:
        selected_states = st.sidebar.multiselect(
            "State",
            options=['All'] + states,
            default=['All']
        )
    else:
        selected_states = ['All']
    
    # 应用筛选
    filtered_df = df[
        (df['contest_year'].isin(selected_years)) &
        (df['contest_month'].isin(selected_months)) &
        (df['graduation_year'].isin(selected_grad_years)) &
        (df['score'] >= score_range[0]) &
        (df['score'] <= score_range[1])
    ]
    
    if 'All' not in selected_states and states:
        filtered_df = filtered_df[filtered_df['state'].isin(selected_states)]
    
    # 搜索框
    search_name = st.text_input("🔍 Search by name", "", key="promotions_search")
    if search_name:
        filtered_df = filtered_df[
            filtered_df['name'].str.contains(search_name, case=False, na=False)
        ]
    
    # 显示统计信息
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Records", len(filtered_df))
    with col2:
        st.metric("Unique Students", filtered_df['student_id'].nunique())
    with col3:
        st.metric("Average Score", f"{filtered_df['score'].mean():.0f}")
    with col4:
        st.metric("Max Score", filtered_df['score'].max())
    
    st.markdown("---")
    
    # 显示数据表格
    display_df = filtered_df[['name', 'graduation_year', 'school_name', 'state', 
                               'contest', 'score']].copy()
    display_df.columns = ['Name', 'Grad Year', 'School', 'State', 'Contest', 'Score']
    
    # 使用dataframe显示，支持点击
    st.dataframe(
        display_df,
        use_container_width=True,
        height=500
    )
    
    # 选择学生查看详情
    st.markdown("---")
    st.subheader("Student Details")
    
    student_names = sorted(filtered_df['name'].unique())
    selected_student_name = st.selectbox(
        "Select a student to view details:",
        options=[''] + student_names,
        key="promotions_student_select"
    )
    
    if selected_student_name:
        student_row = filtered_df[filtered_df['name'] == selected_student_name].iloc[0]
        # Convert numpy.int64 to Python int
        show_student_details(db_conn, int(student_row['student_id']), student_row['name'])


def show_finalists_tab(db_conn):
    """显示Finalists标签页"""
    st.header("🏆 USACO Finalists")
    
    # 获取数据
    df = get_finalists_data(db_conn)
    
    if df.empty:
        st.warning("No finalist data available.")
        return
    
    # 侧边栏筛选
    st.sidebar.subheader("Filter Options")
    
    # 年份筛选
    years = sorted(df['finalist_year'].unique(), reverse=True)
    selected_years = st.sidebar.multiselect(
        "Finalist Year",
        options=years,
        default=years
    )
    
    # 毕业年份筛选
    grad_years = sorted(df['graduation_year'].unique(), reverse=True)
    selected_grad_years = st.sidebar.multiselect(
        "Graduation Year",
        options=grad_years,
        default=grad_years
    )
    
    # 州筛选
    states = sorted([s for s in df['state'].dropna().unique() if s])
    if states:
        selected_states = st.sidebar.multiselect(
            "State",
            options=['All'] + states,
            default=['All']
        )
    else:
        selected_states = ['All']
    
    # 应用筛选
    filtered_df = df[
        (df['finalist_year'].isin(selected_years)) &
        (df['graduation_year'].isin(selected_grad_years))
    ]
    
    if 'All' not in selected_states and states:
        filtered_df = filtered_df[filtered_df['state'].isin(selected_states)]
    
    # 搜索框
    search_name = st.text_input("🔍 Search by name", "", key="finalists_search")
    if search_name:
        filtered_df = filtered_df[
            filtered_df['name'].str.contains(search_name, case=False, na=False)
        ]
    
    # 显示统计信息
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Finalists", len(filtered_df))
    with col2:
        st.metric("Unique Students", filtered_df['student_id'].nunique())
    with col3:
        year_counts = filtered_df.groupby('finalist_year').size()
        if not year_counts.empty:
            st.metric(f"{year_counts.index[-1]} Finalists", year_counts.iloc[-1])
    
    st.markdown("---")
    
    # 按年份分组显示
    for year in sorted(filtered_df['finalist_year'].unique(), reverse=True):
        year_df = filtered_df[filtered_df['finalist_year'] == year]
        
        with st.expander(f"📅 {year} Finalists ({len(year_df)} students)", expanded=(year == years[0])):
            display_df = year_df[['name', 'graduation_year', 'school_name', 'state']].copy()
            display_df.columns = ['Name', 'Grad Year', 'School', 'State']
            
            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True
            )
    
    # 选择学生查看详情
    st.markdown("---")
    st.subheader("Student Details")
    
    student_names = sorted(filtered_df['name'].unique())
    selected_student_name = st.selectbox(
        "Select a student to view details:",
        options=[''] + student_names,
        key="finalists_student_select"
    )
    
    if selected_student_name:
        student_row = filtered_df[filtered_df['name'] == selected_student_name].iloc[0]
        # Convert numpy.int64 to Python int
        show_student_details(db_conn, int(student_row['student_id']), student_row['name'])


def show_student_details(db_conn, student_id: int, student_name: str):
    """显示学生详细信息"""
    st.markdown(f"### 📊 {student_name}'s Performance History")
    
    student_info, promotions_df, finalist_years = get_student_history(db_conn, student_id)
    
    if not student_info:
        st.error("Failed to load student information.")
        return
    
    # 基本信息
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.write("**Graduation Year:**")
        st.write(student_info['graduation_year'])
    with col2:
        st.write("**School:**")
        st.write(student_info['school_name'] or 'N/A')
    with col3:
        st.write("**State:**")
        st.write(student_info['state'] or 'N/A')
    with col4:
        st.write("**Finalist:**")
        if finalist_years:
            st.write("✅ " + ", ".join(map(str, finalist_years)))
        else:
            st.write("❌")
    
    st.markdown("---")
    
    # 晋级记录
    if not promotions_df.empty:
        st.subheader("Gold to Platinum Promotions")
        
        # 添加Contest列
        promotions_df['Contest'] = promotions_df['year'].astype(str) + ' ' + promotions_df['month']
        display_promotions = promotions_df[['Contest', 'score']].copy()
        display_promotions.columns = ['Contest', 'Score']
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.dataframe(
                display_promotions,
                use_container_width=True,
                hide_index=True
            )
        
        with col2:
            st.metric("Total Promotions", len(promotions_df))
            st.metric("Highest Score", promotions_df['score'].max())
            st.metric("Average Score", f"{promotions_df['score'].mean():.0f}")
        
        # 简单的分数趋势可视化
        if len(promotions_df) > 1:
            st.markdown("**Score Trend:**")
            st.line_chart(promotions_df.set_index('Contest')['score'])
    else:
        st.info("No promotion records found for this student.")


def main():
    """主函数"""
    # 标题
    st.title("🎓 USACO Student Progress Tracker")
    st.markdown("Track USA students' progression from Gold to Platinum and to Finalist")
    
    # 初始化数据库连接
    if 'db_conn' not in st.session_state:
        st.session_state.db_conn = DatabaseConnection()
    
    db_conn = st.session_state.db_conn
    
    # 测试数据库连接
    if not db_conn.connect():
        st.error("❌ Cannot connect to database. Please check your configuration.")
        st.stop()
    
    st.success("✅ Connected to database")
    
    # 创建标签页
    tab1, tab2 = st.tabs(["🥇 Gold to Platinum", "🏆 Finalists"])
    
    with tab1:
        show_promotions_tab(db_conn)
    
    with tab2:
        show_finalists_tab(db_conn)
    
    # 页脚
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: gray;'>"
        "Data source: USACO Official Website | "
        "Last updated: Check database records"
        "</div>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
