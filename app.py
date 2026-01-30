"""
PROJECT DRISHTI: Predictive Geospatial Intelligence Dashboard
Team UIDAI_6757 - DRAM Analytical Framework Implementation
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import warnings
import glob
import os

warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURATION
# ============================================================================
st.set_page_config(
    page_title="PROJECT DRISHTI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1e3a8a;
        text-align: center;
        padding: 1rem;
        background: linear-gradient(90deg, #dbeafe 0%, #e0e7ff 100%);
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #475569;
        text-align: center;
        margin-top: -1rem;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .dram-section {
        background: #f8fafc;
        padding: 2rem;
        border-radius: 10px;
        border-left: 5px solid #3b82f6;
        margin-top: 2rem;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# DATA INGESTION ENGINE
# ============================================================================
@st.cache_data(show_spinner=False)
def load_and_merge_data():
    """
    Auto-discovery and merging of Aadhaar datasets
    Implements DRAM Framework data pipeline
    """
    
    # --- FIXED PATHS FOR YOUR FOLDER STRUCTURE ---
    # We add 'data/' because your files are inside the data folder
    base_path = "data" 
    
    data_dirs = {
        'enrolment': f'{base_path}/api_data_aadhar_enrolment',
        'demographic': f'{base_path}/api_data_aadhar_demographic',
        'biometric': f'{base_path}/api_data_aadhar_biometric'
    }
    
    datasets = {}
    
    # Load each dataset type
    for key, dirname in data_dirs.items():
        # Recursive search for CSVs to handle nested folders
        csv_files = glob.glob(f"{dirname}/**/*.csv", recursive=True)
        
        # Fallback: simple search if recursive fails or returns nothing
        if not csv_files:
            csv_files = glob.glob(f"{dirname}/*.csv")
        
        if not csv_files:
            st.error(f"❌ No CSV files found in {dirname}. Please check your 'data' folder structure.")
            return None
        
        # Concatenate all CSV chunks
        df_list = []
        for csv_file in csv_files:
            try:
                df_chunk = pd.read_csv(csv_file, encoding='utf-8')
                # Standardize column names (strip whitespace)
                df_chunk.columns = df_chunk.columns.str.strip()
                df_list.append(df_chunk)
            except Exception as e:
                st.warning(f"Skipping {os.path.basename(csv_file)}: {str(e)}")
        
        if df_list:
            datasets[key] = pd.concat(df_list, ignore_index=True)
    
    # Verify all datasets loaded
    if len(datasets) != 3:
        st.error("❌ Failed to load all three datasets. Make sure 'data' folder has all 3 subfolders.")
        return None
    
    # ========================================================================
    # AGGREGATION BY STATE & DISTRICT
    # ========================================================================
    
    # Helper to safe sum columns that might be missing
    def safe_agg(df, cols):
        agg_dict = {}
        for col in cols:
            if col in df.columns:
                agg_dict[col] = 'sum'
        return agg_dict

    # Enrolment data aggregation
    if 'age_0_5' in datasets['enrolment'].columns:
        enrol_agg = datasets['enrolment'].groupby(['state', 'district']).agg({
            'age_0_5': 'sum',           # Future Liability (Infants)
            'age_5_17': 'sum',
            'age_18_greater': 'sum'
        }).reset_index()
    else:
        st.error("Column 'age_0_5' missing in Enrolment data.")
        return None
    
    # Demographic data aggregation
    # Handle variations in column name for Demographic Update
    demo_col = 'demo_age_17_' if 'demo_age_17_' in datasets['demographic'].columns else 'demo_age_18_greater'
    if demo_col in datasets['demographic'].columns:
        demo_agg = datasets['demographic'].groupby(['state', 'district']).agg({
            demo_col: 'sum'       # Migration Stress (Adults)
        }).reset_index()
        # Rename for consistency if needed
        if demo_col != 'demo_age_17_':
            demo_agg = demo_agg.rename(columns={demo_col: 'demo_age_17_'})
    else:
        st.error("Demographic age column missing.")
        return None
    
    # Biometric data aggregation
    if 'bio_age_5_17' in datasets['biometric'].columns:
        bio_agg = datasets['biometric'].groupby(['state', 'district']).agg({
            'bio_age_5_17': 'sum'       # Current Load (Children)
        }).reset_index()
    else:
        st.error("Column 'bio_age_5_17' missing in Biometric data.")
        return None
    
    # ========================================================================
    # MASTER DATASET MERGE (Outer Join)
    # ========================================================================
    
    master = enrol_agg.merge(demo_agg, on=['state', 'district'], how='outer')
    master = master.merge(bio_agg, on=['state', 'district'], how='outer')
    
    # Fill missing values with 0
    master = master.fillna(0)
    
    # ========================================================================
    # DRAM ANALYTICAL CALCULATIONS
    # ========================================================================
    
    # Migration Stress: High volume of adult demographic updates
    master['Migration_Stress'] = master['demo_age_17_']
    
    # Future Liability: Infants who will need biometric update in 5 years
    master['Future_Liability'] = master['age_0_5']
    
    # Current Load: Children needing immediate biometric services
    master['Current_Load'] = master['bio_age_5_17']
    
    # Create composite location identifier
    master['Location'] = master['state'] + ' - ' + master['district']
    
    return master

# ============================================================================
# DASHBOARD HEADER
# ============================================================================
st.markdown('<div class="main-header">🎯 PROJECT DRISHTI</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Predictive Geospatial Intelligence for Aadhaar Infrastructure</div>', unsafe_allow_html=True)

# ============================================================================
# LOAD DATA
# ============================================================================
with st.spinner('🔄 Loading DRAM Analytics Engine...'):
    master_df = load_and_merge_data()

if master_df is None:
    st.error("Failed to load data. Please check the data files.")
    st.stop()

# ============================================================================
# SIDEBAR FILTERS
# ============================================================================
st.sidebar.markdown("### 🎛️ Control Panel")

# State filter
states = ['All States'] + sorted(master_df['state'].unique().tolist())
selected_state = st.sidebar.selectbox('Select State', states)

# Apply filter
if selected_state != 'All States':
    filtered_df = master_df[master_df['state'] == selected_state].copy()
else:
    filtered_df = master_df.copy()

# Add info section
st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 DRAM Framework")
st.sidebar.info("""
**D**emographic Analytics  
**R**esource Allocation  
**A**gent Mobilization  
**M**igration Intelligence
""")

st.sidebar.markdown("---")
st.sidebar.markdown("### 👥 Team UIDAI_6757")
st.sidebar.caption("Powered by Advanced Analytics")

# ============================================================================
# TOP-LEVEL KPIs
# ============================================================================
st.markdown("### 📈 Strategic Intelligence Metrics")

col1, col2, col3, col4 = st.columns(4)

# Calculate KPIs
total_enrolments = int(filtered_df['Future_Liability'].sum())
migration_threshold = filtered_df['Migration_Stress'].quantile(0.90)
# Handle edge case where data might be sparse
if np.isnan(migration_threshold): migration_threshold = 0
    
critical_hotspots = int((filtered_df['Migration_Stress'] >= migration_threshold).sum())
projected_liability_2030 = int(filtered_df['Future_Liability'].sum())
current_deficit = int(filtered_df['Current_Load'].sum())

with col1:
    st.metric(
        label="👶 Total Infant Enrolments",
        value=f"{total_enrolments:,}",
        delta="0-5 years cohort"
    )

with col2:
    st.metric(
        label="🚨 Critical Migration Hotspots",
        value=f"{critical_hotspots}",
        delta="Top 10% districts"
    )

with col3:
    st.metric(
        label="📅 Projected Liability (2030)",
        value=f"{projected_liability_2030:,}",
        delta="Future demand forecast"
    )

with col4:
    st.metric(
        label="⚡ Current Biometric Deficit",
        value=f"{current_deficit:,}",
        delta="Active children 5-17"
    )

st.markdown("---")

# ============================================================================
# VISUALIZATION SECTION
# ============================================================================
st.markdown("### 📊 DRAM Visual Analytics")

# Create three columns for charts
chart_col1, chart_col2, chart_col3 = st.columns(3)

# ========================================================================
# CHART 1: TOP 10 MIGRATION HOTSPOTS (RED PALETTE)
# ========================================================================
with chart_col1:
    st.markdown("#### 🔴 Top 10 Migration Hotspots")
    
    top_migration = filtered_df.nlargest(10, 'Migration_Stress')[['Location', 'Migration_Stress']].copy()
    
    fig1 = px.bar(
        top_migration,
        x='Migration_Stress',
        y='Location',
        orientation='h',
        color='Migration_Stress',
        color_continuous_scale='Reds',
        labels={'Migration_Stress': 'Adult Updates', 'Location': 'District'}
    )
    
    fig1.update_layout(
        height=400,
        showlegend=False,
        margin=dict(l=0, r=0, t=30, b=0),
        plot_bgcolor='white',
        paper_bgcolor='white'
    )
    
    fig1.update_yaxes(tickfont=dict(size=10))
    
    st.plotly_chart(fig1, use_container_width=True)

# ========================================================================
# CHART 2: BIOMETRIC TIME-BOMB 2030 FORECAST (BLUE PALETTE)
# ========================================================================
with chart_col2:
    st.markdown("#### 🔵 Biometric Time-Bomb: 2030 Forecast")
    
    top_liability = filtered_df.nlargest(10, 'Future_Liability')[['Location', 'Future_Liability']].copy()
    
    fig2 = px.bar(
        top_liability,
        x='Future_Liability',
        y='Location',
        orientation='h',
        color='Future_Liability',
        color_continuous_scale='Blues',
        labels={'Future_Liability': 'Projected Demand', 'Location': 'District'}
    )
    
    fig2.update_layout(
        height=400,
        showlegend=False,
        margin=dict(l=0, r=0, t=30, b=0),
        plot_bgcolor='white',
        paper_bgcolor='white'
    )
    
    fig2.update_yaxes(tickfont=dict(size=10))
    
    st.plotly_chart(fig2, use_container_width=True)

# ========================================================================
# CHART 3: CURRENT BIOMETRIC DEFICIT (GREEN PALETTE)
# ========================================================================
with chart_col3:
    st.markdown("#### 🟢 Current Biometric Deficit")
    
    top_current = filtered_df.nlargest(10, 'Current_Load')[['Location', 'Current_Load']].copy()
    
    fig3 = px.bar(
        top_current,
        x='Current_Load',
        y='Location',
        orientation='h',
        color='Current_Load',
        color_continuous_scale='Greens',
        labels={'Current_Load': 'Active Children', 'Location': 'District'}
    )
    
    fig3.update_layout(
        height=400,
        showlegend=False,
        margin=dict(l=0, r=0, t=30, b=0),
        plot_bgcolor='white',
        paper_bgcolor='white'
    )
    
    fig3.update_yaxes(tickfont=dict(size=10))
    
    st.plotly_chart(fig3, use_container_width=True)

st.markdown("---")

# ============================================================================
# THE "WOW" FEATURE: DRAM ACTION PLAN
# ============================================================================
st.markdown('<div class="dram-section">', unsafe_allow_html=True)
st.markdown("### 🎯 DRAM ACTION PLAN: Operational Protocol")
st.markdown("**Intelligent Resource Allocation Matrix**")

# Calculate thresholds
migration_top_10_threshold = filtered_df['Migration_Stress'].quantile(0.90)
liability_top_20_threshold = filtered_df['Future_Liability'].quantile(0.80)

if np.isnan(migration_top_10_threshold): migration_top_10_threshold = 0
if np.isnan(liability_top_20_threshold): liability_top_20_threshold = 0

# Create action plan dataframe
action_df = filtered_df[
    (filtered_df['Migration_Stress'] >= migration_top_10_threshold) | 
    (filtered_df['Future_Liability'] >= liability_top_20_threshold)
].copy()

# Apply recommendations
def assign_recommendation(row):
    recommendations = []
    
    if row['Migration_Stress'] >= migration_top_10_threshold:
        recommendations.append("🚐 Deploy 'M-Seva' Mobile Van")
    
    if row['Future_Liability'] >= liability_top_20_threshold:
        recommendations.append("🏫 Activate 'Vidya-Setu' School Camps")
    
    return " | ".join(recommendations) if recommendations else "✓ Standard Operations"

if not action_df.empty:
    action_df['Recommendation'] = action_df.apply(assign_recommendation, axis=1)

    # Priority scoring
    action_df['Priority_Score'] = (
        action_df['Migration_Stress'] * 0.4 + 
        action_df['Future_Liability'] * 0.6
    )

    # Sort by priority
    action_df = action_df.sort_values('Priority_Score', ascending=False)

    # Display action plan
    display_columns = ['state', 'district', 'Migration_Stress', 'Future_Liability', 'Current_Load', 'Recommendation']
    action_display = action_df[display_columns].head(20).copy()

    action_display.columns = ['State', 'District', 'Migration Stress', 'Future Liability', 'Current Load', 'Action Required']

    st.dataframe(
        action_display,
        use_container_width=True,
        height=400,
        hide_index=True
    )

    # Summary statistics
    col_a, col_b, col_c = st.columns(3)

    with col_a:
        mseva_count = action_df[action_df['Recommendation'].str.contains('M-Seva', na=False)].shape[0]
        st.metric("🚐 M-Seva Deployments", mseva_count)

    with col_b:
        vidya_count = action_df[action_df['Recommendation'].str.contains('Vidya-Setu', na=False)].shape[0]
        st.metric("🏫 Vidya-Setu Camps", vidya_count)

    with col_c:
        total_actions = action_df.shape[0]
        st.metric("📋 Total Action Items", total_actions)
else:
    st.info("No critical districts identified based on current thresholds.")

st.markdown('</div>', unsafe_allow_html=True)

# ============================================================================
# GEOGRAPHIC INTELLIGENCE HEATMAP
# ============================================================================
st.markdown("---")
st.markdown("### 🗺️ Geographic Intelligence Heatmap")

# State-level aggregation for heatmap
state_summary = filtered_df.groupby('state').agg({
    'Migration_Stress': 'sum',
    'Future_Liability': 'sum',
    'Current_Load': 'sum'
}).reset_index()

state_summary = state_summary.sort_values('Migration_Stress', ascending=False).head(15)

if not state_summary.empty:
    fig_heatmap = go.Figure(data=go.Heatmap(
        z=[state_summary['Migration_Stress'].values,
           state_summary['Future_Liability'].values,
           state_summary['Current_Load'].values],
        x=state_summary['state'].values,
        y=['Migration Stress', 'Future Liability', 'Current Load'],
        colorscale='RdYlBu_r',
        text=[[f'{val:,.0f}' for val in state_summary['Migration_Stress'].values],
              [f'{val:,.0f}' for val in state_summary['Future_Liability'].values],
              [f'{val:,.0f}' for val in state_summary['Current_Load'].values]],
        texttemplate='%{text}',
        textfont={"size": 10},
        hoverongaps=False
    ))

    fig_heatmap.update_layout(
        height=300,
        xaxis={'side': 'bottom'},
        yaxis={'side': 'left'},
        margin=dict(l=0, r=0, t=30, b=0)
    )

    st.plotly_chart(fig_heatmap, use_container_width=True)

# ============================================================================
# FOOTER
# ============================================================================
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #64748b; padding: 1rem;'>
    <strong>PROJECT DRISHTI</strong> | Team UIDAI_6757 | DRAM Analytical Framework v2.0<br>
    <em>Predictive Intelligence for Strategic Resource Allocation</em>
</div>
""", unsafe_allow_html=True)