"""
Executive Dashboard for Employee Analysis
Streamlit application for visualizing employee data and insights
Supports both SQLite and Supabase
"""

import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import os

# Page configuration
st.set_page_config(
    page_title="Employee Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Get paths
PROJECT_ROOT = Path(__file__).parent.parent
DB_PATH = PROJECT_ROOT / "database" / "employees.db"

# Check if Supabase is configured
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
USE_SUPABASE = bool(SUPABASE_URL and SUPABASE_KEY)

# Initialize Supabase client if available
supabase = None
if USE_SUPABASE:
    try:
        from supabase import create_client
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except ImportError:
        st.warning("Supabase library not installed. Using SQLite instead.")
        USE_SUPABASE = False
    except Exception as e:
        st.warning(f"Failed to connect to Supabase: {e}. Using SQLite instead.")
        USE_SUPABASE = False

@st.cache_data
def load_data(query):
    """Load data from database (SQLite or Supabase)"""
    if USE_SUPABASE and supabase:
        # For Supabase, we need to use RPC or table methods
        # For complex queries, we'll use a workaround with table methods
        # Note: Supabase doesn't support arbitrary SQL via REST API
        # We'll need to use PostgREST or create SQL functions
        try:
            # Try to execute via RPC (if SQL function exists)
            response = supabase.rpc('execute_sql', {'query_text': query}).execute()
            return pd.DataFrame(response.data)
        except:
            # Fallback: parse query and use table methods
            # This is a simplified approach - for production, use SQL functions
            return load_data_sqlite(query)
    else:
        return load_data_sqlite(query)

def load_data_sqlite(query):
    """Load data from SQLite database"""
    if not DB_PATH.exists():
        # Try to create database if it doesn't exist
        try:
            from database import setup_database
            setup_database()
        except:
            pass
    
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def load_data_supabase_direct(query):
    """Load data from Supabase using direct SQL (requires SQL function)"""
    if not supabase:
        return pd.DataFrame()
    
    # This requires a SQL function in Supabase:
    # CREATE OR REPLACE FUNCTION execute_sql(query_text TEXT)
    # RETURNS TABLE(result JSONB) AS $$
    # BEGIN
    #   RETURN QUERY EXECUTE query_text;
    # END;
    # $$ LANGUAGE plpgsql;
    
    try:
        response = supabase.rpc('execute_sql', {'query_text': query}).execute()
        return pd.DataFrame(response.data)
    except Exception as e:
        st.error(f"Error executing query: {e}")
        st.info("Note: For Supabase, you need to create SQL functions or use table methods.")
        return pd.DataFrame()

def get_kpi_metrics():
    """Calculate KPI metrics"""
    if USE_SUPABASE and supabase:
        # Use Supabase table methods
        try:
            # Total Employees
            response = supabase.table("Worker").select("WORKER_ID", count="exact").execute()
            total_employees = response.count
            
            # Total Salary Budget
            response = supabase.table("Worker").select("SALARY").execute()
            total_salary = sum([w["SALARY"] for w in response.data]) if response.data else 0
            
            # Total Bonus Paid
            response = supabase.table("Bonus").select("BONUS_AMOUNT").execute()
            total_bonus = sum([b["BONUS_AMOUNT"] for b in response.data]) if response.data else 0
            
            # Average Salary
            avg_salary = total_salary / total_employees if total_employees > 0 else 0
            
            # Departments Count
            response = supabase.table("Worker").select("DEPARTMENT").execute()
            dept_count = len(set([w["DEPARTMENT"] for w in response.data])) if response.data else 0
            
            return {
                'total_employees': total_employees,
                'total_salary': total_salary,
                'total_bonus': total_bonus,
                'avg_salary': avg_salary,
                'dept_count': dept_count
            }
        except Exception as e:
            st.error(f"Error loading metrics from Supabase: {e}")
            return get_kpi_metrics_sqlite()
    else:
        return get_kpi_metrics_sqlite()

def get_kpi_metrics_sqlite():
    """Calculate KPI metrics from SQLite"""
    if not DB_PATH.exists():
        return {
            'total_employees': 0,
            'total_salary': 0,
            'total_bonus': 0,
            'avg_salary': 0,
            'dept_count': 0
        }
    
    conn = sqlite3.connect(DB_PATH)
    
    # Total Employees
    total_employees = pd.read_sql_query("SELECT COUNT(*) as count FROM Worker", conn)['count'][0]
    
    # Total Salary Budget
    total_salary = pd.read_sql_query("SELECT SUM(SALARY) as total FROM Worker", conn)['total'][0]
    
    # Total Bonus Paid
    total_bonus = pd.read_sql_query("SELECT SUM(BONUS_AMOUNT) as total FROM Bonus", conn)['total'][0]
    if pd.isna(total_bonus):
        total_bonus = 0
    
    # Average Salary
    avg_salary = pd.read_sql_query("SELECT AVG(SALARY) as avg FROM Worker", conn)['avg'][0]
    
    # Departments Count
    dept_count = pd.read_sql_query("SELECT COUNT(DISTINCT DEPARTMENT) as count FROM Worker", conn)['count'][0]
    
    conn.close()
    
    return {
        'total_employees': total_employees,
        'total_salary': total_salary,
        'total_bonus': total_bonus,
        'avg_salary': avg_salary,
        'dept_count': dept_count
    }

def main():
    # Check database connection
    if not USE_SUPABASE and not DB_PATH.exists():
        st.error("Database not found! Please run `python src/database.py` first to create the database.")
        if st.button("Create Database Now"):
            try:
                from database import setup_database
                setup_database()
                st.success("Database created! Please refresh the page.")
                st.rerun()
            except Exception as e:
                st.error(f"Error creating database: {e}")
        st.stop()
    
    # Title
    st.title("📊 Employee Analytics Dashboard")
    
    # Show database type
    db_type = "Supabase" if USE_SUPABASE else "SQLite"
    st.caption(f"Connected to: {db_type}")
    
    st.markdown("---")
    
    # Load KPI metrics
    metrics = get_kpi_metrics()
    
    # KPI Cards
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Employees", f"{metrics['total_employees']:,}")
    
    with col2:
        st.metric("Total Salary Budget", f"฿{metrics['total_salary']:,.0f}")
    
    with col3:
        st.metric("Total Bonus Paid", f"฿{metrics['total_bonus']:,.0f}")
    
    with col4:
        st.metric("Average Salary", f"฿{metrics['avg_salary']:,.0f}")
    
    with col5:
        st.metric("Departments", f"{metrics['dept_count']}")
    
    st.markdown("---")
    
    # Tabs for different sections
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Department Overview",
        "💰 Compensation Analysis",
        "👔 Position Analysis",
        "💡 Insights & Recommendations",
        "📝 SQL Queries Results"
    ])
    
    with tab1:
        show_department_overview()
    
    with tab2:
        show_compensation_analysis()
    
    with tab3:
        show_position_analysis()
    
    with tab4:
        show_insights()
    
    with tab5:
        show_sql_queries_results()

def show_department_overview():
    """Department Overview Tab"""
    st.header("Department Overview")
    
    # Average Salary by Department (ต่อเดือน)
    query1 = """
        SELECT DEPARTMENT, ROUND(AVG(SALARY) / 12.0, 2) as AVG_SALARY
        FROM Worker
        GROUP BY DEPARTMENT
        ORDER BY AVG_SALARY DESC
    """
    df_avg_salary = load_data(query1)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Average Monthly Salary by Department")
        fig = px.bar(
            df_avg_salary,
            x='DEPARTMENT',
            y='AVG_SALARY',
            color='AVG_SALARY',
            color_continuous_scale='Blues',
            labels={'AVG_SALARY': 'Average Monthly Salary (฿)', 'DEPARTMENT': 'Department'},
            text='AVG_SALARY'
        )
        fig.update_traces(texttemplate='฿%{text:,.0f}', textposition='outside')
        fig.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Employee Count by Department
    query2 = """
        SELECT DEPARTMENT, COUNT(*) as EMP_COUNT
        FROM Worker
        GROUP BY DEPARTMENT
        ORDER BY EMP_COUNT DESC
    """
    df_emp_count = load_data(query2)
    
    with col2:
        st.subheader("Employee Count by Department")
        fig = px.bar(
            df_emp_count,
            x='DEPARTMENT',
            y='EMP_COUNT',
            color='EMP_COUNT',
            color_continuous_scale='Greens',
            labels={'EMP_COUNT': 'Number of Employees', 'DEPARTMENT': 'Department'},
            text='EMP_COUNT'
        )
        fig.update_traces(texttemplate='%{text}', textposition='outside')
        fig.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Salary Distribution by Department (Pie Chart)
    query3 = """
        SELECT DEPARTMENT, SUM(SALARY) as TOTAL_SALARY
        FROM Worker
        GROUP BY DEPARTMENT
    """
    df_salary_dist = load_data(query3)
    
    st.subheader("Salary Distribution by Department")
    fig = px.pie(
        df_salary_dist,
        values='TOTAL_SALARY',
        names='DEPARTMENT',
        hole=0.4,
        labels={'TOTAL_SALARY': 'Total Salary (฿)', 'DEPARTMENT': 'Department'}
    )
    fig.update_traces(textposition='inside', textinfo='percent+label')
    st.plotly_chart(fig, use_container_width=True)

def show_compensation_analysis():
    """Compensation Analysis Tab"""
    st.header("Compensation Analysis")
    
    # Total Compensation by Department
    query1 = """
        SELECT 
            w.DEPARTMENT,
            SUM(w.SALARY) + COALESCE(SUM(b.BONUS_AMOUNT), 0) as TOTAL_COMP
        FROM Worker w
        LEFT JOIN Bonus b ON w.WORKER_ID = b.WORKER_REF_ID
        GROUP BY w.DEPARTMENT
        ORDER BY TOTAL_COMP DESC
    """
    df_total_comp = load_data(query1)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Total Compensation (Salary + Bonus) by Department")
        fig = px.bar(
            df_total_comp,
            x='DEPARTMENT',
            y='TOTAL_COMP',
            color='TOTAL_COMP',
            color_continuous_scale='Purples',
            labels={'TOTAL_COMP': 'Total Compensation (฿)', 'DEPARTMENT': 'Department'},
            text='TOTAL_COMP'
        )
        fig.update_traces(texttemplate='฿%{text:,.0f}', textposition='outside')
        fig.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Top 5 Employees by Total Compensation
    query2 = """
        SELECT 
            w.FIRST_NAME || ' ' || w.LAST_NAME as EMPLOYEE_NAME,
            w.DEPARTMENT,
            w.SALARY + COALESCE(SUM(b.BONUS_AMOUNT), 0) as TOTAL_COMP
        FROM Worker w
        LEFT JOIN Bonus b ON w.WORKER_ID = b.WORKER_REF_ID
        GROUP BY w.WORKER_ID, w.FIRST_NAME, w.LAST_NAME, w.DEPARTMENT, w.SALARY
        ORDER BY TOTAL_COMP DESC
        LIMIT 5
    """
    df_top_employees = load_data(query2)
    
    with col2:
        st.subheader("Top 5 Employees by Total Compensation")
        fig = px.bar(
            df_top_employees,
            x='TOTAL_COMP',
            y='EMPLOYEE_NAME',
            orientation='h',
            color='DEPARTMENT',
            labels={'TOTAL_COMP': 'Total Compensation (฿)', 'EMPLOYEE_NAME': 'Employee'},
            text='TOTAL_COMP'
        )
        fig.update_traces(texttemplate='฿%{text:,.0f}', textposition='outside')
        fig.update_layout(showlegend=True, height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Bonus Payments Over Time
    query3 = """
        SELECT 
            DATE(BONUS_DATE) as BONUS_DATE,
            SUM(BONUS_AMOUNT) as TOTAL_BONUS
        FROM Bonus
        GROUP BY DATE(BONUS_DATE)
        ORDER BY BONUS_DATE
    """
    df_bonus_time = load_data(query3)
    
    if not df_bonus_time.empty:
        st.subheader("Bonus Payments Over Time")
        fig = px.line(
            df_bonus_time,
            x='BONUS_DATE',
            y='TOTAL_BONUS',
            markers=True,
            labels={'TOTAL_BONUS': 'Total Bonus (฿)', 'BONUS_DATE': 'Date'}
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Detailed Employee Compensation Table
    query4 = """
        SELECT 
            w.WORKER_ID,
            w.FIRST_NAME || ' ' || w.LAST_NAME as EMPLOYEE_NAME,
            w.DEPARTMENT,
            w.SALARY,
            COALESCE(SUM(b.BONUS_AMOUNT), 0) as TOTAL_BONUS,
            w.SALARY + COALESCE(SUM(b.BONUS_AMOUNT), 0) as TOTAL_COMP
        FROM Worker w
        LEFT JOIN Bonus b ON w.WORKER_ID = b.WORKER_REF_ID
        GROUP BY w.WORKER_ID, w.FIRST_NAME, w.LAST_NAME, w.DEPARTMENT, w.SALARY
        ORDER BY TOTAL_COMP DESC
    """
    df_employee_comp = load_data(query4)
    
    st.subheader("Employee Compensation Details")
    st.dataframe(
        df_employee_comp.style.format({
            'SALARY': '฿{:,.0f}',
            'TOTAL_BONUS': '฿{:,.0f}',
            'TOTAL_COMP': '฿{:,.0f}'
        }),
        use_container_width=True,
        hide_index=True
    )

def show_position_analysis():
    """Position Analysis Tab"""
    st.header("Position Analysis")
    
    # Total Salary by Position in Each Department
    query1 = """
        SELECT 
            w.DEPARTMENT,
            COALESCE(t.WORKER_TITLE, 'Executive') as POSITION,
            SUM(w.SALARY) as TOTAL_SALARY,
            COUNT(*) as EMP_COUNT
        FROM Worker w
        LEFT JOIN Title t ON w.WORKER_ID = t.WORKER_REF_ID
        GROUP BY w.DEPARTMENT, COALESCE(t.WORKER_TITLE, 'Executive')
        ORDER BY w.DEPARTMENT, TOTAL_SALARY DESC
    """
    df_position_salary = load_data(query1)
    
    st.subheader("Total Salary by Position in Each Department")
    fig = px.bar(
        df_position_salary,
        x='DEPARTMENT',
        y='TOTAL_SALARY',
        color='POSITION',
        labels={'TOTAL_SALARY': 'Total Salary (฿)', 'DEPARTMENT': 'Department', 'POSITION': 'Position'},
        barmode='group'
    )
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)
    
    # Position Distribution
    query2 = """
        SELECT 
            COALESCE(t.WORKER_TITLE, 'Executive') as POSITION,
            COUNT(*) as EMP_COUNT
        FROM Worker w
        LEFT JOIN Title t ON w.WORKER_ID = t.WORKER_REF_ID
        GROUP BY COALESCE(t.WORKER_TITLE, 'Executive')
        ORDER BY EMP_COUNT DESC
    """
    df_position_dist = load_data(query2)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Position Distribution")
        fig = px.pie(
            df_position_dist,
            values='EMP_COUNT',
            names='POSITION',
            labels={'EMP_COUNT': 'Number of Employees', 'POSITION': 'Position'}
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Position Distribution Table")
        st.dataframe(
            df_position_dist.style.format({'EMP_COUNT': '{:,.0f}'}),
            use_container_width=True,
            hide_index=True
        )
    
    # Average Salary by Position
    query3 = """
        SELECT 
            COALESCE(t.WORKER_TITLE, 'Executive') as POSITION,
            ROUND(AVG(w.SALARY), 2) as AVG_SALARY,
            COUNT(*) as EMP_COUNT
        FROM Worker w
        LEFT JOIN Title t ON w.WORKER_ID = t.WORKER_REF_ID
        GROUP BY COALESCE(t.WORKER_TITLE, 'Executive')
        ORDER BY AVG_SALARY DESC
    """
    df_avg_by_position = load_data(query3)
    
    st.subheader("Average Salary by Position")
    fig = px.bar(
        df_avg_by_position,
        x='POSITION',
        y='AVG_SALARY',
        color='AVG_SALARY',
        color_continuous_scale='Oranges',
        labels={'AVG_SALARY': 'Average Salary (฿)', 'POSITION': 'Position'},
        text='AVG_SALARY'
    )
    fig.update_traces(texttemplate='฿%{text:,.0f}', textposition='outside')
    fig.update_layout(showlegend=False, height=400)
    st.plotly_chart(fig, use_container_width=True)

def show_insights():
    """Insights and Recommendations Tab"""
    st.header("💡 Insights & Recommendations")
    
    # Key Findings
    st.subheader("🔍 Key Findings")
    
    # 1. Salary Distribution Analysis
    query1 = """
        SELECT SALARY, COUNT(*) as COUNT
        FROM Worker
        GROUP BY SALARY
        ORDER BY SALARY DESC
    """
    df_salary_dist = load_data(query1)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("##### Salary Distribution")
        fig = px.histogram(
            df_salary_dist,
            x='SALARY',
            y='COUNT',
            nbins=20,
            labels={'SALARY': 'Salary (฿)', 'COUNT': 'Number of Employees'}
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # 2. Department Efficiency (Cost per Employee)
    query2 = """
        SELECT 
            DEPARTMENT,
            SUM(SALARY) as TOTAL_SALARY,
            COUNT(*) as EMP_COUNT,
            ROUND(SUM(SALARY) * 1.0 / COUNT(*), 2) as COST_PER_EMPLOYEE
        FROM Worker
        GROUP BY DEPARTMENT
        ORDER BY COST_PER_EMPLOYEE DESC
    """
    df_dept_efficiency = load_data(query2)
    
    with col2:
        st.markdown("##### Cost per Employee by Department")
        fig = px.bar(
            df_dept_efficiency,
            x='DEPARTMENT',
            y='COST_PER_EMPLOYEE',
            color='COST_PER_EMPLOYEE',
            color_continuous_scale='Reds',
            labels={'COST_PER_EMPLOYEE': 'Cost per Employee (฿)', 'DEPARTMENT': 'Department'},
            text='COST_PER_EMPLOYEE'
        )
        fig.update_traces(texttemplate='฿%{text:,.0f}', textposition='outside')
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    
    # 3. Employees with Same Salary
    query3 = """
        SELECT 
            SALARY,
            GROUP_CONCAT(FIRST_NAME || ' ' || LAST_NAME, ', ') as EMPLOYEES,
            COUNT(*) as COUNT
        FROM Worker
        GROUP BY SALARY
        HAVING COUNT(*) > 1
        ORDER BY SALARY DESC
    """
    df_same_salary = load_data(query3)
    
    if not df_same_salary.empty:
        st.markdown("##### Employees with Same Salary")
        st.dataframe(df_same_salary, use_container_width=True, hide_index=True)
    
    # 4. Bonus Analysis
    query4 = """
        SELECT 
            w.DEPARTMENT,
            COUNT(DISTINCT b.WORKER_REF_ID) as EMPLOYEES_WITH_BONUS,
            COUNT(*) as TOTAL_BONUS_RECORDS,
            SUM(b.BONUS_AMOUNT) as TOTAL_BONUS,
            ROUND(AVG(b.BONUS_AMOUNT), 2) as AVG_BONUS
        FROM Worker w
        LEFT JOIN Bonus b ON w.WORKER_ID = b.WORKER_REF_ID
        WHERE b.WORKER_REF_ID IS NOT NULL
        GROUP BY w.DEPARTMENT
    """
    df_bonus_analysis = load_data(query4)
    
    if not df_bonus_analysis.empty:
        st.markdown("##### Bonus Analysis by Department")
        st.dataframe(
            df_bonus_analysis.style.format({
                'TOTAL_BONUS': '฿{:,.0f}',
                'AVG_BONUS': '฿{:,.0f}'
            }),
            use_container_width=True,
            hide_index=True
        )
    
    # Recommendations Section
    st.markdown("---")
    st.subheader("📋 Recommendations")
    
    # Calculate insights
    conn = sqlite3.connect(DB_PATH)
    
    # Get department with highest bonus
    dept_bonus = pd.read_sql_query("""
        SELECT w.DEPARTMENT, SUM(b.BONUS_AMOUNT) as TOTAL_BONUS
        FROM Worker w
        JOIN Bonus b ON w.WORKER_ID = b.WORKER_REF_ID
        GROUP BY w.DEPARTMENT
        ORDER BY TOTAL_BONUS DESC
        LIMIT 1
    """, conn)
    
    # Get salary range
    salary_stats = pd.read_sql_query("""
        SELECT 
            MIN(SALARY) as MIN_SALARY,
            MAX(SALARY) as MAX_SALARY,
            ROUND(AVG(SALARY), 2) as AVG_SALARY
        FROM Worker
    """, conn)
    
    # Calculate standard deviation separately (SQLite doesn't have STDDEV)
    all_salaries = pd.read_sql_query("SELECT SALARY FROM Worker", conn)
    salary_stats['STD_SALARY'] = round(all_salaries['SALARY'].std(), 2)
    
    conn.close()
    
    # Display recommendations
    recommendations = []
    
    if not dept_bonus.empty:
        recommendations.append(
            f"**Highest Bonus Department**: {dept_bonus['DEPARTMENT'].iloc[0]} received the highest total bonus payments (฿{dept_bonus['TOTAL_BONUS'].iloc[0]:,.0f}). Consider reviewing bonus allocation strategy across departments."
        )
    
    if not salary_stats.empty:
        salary_range = salary_stats['MAX_SALARY'].iloc[0] - salary_stats['MIN_SALARY'].iloc[0]
        recommendations.append(
            f"**Salary Range**: There's a significant salary gap of ฿{salary_range:,.0f} between the highest and lowest paid employees. Consider salary equity review."
        )
        
        recommendations.append(
            f"**Salary Statistics**: Average salary is ฿{salary_stats['AVG_SALARY'].iloc[0]:,.0f} with a standard deviation of ฿{salary_stats['STD_SALARY'].iloc[0]:,.0f}. This indicates {'high' if salary_stats['STD_SALARY'].iloc[0] > 100000 else 'moderate'} salary variance."
        )
    
    # Employees without bonuses
    query_no_bonus = """
        SELECT COUNT(*) as COUNT
        FROM Worker w
        LEFT JOIN Bonus b ON w.WORKER_ID = b.WORKER_REF_ID
        WHERE b.WORKER_REF_ID IS NULL
    """
    no_bonus_count = load_data(query_no_bonus)['COUNT'].iloc[0]
    
    if no_bonus_count > 0:
        recommendations.append(
            f"**Bonus Coverage**: {no_bonus_count} employees have not received any bonuses. Consider reviewing bonus eligibility and distribution policies."
        )
    
    for i, rec in enumerate(recommendations, 1):
        st.markdown(f"{i}. {rec}")

def show_sql_queries_results():
    """Display results of all 6 SQL queries with run buttons"""
    st.header("📝 SQL Queries Results")
    st.markdown("แสดงผลลัพธ์จาก SQL queries ทั้ง 6 ข้อตามโจทย์")
    
    # Initialize session state for each query
    if 'query_runs' not in st.session_state:
        st.session_state.query_runs = {
            'query1': False,
            'query2': False,
            'query3': False,
            'query4': False,
            'query5': False,
            'query6': False
        }
    
    # Determine which queries to use based on database type
    if USE_SUPABASE:
        # Use PostgreSQL queries for Supabase
        queries = get_supabase_queries()
    else:
        # Use SQLite queries
        queries = get_sqlite_queries()
    
    # Query 1: Average Salary by Department
    st.subheader("Query 1: แสดงเงินเดือนเฉลี่ยของแต่ละแผนก (ต่อเดือน)")
    st.code(queries['query1'], language='sql')
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("▶️ Run Query 1", key="btn_query1"):
            st.session_state.query_runs['query1'] = True
    
    if st.session_state.query_runs['query1']:
        with st.spinner("Running query..."):
            df1 = load_data(queries['query1'])
        
        if not df1.empty:
            st.dataframe(df1, use_container_width=True, hide_index=True)
            fig1 = px.bar(
                df1,
                x='DEPARTMENT' if 'DEPARTMENT' in df1.columns else df1.columns[0],
                y='AVG_SALARY' if 'AVG_SALARY' in df1.columns else df1.columns[1],
                color='AVG_SALARY' if 'AVG_SALARY' in df1.columns else df1.columns[1],
                color_continuous_scale='Blues',
                labels={'AVG_SALARY': 'Average Monthly Salary (฿)', 'DEPARTMENT': 'Department'},
                text='AVG_SALARY' if 'AVG_SALARY' in df1.columns else df1.columns[1]
            )
            fig1.update_traces(texttemplate='฿%{text:,.0f}', textposition='outside')
            fig1.update_layout(showlegend=False, height=400)
            st.plotly_chart(fig1, use_container_width=True, key="query1_chart")
        else:
            st.info("No data returned")
    st.markdown("---")
    
    # Query 2: Employee Count by Department
    st.subheader("Query 2: แสดงจำนวนพนักงานในแต่ละแผนก (เรียงจากมากไปน้อย)")
    st.code(queries['query2'], language='sql')
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("▶️ Run Query 2", key="btn_query2"):
            st.session_state.query_runs['query2'] = True
    
    if st.session_state.query_runs['query2']:
        with st.spinner("Running query..."):
            df2 = load_data(queries['query2'])
        
        if not df2.empty:
            st.dataframe(df2, use_container_width=True, hide_index=True)
            fig2 = px.bar(
                df2,
                x='DEPARTMENT' if 'DEPARTMENT' in df2.columns else df2.columns[0],
                y='EMP_COUNT' if 'EMP_COUNT' in df2.columns else df2.columns[1],
                color='EMP_COUNT' if 'EMP_COUNT' in df2.columns else df2.columns[1],
                color_continuous_scale='Greens',
                labels={'EMP_COUNT': 'Number of Employees', 'DEPARTMENT': 'Department'},
                text='EMP_COUNT' if 'EMP_COUNT' in df2.columns else df2.columns[1]
            )
            fig2.update_traces(texttemplate='%{text}', textposition='outside')
            fig2.update_layout(showlegend=False, height=400)
            st.plotly_chart(fig2, use_container_width=True, key="query2_chart")
        else:
            st.info("No data returned")
    st.markdown("---")
    
    # Query 3: Employees with Same Salary
    st.subheader("Query 3: แสดงพนักงานที่มีเงินเดือนเท่ากัน")
    st.code(queries['query3'], language='sql')
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("▶️ Run Query 3", key="btn_query3"):
            st.session_state.query_runs['query3'] = True
    
    if st.session_state.query_runs['query3']:
        with st.spinner("Running query..."):
            df3 = load_data(queries['query3'])
        
        if not df3.empty:
            st.dataframe(df3, use_container_width=True, hide_index=True)
        else:
            st.info("ไม่มีพนักงานที่มีเงินเดือนเท่ากัน")
    st.markdown("---")
    
    # Query 4: Department with Highest Bonus
    st.subheader("Query 4: แสดงแผนกที่มีการจ่ายโบนัสเยอะที่สุด")
    st.code(queries['query4'], language='sql')
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("▶️ Run Query 4", key="btn_query4"):
            st.session_state.query_runs['query4'] = True
    
    if st.session_state.query_runs['query4']:
        with st.spinner("Running query..."):
            df4 = load_data(queries['query4'])
        
        if not df4.empty:
            st.dataframe(df4, use_container_width=True, hide_index=True)
            dept_col = 'DEPARTMENT' if 'DEPARTMENT' in df4.columns else df4.columns[0]
            bonus_col = 'TOTAL_BONUS' if 'TOTAL_BONUS' in df4.columns else df4.columns[1]
            # แสดงแผนกที่จ่ายโบนัสเยอะที่สุด (แถวแรก)
            st.success(f"แผนกที่จ่ายโบนัสเยอะที่สุด: **{df4[dept_col].iloc[0]}** (฿{df4[bonus_col].iloc[0]:,.0f})")
            # สร้าง visualization
            fig4 = px.bar(
                df4,
                x=dept_col,
                y=bonus_col,
                color=bonus_col,
                color_continuous_scale='Purples',
                labels={bonus_col: 'Total Bonus (฿)', dept_col: 'Department'},
                text=bonus_col
            )
            fig4.update_traces(texttemplate='฿%{text:,.0f}', textposition='outside')
            fig4.update_layout(showlegend=False, height=400, title='Total Bonus by Department')
            st.plotly_chart(fig4, use_container_width=True, key="query4_chart")
        else:
            st.info("ไม่มีข้อมูลโบนัส")
    st.markdown("---")
    
    # Query 5: Top Employee by Department
    st.subheader("Query 5: แสดงชื่อพนักงานที่เงินเดือนรวมกับโบนัสเยอะที่สุดในแต่ละแผนก")
    st.code(queries['query5'], language='sql')
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("▶️ Run Query 5", key="btn_query5"):
            st.session_state.query_runs['query5'] = True
    
    if st.session_state.query_runs['query5']:
        with st.spinner("Running query..."):
            df5 = load_data(queries['query5'])
        
        if not df5.empty:
            st.dataframe(df5, use_container_width=True, hide_index=True)
            # Create visualization
            if 'EMPLOYEE_NAME' in df5.columns and 'TOTAL_COMP' in df5.columns:
                fig5 = px.bar(
                    df5,
                    x='DEPARTMENT' if 'DEPARTMENT' in df5.columns else df5.columns[0],
                    y='TOTAL_COMP',
                    color='EMPLOYEE_NAME',
                    labels={'TOTAL_COMP': 'Total Compensation (฿)', 'DEPARTMENT': 'Department'},
                    text='TOTAL_COMP'
                )
                fig5.update_traces(texttemplate='฿%{text:,.0f}', textposition='outside')
                fig5.update_layout(height=400)
                st.plotly_chart(fig5, use_container_width=True, key="query5_chart")
        else:
            st.info("No data returned")
    st.markdown("---")
    
    # Query 6: Top Position by Department
    st.subheader("Query 6: แสดงชื่อตำแหน่งที่เงินเดือนรวมกันเยอะที่สุดในแต่ละแผนก")
    st.code(queries['query6'], language='sql')
    
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("▶️ Run Query 6", key="btn_query6"):
            st.session_state.query_runs['query6'] = True
    
    if st.session_state.query_runs['query6']:
        with st.spinner("Running query..."):
            df6 = load_data(queries['query6'])
        
        if not df6.empty:
            st.dataframe(df6, use_container_width=True, hide_index=True)
            # Create visualization
            if 'POSITION' in df6.columns and 'TOTAL_SALARY' in df6.columns:
                fig6 = px.bar(
                    df6,
                    x='DEPARTMENT' if 'DEPARTMENT' in df6.columns else df6.columns[0],
                    y='TOTAL_SALARY',
                    color='POSITION',
                    labels={'TOTAL_SALARY': 'Total Salary (฿)', 'DEPARTMENT': 'Department', 'POSITION': 'Position'},
                    text='TOTAL_SALARY'
                )
                fig6.update_traces(texttemplate='฿%{text:,.0f}', textposition='outside')
                fig6.update_layout(height=400)
                st.plotly_chart(fig6, use_container_width=True, key="query6_chart")
        else:
            st.info("No data returned")
    st.markdown("---")
    
    # Button to run all queries at once
    if st.button("▶️ Run All Queries", type="primary", use_container_width=True):
        for key in st.session_state.query_runs:
            st.session_state.query_runs[key] = True
        st.rerun()
    
    st.markdown("---")
    
    # Show SQL code files
    with st.expander("📄 ดู SQL Code ทั้งหมด"):
        if USE_SUPABASE:
            try:
                with open(PROJECT_ROOT / "sql" / "queries_supabase.sql", 'r', encoding='utf-8') as f:
                    st.code(f.read(), language='sql')
            except:
                st.info("ไฟล์ queries_supabase.sql ไม่พบ")
        else:
            try:
                with open(PROJECT_ROOT / "sql" / "queries.sql", 'r', encoding='utf-8') as f:
                    st.code(f.read(), language='sql')
            except:
                st.info("ไฟล์ queries.sql ไม่พบ")

def get_sqlite_queries():
    """Get SQLite queries"""
    return {
        'query1': """
            SELECT DEPARTMENT, ROUND(AVG(SALARY) / 12.0, 2) as AVG_SALARY
            FROM Worker
            GROUP BY DEPARTMENT
            ORDER BY AVG_SALARY DESC
        """,
        'query2': """
            SELECT DEPARTMENT, COUNT(*) as EMP_COUNT
            FROM Worker
            GROUP BY DEPARTMENT
            ORDER BY EMP_COUNT DESC
        """,
        'query3': """
            SELECT SALARY, 
                   GROUP_CONCAT(FIRST_NAME || ' ' || LAST_NAME, ', ') as EMPLOYEES,
                   COUNT(*) as COUNT
            FROM Worker
            GROUP BY SALARY
            HAVING COUNT(*) > 1
            ORDER BY SALARY DESC
        """,
        'query4': """
            SELECT w.DEPARTMENT, SUM(b.BONUS_AMOUNT) as TOTAL_BONUS
            FROM Worker w
            JOIN Bonus b ON w.WORKER_ID = b.WORKER_REF_ID
            GROUP BY w.DEPARTMENT
            ORDER BY TOTAL_BONUS DESC
        """,
        'query5': """
            WITH TotalCompensation AS (
                SELECT w.WORKER_ID, w.FIRST_NAME, w.LAST_NAME, w.DEPARTMENT,
                       w.SALARY + COALESCE(SUM(b.BONUS_AMOUNT), 0) as TOTAL_COMP
                FROM Worker w
                LEFT JOIN Bonus b ON w.WORKER_ID = b.WORKER_REF_ID
                GROUP BY w.WORKER_ID, w.FIRST_NAME, w.LAST_NAME, w.DEPARTMENT, w.SALARY
            ),
            RankedEmployees AS (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY DEPARTMENT ORDER BY TOTAL_COMP DESC) as rn
                FROM TotalCompensation
            )
            SELECT DEPARTMENT, FIRST_NAME || ' ' || LAST_NAME as EMPLOYEE_NAME, TOTAL_COMP
            FROM RankedEmployees
            WHERE rn = 1
            ORDER BY DEPARTMENT
        """,
        'query6': """
            WITH PositionSalary AS (
                SELECT w.DEPARTMENT, 
                       COALESCE(t.WORKER_TITLE, 'Executive') as POSITION,
                       SUM(w.SALARY) as TOTAL_SALARY
                FROM Worker w
                LEFT JOIN Title t ON w.WORKER_ID = t.WORKER_REF_ID
                GROUP BY w.DEPARTMENT, COALESCE(t.WORKER_TITLE, 'Executive')
            ),
            RankedPositions AS (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY DEPARTMENT ORDER BY TOTAL_SALARY DESC) as rn
                FROM PositionSalary
            )
            SELECT DEPARTMENT, POSITION, TOTAL_SALARY
            FROM RankedPositions
            WHERE rn = 1
            ORDER BY DEPARTMENT
        """
    }

def get_supabase_queries():
    """Get Supabase/PostgreSQL queries"""
    return {
        'query1': """
            SELECT "DEPARTMENT", ROUND((AVG("SALARY") / 12.0)::numeric, 2) as AVG_SALARY
            FROM "Worker"
            GROUP BY "DEPARTMENT"
            ORDER BY AVG_SALARY DESC
        """,
        'query2': """
            SELECT "DEPARTMENT", COUNT(*) as EMP_COUNT
            FROM "Worker"
            GROUP BY "DEPARTMENT"
            ORDER BY EMP_COUNT DESC
        """,
        'query3': """
            SELECT "SALARY", 
                   STRING_AGG("FIRST_NAME" || ' ' || "LAST_NAME", ', ') as EMPLOYEES,
                   COUNT(*) as COUNT
            FROM "Worker"
            GROUP BY "SALARY"
            HAVING COUNT(*) > 1
            ORDER BY "SALARY" DESC
        """,
        'query4': """
            SELECT w."DEPARTMENT", SUM(b."BONUS_AMOUNT") as TOTAL_BONUS
            FROM "Worker" w
            JOIN "Bonus" b ON w."WORKER_ID" = b."WORKER_REF_ID"
            GROUP BY w."DEPARTMENT"
            ORDER BY TOTAL_BONUS DESC
        """,
        'query5': """
            WITH TotalCompensation AS (
                SELECT w."WORKER_ID", w."FIRST_NAME", w."LAST_NAME", w."DEPARTMENT",
                       w."SALARY" + COALESCE(SUM(b."BONUS_AMOUNT"), 0) as TOTAL_COMP
                FROM "Worker" w
                LEFT JOIN "Bonus" b ON w."WORKER_ID" = b."WORKER_REF_ID"
                GROUP BY w."WORKER_ID", w."FIRST_NAME", w."LAST_NAME", w."DEPARTMENT", w."SALARY"
            ),
            RankedEmployees AS (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY "DEPARTMENT" ORDER BY TOTAL_COMP DESC) as rn
                FROM TotalCompensation
            )
            SELECT "DEPARTMENT", "FIRST_NAME" || ' ' || "LAST_NAME" as EMPLOYEE_NAME, TOTAL_COMP
            FROM RankedEmployees
            WHERE rn = 1
            ORDER BY "DEPARTMENT"
        """,
        'query6': """
            WITH PositionSalary AS (
                SELECT w."DEPARTMENT", 
                       COALESCE(t."WORKER_TITLE", 'Executive') as POSITION,
                       SUM(w."SALARY") as TOTAL_SALARY
                FROM "Worker" w
                LEFT JOIN "Title" t ON w."WORKER_ID" = t."WORKER_REF_ID"
                GROUP BY w."DEPARTMENT", COALESCE(t."WORKER_TITLE", 'Executive')
            ),
            RankedPositions AS (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY "DEPARTMENT" ORDER BY TOTAL_SALARY DESC) as rn
                FROM PositionSalary
            )
            SELECT "DEPARTMENT", POSITION, TOTAL_SALARY
            FROM RankedPositions
            WHERE rn = 1
            ORDER BY "DEPARTMENT"
        """
    }

if __name__ == "__main__":
    main()
