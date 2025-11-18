import streamlit as st
import pandas as pd
import io
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Sales Data Analyzer",
    page_icon="📊",
    layout="wide"
)

# Custom CSS
st.markdown("""
    <style>
    .main {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
    }
    .stButton>button {
        width: 100%;
        background-color: #4F46E5;
        color: white;
        font-weight: bold;
        padding: 0.75rem;
        border-radius: 0.5rem;
    }
    .stButton>button:hover {
        background-color: #4338CA;
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 0.5rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.markdown("<h1 style='text-align: center; color: #1F2937;'>📊 Sales Data Analyzer</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #6B7280;'>Upload your sales and product master files to generate pivot reports</p>", unsafe_allow_html=True)
st.markdown("---")

# Initialize session state
if 'processed' not in st.session_state:
    st.session_state.processed = False
if 'results' not in st.session_state:
    st.session_state.results = None

def process_sales_data(sales_file, pm_file):
    """Process the sales data and create pivot tables"""
    try:
        # Read the files
        working_df = pd.read_excel(sales_file)
        pm_df = pd.read_excel(pm_file)
        
        # Extract date from purchase-date
        working_df["Date"] = pd.to_datetime(working_df["purchase-date"], errors="coerce").dt.date
        
        # Merge Brand Manager (column E, index 4)
        working_df = working_df.merge(
            pm_df.iloc[:, [0, 4]],
            how='left',
            left_on='asin',
            right_on=pm_df.columns[0]
        )
        
        # Merge Brand (column G, index 6)
        working_df = working_df.merge(
            pm_df.iloc[:, [0, 6]],
            how='left',
            left_on='asin',
            right_on=pm_df.columns[0],
            suffixes=('_x', '_y')
        )
        
        # Clean the data
        # Remove rows with zero quantity
        working_df = working_df[working_df['quantity'] != 0]
        
        # Remove rows with zero item-price
        working_df = working_df[working_df['item-price'] != 0]
        
        # Remove rows with empty product names
        working_df = working_df[
            (working_df['product-name'].notna()) &
            (working_df['product-name'].astype(str).str.strip() != '-') &
            (working_df['product-name'].astype(str).str.strip() != '')
        ]
        working_df.columns = working_df.columns.astype(str)
        working_df = working_df[working_df['item-status'] != 'Cancelled']

        # Ensure numeric columns
        working_df["quantity"] = pd.to_numeric(working_df["quantity"], errors="coerce").fillna(0)
        working_df["item-price"] = pd.to_numeric(working_df["item-price"], errors="coerce").fillna(0)
        
        # Create pivot tables with grand totals
        pivot_brand = pd.pivot_table(
            working_df,
            index="Brand",
            columns="Date",
            values=["quantity", "item-price"],
            aggfunc="sum",
            fill_value=0,
            margins=True,
            margins_name="Grand Total"
        )
        
        pivot_brand_manager = pd.pivot_table(
            working_df,
            index="Brand Manager",
            columns="Date",
            values=["quantity", "item-price"],
            aggfunc="sum",
            fill_value=0,
            margins=True,
            margins_name="Grand Total"
        )
        
        # Calculate summary statistics
        total_orders = len(working_df)
        total_revenue = working_df["item-price"].sum()
        total_quantity = working_df["quantity"].sum()
        brand_count = working_df["Brand"].nunique()
        manager_count = working_df["Brand Manager"].nunique()
        date_range = f"{working_df['Date'].min()} to {working_df['Date'].max()}"
        
        return {
            'success': True,
            'pivot_brand': pivot_brand,
            'pivot_brand_manager': pivot_brand_manager,
            'stats': {
                'total_orders': total_orders,
                'total_revenue': total_revenue,
                'total_quantity': int(total_quantity),
                'brand_count': brand_count,
                'manager_count': manager_count,
                'date_range': date_range
            }
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

# File upload section
col1, col2 = st.columns(2)

with col1:
    st.markdown("### 📦 Sales Data")
    sales_file = st.file_uploader(
        "Upload Original File.xlsx",
        type=['xlsx', 'xls'],
        key='sales',
        help="Upload your sales data file"
    )
    if sales_file:
        st.success(f"✅ {sales_file.name} uploaded successfully")

with col2:
    st.markdown("### 👥 Product Master")
    pm_file = st.file_uploader(
        "Upload PM.xlsx",
        type=['xlsx', 'xls'],
        key='pm',
        help="Upload your product master file"
    )
    if pm_file:
        st.success(f"✅ {pm_file.name} uploaded successfully")

st.markdown("---")

# Process button
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    if st.button("🚀 Generate Pivot Reports", disabled=not (sales_file and pm_file)):
        with st.spinner("Processing data... Please wait"):
            results = process_sales_data(sales_file, pm_file)
            
            if results['success']:
                st.session_state.processed = True
                st.session_state.results = results
                st.success("✅ Data processed successfully!")
            else:
                st.error(f"❌ Error processing files: {results['error']}")

# Results section
if st.session_state.processed and st.session_state.results:
    results = st.session_state.results
    stats = results['stats']
    
    st.markdown("---")
    st.markdown("## 📈 Analysis Results")
    
    # Metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            label="Total Orders",
            value=f"{stats['total_orders']:,}"
        )
    
    with col2:
        st.metric(
            label="Total Revenue",
            value=f"₹{stats['total_revenue']:,.2f}"
        )
    
    with col3:
        st.metric(
            label="Total Quantity",
            value=f"{stats['total_quantity']:,}"
        )
    
    col4, col5, col6 = st.columns(3)
    
    with col4:
        st.metric(
            label="Brands",
            value=stats['brand_count']
        )
    
    with col5:
        st.metric(
            label="Brand Managers",
            value=stats['manager_count']
        )
    
    with col6:
        st.metric(
            label="Date Range",
            value=stats['date_range']
        )
    
    st.markdown("---")
    
    # Pivot tables preview
    tab1, tab2 = st.tabs(["📊 By Brand", "👥 By Brand Manager"])
    
    with tab1:
        st.markdown("### Pivot Table by Brand")
        st.dataframe(results['pivot_brand'], use_container_width=True)
    
    with tab2:
        st.markdown("### Pivot Table by Brand Manager")
        st.dataframe(results['pivot_brand_manager'], use_container_width=True)
    
    st.markdown("---")
    
    # Download button
    st.markdown("### 💾 Download Results")
    
    # Create Excel file in memory
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        results['pivot_brand'].to_excel(writer, sheet_name='By_Brand')
        results['pivot_brand_manager'].to_excel(writer, sheet_name='By_Brand_Manager')
    
    output.seek(0)
    
    st.download_button(
        label="⬇️ Download Pivot_Output.xlsx",
        data=output,
        file_name="Pivot_Output.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# Info section
st.markdown("---")
with st.expander("ℹ️ Processing Steps"):
    st.markdown("""
    1. **Extract Date**: Converts purchase-date to date-only format
    2. **Merge Data**: Joins Brand Manager and Brand from PM.xlsx using ASIN lookup
    3. **Filter Data**: 
        - Removes rows with zero quantity
        - Removes rows with zero item-price
        - Removes empty product names
    4. **Create Pivots**: Generates pivot tables by Brand and Brand Manager with Grand Totals
    5. **Export**: Creates Excel file with two sheets:
        - By_Brand
        - By_Brand_Manager
    """)

# Footer
st.markdown("---")
st.markdown("<p style='text-align: center; color: #6B7280;'>Made with ❤️ using Streamlit</p>", unsafe_allow_html=True)