import streamlit as st
import pyreadstat
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io

# Set page config
st.set_page_config(
    page_title="SPSS Visualizer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_data
def load_spss_file(uploaded_file):
    """Load SPSS file and return dataframe and metadata"""
    try:
        # Save uploaded file temporarily
        with open("temp.sav", "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        # Read SPSS file
        df, meta = pyreadstat.read_sav("temp.sav")
        
        # Extract metadata
        metadata = {
            'filename': uploaded_file.name,
            'rows': len(df),
            'columns': len(df.columns),
            'column_names': list(df.columns),
            'column_labels': meta.column_names_to_labels if meta.column_names_to_labels else {},
            'value_labels': {k: v for k, v in meta.value_labels.items()} if meta.value_labels else {},
            'variable_types': {col: str(df[col].dtype) for col in df.columns}
        }
        
        return df, metadata
    except Exception as e:
        st.error(f"Error loading SPSS file: {str(e)}")
        return None, None

def get_column_label(column, metadata):
    """Get friendly label for column"""
    if column in metadata['column_labels']:
        return f"{metadata['column_labels'][column]} ({column})"
    return column

def calculate_summary_stats(df):
    """Calculate summary statistics for numeric columns"""
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    summary = {}
    
    for col in numeric_cols:
        summary[col] = {
            'count': df[col].count(),
            'mean': df[col].mean(),
            'std': df[col].std(),
            'min': df[col].min(),
            'max': df[col].max(),
            'median': df[col].median(),
            'missing': df[col].isnull().sum()
        }
    
    return summary

def create_charts(df, metadata):
    """Create various charts for the data"""
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    categorical_cols = df.select_dtypes(include=['object', 'category']).columns
    
    charts = {}
    
    # Correlation heatmap for numeric columns
    if len(numeric_cols) > 1:
        corr_matrix = df[numeric_cols].corr()
        fig = px.imshow(corr_matrix, 
                       text_auto=True, 
                       aspect="auto",
                       title="Correlation Matrix")
        charts['correlation'] = fig
    
    # Distribution plots for first few numeric columns
    if len(numeric_cols) > 0:
        charts['distributions'] = []
        for col in list(numeric_cols)[:6]:  # First 6 numeric columns
            fig = px.histogram(df, x=col, 
                             title=f"Distribution of {get_column_label(col, metadata)}",
                             nbins=30)
            charts['distributions'].append(fig)
    
    # Bar charts for categorical columns
    if len(categorical_cols) > 0:
        charts['categorical'] = []
        for col in list(categorical_cols)[:6]:  # First 6 categorical columns
            value_counts = df[col].value_counts().head(10)
            fig = px.bar(x=value_counts.index, y=value_counts.values,
                        title=f"Top Values in {get_column_label(col, metadata)}",
                        labels={'x': col, 'y': 'Count'})
            charts['categorical'].append(fig)
    
    return charts

def main():
    st.title("📊 SPSS Data Visualizer")
    st.markdown("Upload and analyze your SPSS (.sav) files")
    
    # File upload
    uploaded_file = st.file_uploader("Choose an SPSS file", type=['sav'])
    
    if uploaded_file is not None:
        # Load data
        with st.spinner("Loading SPSS file..."):
            df, metadata = load_spss_file(uploaded_file)
        
        if df is not None and metadata is not None:
            # Sidebar with file info
            st.sidebar.header("File Information")
            st.sidebar.write(f"**Filename:** {metadata['filename']}")
            st.sidebar.write(f"**Rows:** {metadata['rows']:,}")
            st.sidebar.write(f"**Columns:** {metadata['columns']}")
            
            # Main tabs
            tab1, tab2, tab3, tab4 = st.tabs(["📋 Summary", "📊 Charts", "🔍 Data Explorer", "📈 Analysis"])
            
            with tab1:
                st.header("Data Summary")
                
                # Overview metrics
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Rows", f"{metadata['rows']:,}")
                with col2:
                    st.metric("Total Columns", metadata['columns'])
                with col3:
                    numeric_count = len(df.select_dtypes(include=[np.number]).columns)
                    st.metric("Numeric Columns", numeric_count)
                with col4:
                    missing_count = df.isnull().sum().sum()
                    st.metric("Missing Values", f"{missing_count:,}")
                
                # Summary statistics
                st.subheader("Summary Statistics")
                summary_stats = calculate_summary_stats(df)
                
                if summary_stats:
                    summary_df = pd.DataFrame(summary_stats).T
                    st.dataframe(summary_df, use_container_width=True)
                else:
                    st.info("No numeric columns found for summary statistics")
                
                # Missing values analysis
                st.subheader("Missing Values by Column")
                missing_df = df.isnull().sum().reset_index()
                missing_df.columns = ['Column', 'Missing Count']
                missing_df = missing_df[missing_df['Missing Count'] > 0].sort_values('Missing Count', ascending=False)
                
                if not missing_df.empty:
                    fig = px.bar(missing_df.head(20), x='Missing Count', y='Column', 
                               orientation='h', title="Top 20 Columns with Missing Values")
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.success("No missing values found in the dataset!")
            
            with tab2:
                st.header("Data Visualizations")
                
                # Generate charts
                with st.spinner("Generating charts..."):
                    charts = create_charts(df, metadata)
                
                # Correlation matrix
                if 'correlation' in charts:
                    st.subheader("Correlation Matrix")
                    st.plotly_chart(charts['correlation'], use_container_width=True)
                
                # Distribution plots
                if 'distributions' in charts:
                    st.subheader("Distribution Plots")
                    for fig in charts['distributions']:
                        st.plotly_chart(fig, use_container_width=True)
                
                # Categorical plots
                if 'categorical' in charts:
                    st.subheader("Categorical Data")
                    for fig in charts['categorical']:
                        st.plotly_chart(fig, use_container_width=True)
            
            with tab3:
                st.header("Data Explorer")
                
                # Column selection
                st.subheader("Select Columns to Display")
                available_columns = list(df.columns)
                
                # Show all columns by default
                selected_columns = st.multiselect(
                    "Choose columns:",
                    available_columns,
                    default=available_columns,  # Show ALL columns by default
                    help="Select which columns to display in the data table"
                )
                
                # Pagination controls
                st.subheader("Data Pagination")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    rows_per_page = st.selectbox("Rows per page:", [50, 100, 200, 500, "All"], index=2)
                
                # Calculate pagination
                if rows_per_page == "All":
                    rows_per_page = len(df)
                    total_pages = 1
                    current_page = 1
                else:
                    total_pages = (len(df) - 1) // rows_per_page + 1
                    
                    with col2:
                        current_page = st.number_input(
                            f"Page (1-{total_pages}):", 
                            min_value=1, 
                            max_value=total_pages, 
                            value=1
                        )
                
                with col3:
                    if rows_per_page != len(df):
                        st.write(f"**Page {current_page} of {total_pages}**")
                        st.write(f"Total rows: {len(df):,}")
                
                # Calculate start and end rows
                start_row = (current_page - 1) * rows_per_page
                end_row = min(start_row + rows_per_page, len(df))
                num_rows = end_row - start_row
                
                # Display filtered data
                if selected_columns:
                    filtered_df = df[selected_columns].iloc[start_row:start_row+num_rows]
                    
                    st.subheader(f"Data Table ({len(filtered_df)} rows × {len(selected_columns)} columns)")
                    st.dataframe(filtered_df, use_container_width=True)
                    
                    # Download options
                    csv = filtered_df.to_csv(index=False)
                    st.download_button(
                        label="Download as CSV",
                        data=csv,
                        file_name=f"{metadata['filename'].replace('.sav', '')}_filtered.csv",
                        mime='text/csv'
                    )
                else:
                    st.warning("Please select at least one column to display")
            
            with tab4:
                st.header("Custom Analysis")
                
                st.subheader("Create Custom Visualizations")
                
                # Chart type selection
                chart_type = st.selectbox("Select Chart Type", 
                                        ["Scatter Plot", "Box Plot", "Violin Plot", "Bar Chart", "Line Chart"])
                
                numeric_cols = list(df.select_dtypes(include=[np.number]).columns)
                all_cols = list(df.columns)
                
                if chart_type == "Scatter Plot":
                    col1, col2 = st.columns(2)
                    with col1:
                        x_col = st.selectbox("X-axis", numeric_cols)
                    with col2:
                        y_col = st.selectbox("Y-axis", numeric_cols)
                    
                    if x_col and y_col:
                        fig = px.scatter(df, x=x_col, y=y_col, 
                                       title=f"{get_column_label(y_col, metadata)} vs {get_column_label(x_col, metadata)}")
                        st.plotly_chart(fig, use_container_width=True)
                
                elif chart_type == "Box Plot":
                    y_col = st.selectbox("Y-axis (numeric)", numeric_cols)
                    x_col = st.selectbox("Group by (optional)", [None] + all_cols)
                    
                    if y_col:
                        fig = px.box(df, y=y_col, x=x_col,
                                   title=f"Box Plot of {get_column_label(y_col, metadata)}")
                        st.plotly_chart(fig, use_container_width=True)
                
                elif chart_type == "Bar Chart":
                    x_col = st.selectbox("Category column", all_cols)
                    
                    if x_col:
                        value_counts = df[x_col].value_counts().head(20)
                        fig = px.bar(x=value_counts.index, y=value_counts.values,
                                   title=f"Value Counts for {get_column_label(x_col, metadata)}",
                                   labels={'x': x_col, 'y': 'Count'})
                        st.plotly_chart(fig, use_container_width=True)

if __name__ == "__main__":
    main()