"""
FDA Drug Safety Dashboard
Adverse Event Monitoring & Risk Analysis
"""

import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px

# -------------------------
# Page config (theme-aware)
# -------------------------
st.set_page_config(
    page_title="FDA Drug Safety Dashboard",
    page_icon=None,  # no emojis; Streamlit expects emoji or path, so None keeps it clean
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------------
# Minimal CSS: avoid colors so themes work (dark/light)
# -------------------------
st.markdown(
    """
    <style>
        .main { padding: 2rem; }
        [data-testid="stMetricValue"] { font-size: 2rem; }
        .stAlert { margin: 1rem 0; }
    </style>
    """,
    unsafe_allow_html=True
)

# -------------------------
# Helpers
# -------------------------
RISK_LABEL_MAP = {
    # Keep your raw categories, but display a clearer label
    "Minimal Data": "Minimal Risk (Public)",
    "Low Risk": "Low Risk",
    "Moderate Risk": "Moderate Risk",
    "High Risk": "High Risk",
}

RISK_COLOR_MAP = {
    "Low Risk": "#34a853",
    "Minimal Risk (Public)": "#fbbc04",
    "Moderate Risk": "#ff9800",
    "High Risk": "#ea4335",
}


def normalize_risk_labels(df: pd.DataFrame, col: str = "risk_classification") -> pd.DataFrame:
    out = df.copy()
    out["risk_label"] = out[col].map(RISK_LABEL_MAP).fillna(out[col])
    return out


def donut_chart(df: pd.DataFrame, values: str, names: str, height: int = 400):
    fig = px.pie(df, values=values, names=names, hole=0.4)
    fig.update_layout(height=height)
    return fig


# -------------------------
# Database connection
# -------------------------
@st.cache_resource
def get_db():
    return duckdb.connect("/app/lakehouse/mediquality.duckdb", read_only=True)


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
    # Note: this is vulnerable to SQL injection if exposed publicly.
    # For a portfolio app it's OK, but production should parameterize.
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
# Sidebar (no emojis)
# -------------------------
with st.sidebar:
    st.header("FDA Drug Safety")
    st.caption("Adverse Event Intelligence")
    st.divider()

    view = st.radio(
        "Select View",
        ["Overview", "High Risk Drugs", "Top Drugs", "Demographics", "Drug Search"],
        label_visibility="collapsed",
    )

    st.divider()
    st.subheader("Data Source")
    st.caption("FDA Adverse Event Reporting System (FAERS)")
    st.divider()
    st.caption("Portfolio Project - Jeffrey Olney")

# -------------------------
# Main content
# -------------------------
st.title("FDA Drug Safety Dashboard")
st.caption("Monitoring Adverse Drug Events and Patient Safety")
st.divider()

# OVERVIEW VIEW
if view == "Overview":
    stats = load_overview_stats()

    st.subheader("Platform Overview")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Drugs Monitored", f"{int(stats['total_drugs']):,}")
        st.metric("Total Events", f"{int(stats['total_events']):,}")
    with col2:
        st.metric("Serious Events", f"{int(stats['serious_events']):,}")
        st.metric("Hospitalizations", f"{int(stats['hospitalizations']):,}")
    with col3:
        st.metric("Life-Threatening", f"{int(stats['life_threatening']):,}")
        st.metric("Deaths Reported", f"{int(stats['deaths']):,}")
    with col4:
        st.metric("Avg Patient Age", f"{stats['avg_patient_age']:.1f} years")
        fatality_pct = (int(stats["deaths"]) / int(stats["total_events"]) * 100) if int(stats["total_events"]) > 0 else 0
        st.metric("Fatality Rate", f"{fatality_pct:.2f}%")

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Risk Classification Distribution")
        risk_df = normalize_risk_labels(load_risk_distribution())

        fig = px.bar(
            risk_df,
            x="risk_label",
            y="drug_count",
            color="risk_label",
            color_discrete_map=RISK_COLOR_MAP,
            labels={"drug_count": "Number of Drugs", "risk_label": "Risk Level"},
        )
        fig.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Demographics by Sex")
        demo_df = load_event_details()

        # Donut (was pie)
        fig = donut_chart(demo_df, values="event_count", names="patient_sex", height=400)
        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.subheader("Events by Age Group")
    age_df = load_age_analysis()

    col1, col2 = st.columns([2, 1])
    with col1:
        fig = px.bar(
            age_df,
            x="age_group",
            y="total_events",
            color="deaths",
            color_continuous_scale="Reds",
            labels={"total_events": "Total Events", "age_group": "Age Group", "deaths": "Deaths"},
        )
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.dataframe(age_df, use_container_width=True, hide_index=True, height=300)

# HIGH RISK DRUGS VIEW
elif view == "High Risk Drugs":
    st.subheader("High Fatality Rate Drugs")
    st.caption("Drugs with highest percentage of fatal outcomes (minimum 10 events)")

    high_risk_df = normalize_risk_labels(load_high_risk_drugs())

    col1, col2 = st.columns([2, 1])
    with col1:
        fig = px.bar(
            high_risk_df.head(10),
            x="drug_name",
            y="fatality_rate",
            color="death_reports",
            color_continuous_scale="Reds",
            labels={"fatality_rate": "Fatality Rate (%)", "drug_name": "Drug", "death_reports": "Deaths"},
        )
        fig.update_layout(height=400, xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Key Insights")

        if len(high_risk_df) > 0:
            top_drug = high_risk_df.iloc[0]
            st.error(f"Highest Risk: {top_drug['drug_name']}")
            st.caption(f"Fatality Rate: {top_drug['fatality_rate']:.1f}%")
            st.caption(f"Total Events: {int(top_drug['total_adverse_events']):,}")
            st.caption(f"Deaths: {int(top_drug['death_reports']):,}")

        total_high_risk = len(high_risk_df[high_risk_df["fatality_rate"] > 10])
        st.metric("Drugs >10% Fatality", total_high_risk)

    st.divider()
    st.subheader("Complete High Risk Drug List")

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
    st.subheader("Top 20 Drugs by Adverse Event Volume")

    top_drugs_df = normalize_risk_labels(load_top_drugs(20))

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Events (Top 20)", f"{int(top_drugs_df['total_adverse_events'].sum()):,}")
    with col2:
        st.metric("Serious Events", f"{int(top_drugs_df['serious_events'].sum()):,}")
    with col3:
        st.metric("Deaths", f"{int(top_drugs_df['death_reports'].sum()):,}")

    st.divider()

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
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Legend")
        st.caption("X-axis: Total events")
        st.caption("Y-axis: Serious percent")
        st.caption("Size: Deaths")
        st.caption("Color: Risk level")

        st.divider()
        st.subheader("Top 3 Drugs")
        for i in range(min(3, len(top_drugs_df))):
            drug = top_drugs_df.iloc[i]
            st.markdown(f"**{i+1}. {drug['drug_name']}**")
            st.caption(f"{int(drug['total_adverse_events']):,} events")

    st.divider()
    st.subheader("Detailed Drug Data")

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
    st.subheader("Patient Demographics Analysis")

    demo_df = load_event_details()
    age_df = load_age_analysis()

    col1, col2 = st.columns(2)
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
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(demo_df, use_container_width=True, hide_index=True)

    with col2:
        st.markdown("#### Events by Age Group")

        # Donut (was pie)
        fig = donut_chart(age_df, values="total_events", names="age_group", height=300)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(age_df, use_container_width=True, hide_index=True)

# DRUG SEARCH VIEW
elif view == "Drug Search":
    st.subheader("Drug Safety Search")
    search_term = st.text_input("Enter drug name (partial match supported)", placeholder="e.g., LIPITOR, HUMIRA")

    if search_term:
        results_df = normalize_risk_labels(search_drug(search_term))

        if len(results_df) > 0:
            st.success(f"Found {len(results_df)} drug(s) matching '{search_term}'")

            for idx, drug in results_df.iterrows():
                title = f"{drug['drug_name']} - {drug['risk_label']}"
                with st.expander(title, expanded=(idx == 0)):
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Events", f"{int(drug['total_adverse_events']):,}")
                    with col2:
                        st.metric("Serious Events", f"{int(drug['serious_events']):,}")
                    with col3:
                        st.metric("Deaths", f"{int(drug['death_reports']):,}")
                    with col4:
                        st.metric("Avg Age", f"{drug['avg_age']:.1f}" if pd.notna(drug["avg_age"]) else "N/A")

                    st.divider()

                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**Safety Metrics**")
                        st.markdown(f"Serious Event Rate: **{drug['serious_rate']:.2f}%**")
                        st.markdown(f"Fatality Rate: **{drug['fatality_rate']:.2f}%**")
                        st.markdown(f"Severity Score: **{drug['severity_score']:.2f}** / 5.0")

                        if pd.notna(drug["fatality_rate"]):
                            if drug["fatality_rate"] > 10:
                                st.error("High fatality rate detected")
                            elif drug["fatality_rate"] > 5:
                                st.warning("Elevated fatality rate")

                    with col2:
                        st.markdown("**Event Details**")
                        st.markdown(f"Life-Threatening: **{int(drug['life_threatening_events']):,}**")
                        st.markdown(f"Hospitalizations: **{int(drug['hospitalization_events']):,}**")
                        st.markdown(f"Risk Classification: **{drug['risk_label']}**")

                    if pd.notna(drug["common_indications"]) and drug["common_indications"]:
                        st.divider()
                        st.markdown("**Common Indications**")
                        indications = drug["common_indications"].split("|")[:5]
                        for indication in indications:
                            st.markdown(f"- {indication.strip()}")
        else:
            st.warning(f"No drugs found matching '{search_term}'")
    else:
        st.info("Enter a drug name above to search.")
        st.divider()
        st.subheader("Quick Search Examples")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.button("LIPITOR")
        with col2:
            st.button("HUMIRA")
        with col3:
            st.button("DEPAKOTE")

# Footer
st.divider()
st.caption("FDA Drug Safety Dashboard | Data Engineering Portfolio Project | Not for Clinical Use")