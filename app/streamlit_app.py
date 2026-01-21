"""
FDA Drug Safety Dashboard
Adverse Event Monitoring & Risk Analysis
"""

import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# -------------------------
# Page config
# -------------------------
st.set_page_config(
    page_title="FDA Drug Safety Dashboard",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------------
# Modern CSS styling
# -------------------------
st.markdown("""
<style>
    /* Import modern font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    /* Global styles */
    * {
        font-family: 'Inter', sans-serif;
    }
    
    /* Hide default Streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Main container with smoother gradient */
    .main {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
    }
    
    /* Content width limiter */
    .main .block-container {
        max-width: 1400px;
        padding: 1rem 2rem 4rem 2rem;
    }
    
    /* Custom header with refined styling */
    .custom-header {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        padding: 2rem 3rem;
        border-radius: 24px;
        margin-bottom: 2rem;
        box-shadow: 0 20px 50px rgba(220, 38, 38, 0.15);
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    .custom-header h1 {
        color: white;
        font-size: 3.25rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: -1.5px;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
    }
    
    .custom-header p {
        color: rgba(255, 255, 255, 0.95);
        font-size: 1.15rem;
        margin-top: 0.75rem;
        font-weight: 400;
        letter-spacing: 0.2px;
    }
    
    /* Enhanced metric cards */
    .metric-card {
        background: white;
        padding: 2rem;
        border-radius: 20px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08);
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        border: 1px solid #f1f5f9;
        height: 100%;
        position: relative;
        overflow: hidden;
    }
    
    .metric-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 4px;
        background: linear-gradient(90deg, #3b82f6 0%, #60a5fa 100%);
        transform: scaleX(0);
        transition: transform 0.4s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .metric-card:hover {
        transform: translateY(-8px);
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.08);
        border-color: #fee2e2;
    }
    
    .metric-card:hover::before {
        transform: scaleX(1);
    }
    
    .metric-label {
        font-size: 0.8rem;
        font-weight: 600;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 0.75rem;
    }
    
    .metric-value {
        font-size: 2.75rem;
        font-weight: 800;
        background: linear-gradient(135deg, #3b82f6 0%, #60a5fa 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        line-height: 1.1;
        margin: 0.5rem 0;
    }
    
    .metric-delta {
        font-size: 0.875rem;
        color: #64748b;
        font-weight: 500;
        margin-top: 0.5rem;
    }
    
    /* Refined section headers */
    .section-header {
        font-size: 2rem;
        font-weight: 800;
        color: #0f172a;
        margin: 1.5rem 0 1rem 0;
        padding-bottom: 0.75rem;
        border-bottom: 3px solid #3b82f6;
        display: inline-block;
        letter-spacing: -0.5px;
    }
    
    .section-subheader {
        font-size: 1.125rem;
        font-weight: 400;
        color: #64748b;
        margin-bottom: 2rem;
        margin-top: 0.5rem;
        line-height: 1.6;
    }
    
    /* Sidebar with enhanced gradient */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #3b82f6 0%, #2563eb 100%);
        border-right: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    [data-testid="stSidebar"] * {
        color: white !important;
    }
    
    [data-testid="stSidebar"] .css-1d391kg {
        padding-top: 3rem;
    }
    
    /* Enhanced radio buttons in sidebar */
    [data-testid="stSidebar"] [data-baseweb="radio"] {
        gap: 0.5rem;
    }
    
    [data-testid="stSidebar"] [data-baseweb="radio"] > div {
        background: rgba(255, 255, 255, 0.08);
        padding: 0.75rem 1rem;
        border-radius: 12px;
        transition: all 0.3s ease;
        margin: 0.25rem 0;
        border: 2px solid transparent;
    }
    
    [data-testid="stSidebar"] [data-baseweb="radio"] > div:hover {
        background: rgba(255, 255, 255, 0.12);
        border-color: rgba(255, 255, 255, 0.3);
    }
    
    /* Selected radio button */
    [data-testid="stSidebar"] [data-baseweb="radio"] > div[data-checked="true"] {
        background: rgba(255, 255, 255, 0.25);
        border-color: rgba(255, 255, 255, 0.5);
        font-weight: 600;
    }
    
    [data-testid="stSidebar"] [role="radio"][aria-checked="true"] {
        background: rgba(255, 255, 255, 0.25) !important;
        font-weight: 600;
    }
    
    [data-testid="stSidebar"] label[data-baseweb="radio"] > div:first-child {
        border-color: rgba(255, 255, 255, 0.8) !important;
    }
    
    [data-testid="stSidebar"] label[data-baseweb="radio"] input:checked ~ div {
        background: rgba(255, 255, 255, 0.25);
        border-color: rgba(255, 255, 255, 0.5);
    }
    
    /* Polished tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
        background-color: transparent;
        padding: 0.5rem 0;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: white;
        border-radius: 12px;
        padding: 14px 28px;
        font-weight: 600;
        border: 2px solid #f1f5f9;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        color: #64748b;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        border-color: #3b82f6;
        background: #fef2f2;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #3b82f6 0%, #60a5fa 100%);
        color: white !important;
        border-color: #3b82f6;
        box-shadow: 0 4px 12px rgba(220, 38, 38, 0.2);
    }
    
    /* Enhanced info boxes */
    .info-box {
        background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%);
        padding: 2rem;
        border-radius: 16px;
        border-left: 5px solid #3b82f6;
        margin: 2rem 0;
        box-shadow: 0 2px 8px rgba(220, 38, 38, 0.08);
    }
    
    .info-box-title {
        font-weight: 700;
        font-size: 1.1rem;
        color: #7f1d1d;
        margin-bottom: 0.75rem;
        letter-spacing: 0.2px;
    }
    
    .info-box-text {
        color: #991b1b;
        line-height: 1.7;
        font-size: 1rem;
    }
    
    /* Alert boxes */
    .alert-error {
        background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
        border-left: 5px solid #3b82f6;
        padding: 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
    }
    
    .alert-warning {
        background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
        border-left: 5px solid #f59e0b;
        padding: 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
    }
    
    /* Dataframe styling */
    [data-testid="stDataFrame"] {
        border-radius: 16px;
        overflow: hidden;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
    }
    
    /* Text input styling */
    [data-baseweb="input"] {
        border-radius: 12px;
    }
    
    [data-baseweb="input"] > div {
        border-radius: 12px;
        border: 2px solid #f1f5f9;
        transition: all 0.3s ease;
    }
    
    [data-baseweb="input"] > div:hover {
        border-color: #3b82f6;
    }
    
    /* Button styling */
    .stButton > button {
        border-radius: 12px;
        border: 2px solid #f1f5f9;
        transition: all 0.3s ease;
        font-weight: 600;
    }
    
    .stButton > button:hover {
        border-color: #3b82f6;
        background: #fef2f2;
        color: #3b82f6;
    }
    
    /* Download button */
    .stDownloadButton > button {
        background: linear-gradient(135deg, #3b82f6 0%, #60a5fa 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.75rem 1.5rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stDownloadButton > button:hover {
        box-shadow: 0 8px 16px rgba(220, 38, 38, 0.3);
        transform: translateY(-2px);
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        background: white;
        border-radius: 12px;
        border: 2px solid #f1f5f9;
        font-weight: 600;
    }
    
    .streamlit-expanderHeader:hover {
        border-color: #3b82f6;
        background: #fef2f2;
    }
    
    /* Plot containers with subtle borders */
    [data-testid="stPlotlyChart"] {
        background: white;
        padding: 1.5rem;
        border-radius: 16px;
        border: 2px solid #d1d5db;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08);
        margin: 0.5rem 0;
    }

    /* Smooth scrollbar */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: #f1f5f9;
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #3b82f6 0%, #60a5fa 100%);
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(135deg, #2563eb 0%, #3b82f6 100%);
    }
</style>
""", unsafe_allow_html=True)

# -------------------------
# Helpers
# -------------------------
RISK_LABEL_MAP = {
    "Minimal Data": "Minimal Risk (Public)",
    "Low Risk": "Low Risk",
    "Moderate Risk": "Moderate Risk",
    "High Risk": "High Risk",
}

RISK_COLOR_MAP = {
    "Low Risk": "#10b981",
    "Minimal Risk (Public)": "#3b82f6",
    "Moderate Risk": "#f59e0b",
    "High Risk": "#3b82f6",
}


def normalize_risk_labels(df: pd.DataFrame, col: str = "risk_classification") -> pd.DataFrame:
    out = df.copy()
    out["risk_label"] = out[col].map(RISK_LABEL_MAP).fillna(out[col])
    return out


def donut_chart(df: pd.DataFrame, values: str, names: str, title: str, height: int = 400):
    fig = px.pie(df, values=values, names=names, hole=0.4, title=title)
    fig.update_layout(
        height=height,
        title_font=dict(size=18, family="Inter", color="#1f2937"),
        font=dict(family="Inter"),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
    )
    return fig


# -------------------------
# Database connection
# -------------------------
@st.cache_resource
def get_db():
    # Try production path first, fallback to local
    production_path = "/app/lakehouse/mediquality.duckdb"
    local_path = "./lakehouse/mediquality.duckdb"
    
    import os
    if os.path.exists(production_path):
        return duckdb.connect(production_path, read_only=True)
    elif os.path.exists(local_path):
        return duckdb.connect(local_path, read_only=True)
    else:
        st.error(f"Database not found. Looking for:\n- {production_path}\n- {local_path}")
        st.stop()


conn = get_db()

# -------------------------
# Data loading functions
# -------------------------
@st.cache_data(ttl=600)
def load_overview_stats():
    return conn.execute(
        """
        SELECT 
            COUNT(DISTINCT drug_name) as total_drugs,
            SUM(total_adverse_events) as total_events,
            SUM(serious_events) as serious_events,
            SUM(death_reports) as deaths,
            SUM(life_threatening_events) as life_threatening,
            SUM(hospitalization_events) as hospitalizations,
            ROUND(AVG(avg_patient_age), 1) as avg_patient_age
        FROM main_gold.mart_drug_risk_profile
        """
    ).df().iloc[0]


@st.cache_data(ttl=600)
def load_risk_distribution():
    return conn.execute(
        """
        SELECT 
            risk_classification,
            COUNT(*) as drug_count,
            SUM(total_adverse_events) as total_events,
            SUM(death_reports) as deaths
        FROM main_gold.mart_drug_risk_profile
        GROUP BY risk_classification
        ORDER BY drug_count DESC
        """
    ).df()


@st.cache_data(ttl=600)
def load_top_drugs(n=20):
    return conn.execute(
        f"""
        SELECT 
            drug_name,
            common_indications,
            total_adverse_events,
            serious_events,
            death_reports,
            life_threatening_events,
            hospitalization_events,
            ROUND(serious_event_rate, 2) as serious_rate,
            ROUND(fatality_rate, 2) as fatality_rate,
            ROUND(avg_patient_age, 1) as avg_age,
            risk_classification
        FROM main_gold.mart_drug_risk_profile
        WHERE total_adverse_events > 0
        ORDER BY total_adverse_events DESC
        LIMIT {n}
        """
    ).df()


@st.cache_data(ttl=600)
def load_high_risk_drugs():
    return conn.execute(
        """
        SELECT 
            drug_name,
            total_adverse_events,
            death_reports,
            ROUND(fatality_rate, 2) as fatality_rate,
            risk_classification
        FROM main_gold.mart_drug_risk_profile
        WHERE death_reports > 0 AND total_adverse_events >= 10
        ORDER BY fatality_rate DESC
        LIMIT 15
        """
    ).df()


@st.cache_data(ttl=600)
def load_age_analysis():
    return conn.execute(
        """
        SELECT 
            CASE 
                WHEN avg_patient_age < 18 THEN 'Pediatric (<18)'
                WHEN avg_patient_age >= 18 AND avg_patient_age < 45 THEN 'Young Adult (18-44)'
                WHEN avg_patient_age >= 45 AND avg_patient_age < 65 THEN 'Middle Age (45-64)'
                WHEN avg_patient_age >= 65 THEN 'Senior (65+)'
            END as age_group,
            COUNT(*) as drug_count,
            SUM(total_adverse_events) as total_events,
            SUM(death_reports) as deaths,
            MIN(avg_patient_age) as min_age
        FROM main_gold.mart_drug_risk_profile
        WHERE avg_patient_age IS NOT NULL
        GROUP BY 
            CASE 
                WHEN avg_patient_age < 18 THEN 'Pediatric (<18)'
                WHEN avg_patient_age >= 18 AND avg_patient_age < 45 THEN 'Young Adult (18-44)'
                WHEN avg_patient_age >= 45 AND avg_patient_age < 65 THEN 'Middle Age (45-64)'
                WHEN avg_patient_age >= 65 THEN 'Senior (65+)'
            END
        ORDER BY min_age
        """
    ).df()


@st.cache_data(ttl=600)
def load_event_details():
    return conn.execute(
        """
        SELECT 
            patient_sex,
            COUNT(*) as event_count,
            SUM(serious_event_count) as serious_count,
            SUM(death_count) as death_count,
            ROUND(AVG(patient_age_years), 1) as avg_age
        FROM main_gold.fact_adverse_events
        WHERE patient_sex IS NOT NULL
        GROUP BY patient_sex
        ORDER BY event_count DESC
        """
    ).df()


@st.cache_data(ttl=600)
def search_drug(drug_name: str):
    return conn.execute(
        f"""
        SELECT 
            drug_name,
            common_indications,
            total_adverse_events,
            serious_events,
            death_reports,
            life_threatening_events,
            hospitalization_events,
            ROUND(serious_event_rate, 2) as serious_rate,
            ROUND(fatality_rate, 2) as fatality_rate,
            ROUND(avg_severity_score, 2) as severity_score,
            ROUND(avg_patient_age, 1) as avg_age,
            risk_classification
        FROM main_gold.mart_drug_risk_profile
        WHERE LOWER(drug_name) LIKE LOWER('%{drug_name}%')
        ORDER BY total_adverse_events DESC
        """
    ).df()


# -------------------------
# Sidebar
# -------------------------
with st.sidebar:
    st.markdown("## Navigation")
    view = st.radio(
        "Select View",
        ["Overview", "High Risk Drugs", "Top Drugs", "Demographics", "Drug Search", "Data Engineering"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("### About")
    st.markdown("""
    This dashboard analyzes adverse drug events from the FDA FAERS database.
    
    **Data Source:**
    - FDA Adverse Event Reporting System (FAERS)
    
    **Portfolio Project**
    - Jeffrey Olney
    """)

# -------------------------
# Main content
# -------------------------
st.markdown("""
<div class="custom-header">
    <h1>
        <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display: inline-block; vertical-align: middle; margin-right: 12px;">
            <path d="M10.5 2a2 2 0 0 1 2 0l7 4a2 2 0 0 1 1 1.73v8.54a2 2 0 0 1-1 1.73l-7 4a2 2 0 0 1-2 0l-7-4a2 2 0 0 1-1-1.73V7.73A2 2 0 0 1 3.5 6z"></path>
            <path d="M12 22v-7"></path>
            <path d="m3.27 6.96 8.23 4.76"></path>
            <path d="M21.73 6.96l-8.23 4.76"></path>
        </svg>
        FDA Drug Safety Dashboard
    </h1>
    <p>Monitoring Adverse Drug Events and Patient Safety</p>
</div>
""", unsafe_allow_html=True)

# OVERVIEW VIEW
if view == "Overview":
    stats = load_overview_stats()

    st.markdown('<div class="section-header">Platform Overview</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subheader">Key metrics from FDA adverse event reporting system</div>', unsafe_allow_html=True)

    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom: 8px;">
                <path d="M10.5 2a2 2 0 0 1 2 0l7 4a2 2 0 0 1 1 1.73v8.54a2 2 0 0 1-1 1.73l-7 4a2 2 0 0 1-2 0l-7-4a2 2 0 0 1-1-1.73V7.73A2 2 0 0 1 3.5 6z"></path>
            </svg>
            <div class="metric-label">Drugs Monitored</div>
            <div class="metric-value">{int(stats['total_drugs']):,}</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        st.markdown(f"""
        <div class="metric-card">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom: 8px;">
                <path d="M22 12h-4l-3 9L9 3l-3 9H2"></path>
            </svg>
            <div class="metric-label">Total Events</div>
            <div class="metric-value">{int(stats['total_events']):,}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom: 8px;">
                <circle cx="12" cy="12" r="10"></circle>
                <line x1="12" y1="8" x2="12" y2="12"></line>
                <line x1="12" y1="16" x2="12.01" y2="16"></line>
            </svg>
            <div class="metric-label">Serious Events</div>
            <div class="metric-value">{int(stats['serious_events']):,}</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        st.markdown(f"""
        <div class="metric-card">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom: 8px;">
                <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path>
            </svg>
            <div class="metric-label">Hospitalizations</div>
            <div class="metric-value">{int(stats['hospitalizations']):,}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom: 8px;">
                <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>
                <line x1="12" y1="9" x2="12" y2="13"></line>
                <line x1="12" y1="17" x2="12.01" y2="17"></line>
            </svg>
            <div class="metric-label">Life-Threatening</div>
            <div class="metric-value">{int(stats['life_threatening']):,}</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        st.markdown(f"""
        <div class="metric-card">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom: 8px;">
                <path d="M12 2v20M2 12h20"></path>
            </svg>
            <div class="metric-label">Deaths Reported</div>
            <div class="metric-value">{int(stats['deaths']):,}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom: 8px;">
                <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path>
                <circle cx="9" cy="7" r="4"></circle>
            </svg>
            <div class="metric-label">Avg Patient Age</div>
            <div class="metric-value">{stats['avg_patient_age']:.1f}</div>
            <div class="metric-delta">years</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        fatality_pct = (int(stats["deaths"]) / int(stats["total_events"]) * 100) if int(stats["total_events"]) > 0 else 0
        st.markdown(f"""
        <div class="metric-card">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom: 8px;">
                <line x1="18" y1="20" x2="18" y2="10"></line>
                <line x1="12" y1="20" x2="12" y2="4"></line>
                <line x1="6" y1="20" x2="6" y2="14"></line>
            </svg>
            <div class="metric-label">Fatality Rate</div>
            <div class="metric-value">{fatality_pct:.2f}%</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header" style="font-size: 1.5rem;">Risk & Demographics Analysis</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.markdown("#### Risk Classification Distribution")
        risk_df = normalize_risk_labels(load_risk_distribution())

        fig = px.bar(
            risk_df,
            x="risk_label",
            y="drug_count",
            color="risk_label",
            color_discrete_map=RISK_COLOR_MAP,
            labels={"drug_count": "Number of Drugs", "risk_label": "Risk Level"},
        )
        fig.update_layout(
            showlegend=False, 
            height=400,
            title_font=dict(size=18, family="Inter", color="#1f2937"),
            font=dict(family="Inter"),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor='#f3f4f6'),
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("#### Demographics by Sex")
        demo_df = load_event_details()

        fig = donut_chart(demo_df, values="event_count", names="patient_sex", title="", height=400)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("<br><br><br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header" style="font-size: 1.5rem;">Age Group Analysis</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("#### Events by Age Group")
    age_df = load_age_analysis()

    col1, col2 = st.columns([2, 1], gap="large")
    with col1:
        fig = px.bar(
            age_df,
            x="age_group",
            y="total_events",
            color="deaths",
            color_continuous_scale="Reds",
            labels={"total_events": "Total Events", "age_group": "Age Group", "deaths": "Deaths"},
        )
        fig.update_layout(
            height=300,
            font=dict(family="Inter"),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor='#f3f4f6'),
        )
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.dataframe(age_df, use_container_width=True, hide_index=True, height=300)

# HIGH RISK DRUGS VIEW
elif view == "High Risk Drugs":
    st.markdown('<div class="section-header">High Fatality Rate Drugs</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subheader">Drugs with highest percentage of fatal outcomes (minimum 10 events)</div>', unsafe_allow_html=True)

    high_risk_df = normalize_risk_labels(load_high_risk_drugs())

    col1, col2 = st.columns(2, gap="large")
    
    with col1:
        fig = px.bar(
            high_risk_df.head(10),
            x="drug_name",
            y="fatality_rate",
            color="death_reports",
            color_continuous_scale="Reds",
            labels={"fatality_rate": "Fatality Rate (%)", "drug_name": "Drug", "death_reports": "Deaths"},
        )
        fig.update_layout(
            height=400, 
            xaxis_tickangle=-45,
            font=dict(family="Inter"),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor='#f3f4f6'),
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        if len(high_risk_df) > 0:
            top_drug = high_risk_df.iloc[0]
            st.markdown(f"""
            <div class="alert-error">
                <strong>Highest Risk: {top_drug['drug_name']}</strong><br>
                Fatality Rate: {top_drug['fatality_rate']:.1f}%<br>
                Total Events: {int(top_drug['total_adverse_events']):,}<br>
                Deaths: {int(top_drug['death_reports']):,}
            </div>
            """, unsafe_allow_html=True)

        total_high_risk = len(high_risk_df[high_risk_df["fatality_rate"] > 10])
        
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Drugs >10% Fatality</div>
            <div class="metric-value">{total_high_risk}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("#### Complete High Risk Drug List")

    st.dataframe(
        high_risk_df,
        use_container_width=True,
        hide_index=True,
        height=400,
        column_config={
            "fatality_rate": st.column_config.NumberColumn("Fatality Rate", format="%.2f%%"),
            "total_adverse_events": st.column_config.NumberColumn("Total Events", format="%d"),
            "death_reports": st.column_config.NumberColumn("Deaths", format="%d"),
        },
    )

    csv = high_risk_df.to_csv(index=False)
    st.download_button("Export High Risk Drugs (CSV)", csv, "high_risk_drugs.csv", "text/csv")

# TOP DRUGS VIEW
elif view == "Top Drugs":
    st.markdown('<div class="section-header">Top 20 Drugs by Adverse Event Volume</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subheader">Most frequently reported adverse events in FAERS database</div>', unsafe_allow_html=True)

    top_drugs_df = normalize_risk_labels(load_top_drugs(20))

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Total Events (Top 20)</div>
            <div class="metric-value">{int(top_drugs_df['total_adverse_events'].sum()):,}</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Serious Events</div>
            <div class="metric-value">{int(top_drugs_df['serious_events'].sum()):,}</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Deaths</div>
            <div class="metric-value">{int(top_drugs_df['death_reports'].sum()):,}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2 = st.columns([3, 1])
    with col1:
        fig = px.scatter(
            top_drugs_df.head(15),
            x="total_adverse_events",
            y="serious_rate",
            size="death_reports",
            color="risk_label",
            hover_data=["drug_name"],
            labels={
                "total_adverse_events": "Total Adverse Events",
                "serious_rate": "Serious Event Rate (%)",
                "death_reports": "Deaths",
                "risk_label": "Risk Level",
            },
            color_discrete_map=RISK_COLOR_MAP,
        )
        fig.update_layout(
            height=500,
            font=dict(family="Inter"),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=True, gridcolor='#f3f4f6'),
            yaxis=dict(showgrid=True, gridcolor='#f3f4f6'),
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("#### Legend")
        st.markdown("**X-axis:** Total events")
        st.markdown("**Y-axis:** Serious percent")
        st.markdown("**Size:** Deaths")
        st.markdown("**Color:** Risk level")

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("#### Top 3 Drugs")
        for i in range(min(3, len(top_drugs_df))):
            drug = top_drugs_df.iloc[i]
            st.markdown(f"**{i+1}. {drug['drug_name']}**")
            st.caption(f"{int(drug['total_adverse_events']):,} events")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("#### Detailed Drug Data")

    display_df = top_drugs_df[
        [
            "drug_name",
            "total_adverse_events",
            "serious_events",
            "death_reports",
            "serious_rate",
            "fatality_rate",
            "avg_age",
            "risk_label",
        ]
    ].copy()

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        height=400,
        column_config={
            "serious_rate": st.column_config.NumberColumn("Serious %", format="%.2f%%"),
            "fatality_rate": st.column_config.NumberColumn("Fatal %", format="%.2f%%"),
            "avg_age": st.column_config.NumberColumn("Avg Age", format="%.1f"),
        },
    )

    csv = display_df.to_csv(index=False)
    st.download_button("Export Top Drugs (CSV)", csv, "top_drugs.csv", "text/csv")

# DEMOGRAPHICS VIEW
elif view == "Demographics":
    st.markdown('<div class="section-header">Patient Demographics Analysis</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subheader">Adverse events by patient characteristics</div>', unsafe_allow_html=True)

    demo_df = load_event_details()
    age_df = load_age_analysis()

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("#### Events by Sex")
        fig = px.bar(
            demo_df,
            x="patient_sex",
            y="event_count",
            color="death_count",
            color_continuous_scale="Reds",
            labels={"event_count": "Number of Events", "patient_sex": "Sex", "death_count": "Deaths"},
        )
        fig.update_layout(
            height=300,
            font=dict(family="Inter"),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor='#f3f4f6'),
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(demo_df, use_container_width=True, hide_index=True)

    with col2:
        st.markdown("#### Events by Age Group")

        fig = donut_chart(age_df, values="total_events", names="age_group", title="", height=300)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(age_df, use_container_width=True, hide_index=True)

# DRUG SEARCH VIEW
elif view == "Drug Search":
    st.markdown('<div class="section-header">Drug Safety Search</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subheader">Search for specific drugs in the FAERS database</div>', unsafe_allow_html=True)
    
    search_term = st.text_input("Enter drug name (partial match supported)", placeholder="e.g., LIPITOR, HUMIRA")

    if search_term:
        results_df = normalize_risk_labels(search_drug(search_term))

        if len(results_df) > 0:
            st.markdown(f"""
            <div class="info-box">
                <div class="info-box-title">Search Results</div>
                <div class="info-box-text">
                Found {len(results_df)} drug(s) matching '{search_term}'
                </div>
            </div>
            """, unsafe_allow_html=True)

            for idx, drug in results_df.iterrows():
                title = f"{drug['drug_name']} - {drug['risk_label']}"
                with st.expander(title, expanded=(idx == 0)):
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.markdown(f"""
                        <div class="metric-card">
                            <div class="metric-label">Total Events</div>
                            <div class="metric-value">{int(drug['total_adverse_events']):,}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with col2:
                        st.markdown(f"""
                        <div class="metric-card">
                            <div class="metric-label">Serious Events</div>
                            <div class="metric-value">{int(drug['serious_events']):,}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with col3:
                        st.markdown(f"""
                        <div class="metric-card">
                            <div class="metric-label">Deaths</div>
                            <div class="metric-value">{int(drug['death_reports']):,}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with col4:
                        avg_age_display = f"{drug['avg_age']:.1f}" if pd.notna(drug["avg_age"]) else "N/A"
                        st.markdown(f"""
                        <div class="metric-card">
                            <div class="metric-label">Avg Age</div>
                            <div class="metric-value">{avg_age_display}</div>
                        </div>
                        """, unsafe_allow_html=True)

                    st.markdown("<br>", unsafe_allow_html=True)

                    col1, col2 = st.columns(2, gap="large")
                    with col1:
                        st.markdown("**Safety Metrics**")
                        st.markdown(f"Serious Event Rate: **{drug['serious_rate']:.2f}%**")
                        st.markdown(f"Fatality Rate: **{drug['fatality_rate']:.2f}%**")
                        st.markdown(f"Severity Score: **{drug['severity_score']:.2f}** / 5.0")

                        if pd.notna(drug["fatality_rate"]):
                            if drug["fatality_rate"] > 10:
                                st.markdown('<div class="alert-error">High fatality rate detected</div>', unsafe_allow_html=True)
                            elif drug["fatality_rate"] > 5:
                                st.markdown('<div class="alert-warning">Elevated fatality rate</div>', unsafe_allow_html=True)

                    with col2:
                        st.markdown("**Event Details**")
                        st.markdown(f"Life-Threatening: **{int(drug['life_threatening_events']):,}**")
                        st.markdown(f"Hospitalizations: **{int(drug['hospitalization_events']):,}**")
                        st.markdown(f"Risk Classification: **{drug['risk_label']}**")

                    if pd.notna(drug["common_indications"]) and drug["common_indications"]:
                        st.markdown("<br>", unsafe_allow_html=True)
                        st.markdown("**Common Indications**")
                        indications = drug["common_indications"].split("|")[:5]
                        for indication in indications:
                            st.markdown(f"- {indication.strip()}")
        else:
            st.markdown(f"""
            <div class="alert-warning">
                No drugs found matching '{search_term}'
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="info-box">
            <div class="info-box-title">How to Search</div>
            <div class="info-box-text">
            Enter a drug name above to search. Partial matches are supported (e.g., "LIP" will find "LIPITOR").
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("#### Quick Search Examples")
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("LIPITOR", use_container_width=True):
                st.rerun()
        with col2:
            if st.button("HUMIRA", use_container_width=True):
                st.rerun()
        with col3:
            if st.button("DEPAKOTE", use_container_width=True):
                st.rerun()


# DATA ENGINEERING VIEW
elif view == "Data Engineering":
    st.markdown('<div class="section-header">Data Engineering Architecture</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subheader">End-to-end pipeline design and implementation</div>', unsafe_allow_html=True)
    
    # Architecture Overview
    st.markdown("### System Architecture")
    
    col1, col2 = st.columns([2, 1], gap="large")
    
    with col1:
        st.markdown("""
```
        ┌─────────────────────────────────────────────────────────┐
        │                    DATA SOURCES                          │
        │  • FDA OpenFDA API (Adverse Events)                     │
        │  • CMS Hospital Quality Data                             │
        └─────────────────────────────────────────────────────────┘
                              │
                              ↓
        ┌─────────────────────────────────────────────────────────┐
        │                 ORCHESTRATION LAYER                      │
        │  Apache Airflow (Docker)                                │
        │  • DAG: fda_data_ingestion                              │
        │  • DAG: dbt_transformation                              │
        │  • DAG: master_mediquality_pipeline                     │
        └─────────────────────────────────────────────────────────┘
                              │
                              ↓
        ┌─────────────────────────────────────────────────────────┐
        │              BRONZE LAYER (Raw Data)                     │
        │  Parquet Files - Partitioned by Date                    │
        │  /lakehouse/bronze/fda_adverse_events/dt=YYYY-MM-DD/    │
        └─────────────────────────────────────────────────────────┘
                              │
                              ↓
        ┌─────────────────────────────────────────────────────────┐
        │            SILVER LAYER (Cleaned Data)                   │
        │  dbt Models - DuckDB Tables                             │
        │  • stg_fda_events (age normalization)                   │
        │  • stg_cms_hospitals                                     │
        │  • Data quality validations                             │
        └─────────────────────────────────────────────────────────┘
                              │
                              ↓
        ┌─────────────────────────────────────────────────────────┐
        │             GOLD LAYER (Analytics)                       │
        │  dbt Models - Star Schema                               │
        │  • dim_drug, dim_hospital, dim_date                     │
        │  • fact_adverse_events                                   │
        │  • mart_drug_risk_profile                               │
        └─────────────────────────────────────────────────────────┘
                              │
                              ↓
        ┌─────────────────────────────────────────────────────────┐
        │              PRESENTATION LAYER                          │
        │  Streamlit Dashboard (This App)                         │
        └─────────────────────────────────────────────────────────┘
```
        """)
    
    with col2:
        st.markdown("#### Key Technologies")
        
        tech_stack = {
            "Orchestration": "Apache Airflow",
            "Storage": "DuckDB + Parquet",
            "Transformation": "dbt",
            "Visualization": "Streamlit + Plotly",
            "Containerization": "Docker Compose"
        }
        
        for tech, tool in tech_stack.items():
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{tech}</div>
                <div style="font-size: 1.1rem; font-weight: 600; color: #3b82f6; margin-top: 0.5rem;">
                    {tool}
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # Medallion Architecture
    st.markdown("### Medallion Architecture (Bronze/Silver/Gold)")
    
    tab1, tab2, tab3 = st.tabs(["Bronze Layer", "Silver Layer", "Gold Layer"])
    
    with tab1:
        st.markdown("""
        #### Bronze Layer: Raw Data Ingestion
        
        **Purpose:** Land raw data from external APIs with minimal transformation
        
        **Implementation:**
        - **Extraction**: Python operators using requests library
        - **Storage**: Parquet files partitioned by date (dt=YYYY-MM-DD)
        - **Schema**: Flexible - preserves original API structure
        - **Location**: /lakehouse/bronze/fda_adverse_events/
        
        **Key Features:**
        - Incremental loading (date-partitioned)
        - Rate limiting (240 requests/min for FDA API)
        - Error handling with retries
        - Metadata tracking (_ingestion_timestamp, _source)
        
        **Sample Code:**
```python
        def extract_adverse_events(start_date, end_date, limit):
            extractor = FDADataExtractor()
            df = extractor.extract_adverse_events(start_date, end_date, limit)
            df_flat = extractor.flatten_adverse_events(df)
            extractor.save_to_bronze(df_flat, 'adverse_events')
```
        """)
        
        st.markdown("**Bronze Data Statistics:**")
        try:
            bronze_stats = conn.execute("""
                SELECT 
                    COUNT(*) as total_records,
                    COUNT(DISTINCT safetyreportid) as unique_reports,
                    MIN(_ingestion_timestamp) as first_ingested,
                    MAX(_ingestion_timestamp) as last_ingested
                FROM main_bronze.bronze_fda_events
            """).df()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Records", f"{int(bronze_stats['total_records'].iloc[0]):,}")
            with col2:
                st.metric("Unique Reports", f"{int(bronze_stats['unique_reports'].iloc[0]):,}")
            with col3:
                st.metric("First Ingested", bronze_stats['first_ingested'].iloc[0].strftime('%Y-%m-%d'))
            with col4:
                st.metric("Last Ingested", bronze_stats['last_ingested'].iloc[0].strftime('%Y-%m-%d'))
        except:
            st.info("Bronze layer statistics unavailable")
    
    with tab2:
        st.markdown("""
        #### Silver Layer: Data Cleansing & Standardization
        
        **Purpose:** Clean, validate, and standardize raw data
        
        **Implementation:**
        - **Tool**: dbt (data build tool)
        - **Storage**: DuckDB tables
        - **Models**: stg_fda_events, stg_cms_hospitals, stg_cms_infections
        
        **Key Transformations:**
        
        1. **Age Normalization** (Critical Bug Fix)
```sql
        CASE patient_age_unit
            WHEN '800' THEN 'Decade'
            WHEN '801' THEN 'Year'    -- Fixed: was incorrectly 'Month'
            WHEN '802' THEN 'Month'
            WHEN '803' THEN 'Week'
            WHEN '804' THEN 'Day'
            WHEN '805' THEN 'Hour'
        END
        
        -- Convert all to years
        CASE patient_age_unit
            WHEN 'Decade' THEN patient_age * 10.0
            WHEN 'Year' THEN patient_age
            WHEN 'Month' THEN patient_age / 12.0
            WHEN 'Week' THEN patient_age / 52.0
            WHEN 'Day' THEN patient_age / 365.0
            WHEN 'Hour' THEN patient_age / 8760.0
        END as patient_age_years
```
        
        2. **Data Type Casting**
```sql
        TRY_CAST(patient_age as DECIMAL(10,2))
        TRY_CAST(STRPTIME(receivedate, '%Y%m%d') as DATE)
```
        
        3. **Categorical Standardization**
```sql
        CASE patient_sex
            WHEN '1' THEN 'Male'
            WHEN '2' THEN 'Female'
            ELSE 'Unknown'
        END
```
        
        **Data Quality:**
        - NULL handling
        - Deduplication
        - Type validation
        - Unit conversion (age to years)
        """)
        
        st.markdown("**Silver Data Quality Metrics:**")
        try:
            silver_stats = conn.execute("""
                SELECT 
                    COUNT(*) as total_records,
                    COUNT(DISTINCT event_id) as unique_events,
                    COUNT(patient_age_years) as records_with_age,
                    ROUND(AVG(patient_age_years), 1) as avg_age
                FROM main_silver.stg_fda_events
            """).df()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Records", f"{int(silver_stats['total_records'].iloc[0]):,}")
            with col2:
                st.metric("Unique Events", f"{int(silver_stats['unique_events'].iloc[0]):,}")
            with col3:
                pct_with_age = (silver_stats['records_with_age'].iloc[0] / silver_stats['total_records'].iloc[0] * 100)
                st.metric("% With Age Data", f"{pct_with_age:.1f}%")
            with col4:
                st.metric("Average Age", f"{silver_stats['avg_age'].iloc[0]:.1f} yrs")
        except:
            st.info("Silver layer statistics unavailable")
    
    with tab3:
        st.markdown("""
        #### Gold Layer: Analytics-Ready Data Marts
        
        **Purpose:** Business-ready star schema for analytics
        
        **Implementation:**
        - **Architecture**: Star schema (dimensions + facts + marts)
        - **Refresh**: Incremental updates via dbt
        - **Optimization**: Partitioning, indexing, aggregations
        
        **Data Models:**
        
        **Dimensions:**
        - `dim_drug`: Drug master data
        - `dim_hospital`: Hospital attributes
        - `dim_date`: Date dimension
        
        **Facts:**
        - `fact_adverse_events`: Grain = one adverse event record
        - `fact_hospital_quality`: Hospital performance metrics
        
        **Marts:**
        - `mart_drug_risk_profile`: Pre-aggregated drug safety metrics
        - `mart_hospital_safety_scorecard`: Hospital safety scores
        
        **Sample Mart SQL:**
```sql
        SELECT 
            drug_name,
            COUNT(DISTINCT event_key) as total_adverse_events,
            SUM(death_count) as death_reports,
            ROUND(SUM(death_count) * 100.0 / COUNT(*), 2) as fatality_rate,
            CASE 
                WHEN SUM(death_count) * 100.0 / COUNT(*) > 15 THEN 'High Risk'
                WHEN SUM(death_count) * 100.0 / COUNT(*) > 5 THEN 'Moderate Risk'
                ELSE 'Low Risk'
            END as risk_classification
        FROM fact_adverse_events
        GROUP BY drug_name
```
        """)
        
        st.markdown("**Gold Layer Statistics:**")
        try:
            gold_stats = conn.execute("""
                SELECT 
                    (SELECT COUNT(*) FROM main_gold.dim_drug) as total_drugs,
                    (SELECT COUNT(*) FROM main_gold.fact_adverse_events) as total_facts,
                    (SELECT COUNT(*) FROM main_gold.mart_drug_risk_profile) as mart_records
            """).df()
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Dimension: Drugs", f"{int(gold_stats['total_drugs'].iloc[0]):,}")
            with col2:
                st.metric("Fact: Events", f"{int(gold_stats['total_facts'].iloc[0]):,}")
            with col3:
                st.metric("Mart: Risk Profiles", f"{int(gold_stats['mart_records'].iloc[0]):,}")
        except:
            st.info("Gold layer statistics unavailable")
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # Technical Highlights
    st.markdown("### Technical Highlights & Challenges")
    
    col1, col2 = st.columns(2, gap="large")
    
    with col1:
        st.markdown("""
        #### Key Engineering Decisions
        
        **DuckDB for Analytics:**
        - Columnar storage for fast aggregations
        - Embedded database (no separate server)
        - Native Parquet support
        - OLAP-optimized query engine
        
        **Parquet for Data Lake:**
        - Compressed columnar format
        - Schema evolution support
        - Efficient for analytical queries
        - S3-compatible (future cloud migration)
        
        **dbt for Transformations:**
        - SQL-based transformations
        - Version control for data logic
        - Built-in testing framework
        - Dependency management (DAG)
        
        **Docker for Deployment:**
        - Consistent environments
        - Easy local development
        - Production-like setup
        - Simple orchestration
        """)
    
    with col2:
        st.markdown("""
        #### Challenges Solved
        
        **1. Age Unit Bug**
        - **Problem**: FDA codes (801=Year) misinterpreted as months
        - **Impact**: All patients appeared pediatric (age/12)
        - **Solution**: Fixed code mapping + unit conversion
        - **Result**: Diverse age distribution (0-97 years)
        
        **2. Database Locking**
        - **Problem**: DuckDB single-writer limitation
        - **Solution**: Coordinated Airflow DAG scheduling
        - **Result**: No concurrent write conflicts
        
        **3. API Rate Limiting**
        - **Problem**: FDA API limits (240 req/min)
        - **Solution**: Custom rate limiter with backoff
        - **Result**: Reliable data extraction
        
        **4. Data Quality**
        - **Problem**: NULL values, type mismatches
        - **Solution**: TRY_CAST, validation in Silver layer
        - **Result**: Clean, analytics-ready data
        """)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # Pipeline Performance
    st.markdown("### Pipeline Performance")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">Ingestion Time</div>
            <div class="metric-value">~2 min</div>
            <div class="metric-delta">5,000 records</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">Transformation Time</div>
            <div class="metric-value">~1 min</div>
            <div class="metric-delta">13 dbt models</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">Total Pipeline</div>
            <div class="metric-value">~3 min</div>
            <div class="metric-delta">End-to-end</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">Database Size</div>
            <div class="metric-value">~5 MB</div>
            <div class="metric-delta">DuckDB file</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # Code Quality
    st.markdown("### Code Quality & Best Practices")
    
    practices = {
        "Version Control": "Git with feature branches",
        "Testing": "dbt tests for data quality",
        "Documentation": "Inline comments + dbt docs",
        "Error Handling": "Retries with exponential backoff",
        "Logging": "Airflow task logs + dbt run logs",
        "Monitoring": "DAG success/failure tracking"
    }
    
    cols = st.columns(3)
    for idx, (practice, implementation) in enumerate(practices.items()):
        with cols[idx % 3]:
            st.markdown(f"**{practice}**")
            st.caption(implementation)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # Future Enhancements
    st.markdown("""
    <div class="info-box">
        <div class="info-box-title">Future Enhancements</div>
        <div class="info-box-text">
        <strong>Scalability:</strong> Migrate to cloud (AWS S3 + Athena/Snowflake)<br>
        <strong>Real-time:</strong> Kafka streaming for live event ingestion<br>
        <strong>ML:</strong> Predictive models for risk classification<br>
        <strong>Data Quality:</strong> Great Expectations framework integration<br>
        <strong>Monitoring:</strong> Grafana dashboards for pipeline health
        </div>
    </div>
    """, unsafe_allow_html=True)

# Footer
st.markdown("<br><br>", unsafe_allow_html=True)
st.markdown("""
<div class="info-box">
    <div class="info-box-text" style="text-align: center;">
    FDA Drug Safety Dashboard | Data Engineering Portfolio Project | Not for Clinical Use
    </div>
</div>
""", unsafe_allow_html=True)
