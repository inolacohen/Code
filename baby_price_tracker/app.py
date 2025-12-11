import streamlit as st
import pandas as pd
import plotly.express as px

# Page configuration
st.set_page_config(
    page_title="Baby Gear Pricing Intelligence",
    page_icon="👶",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    </style>
""", unsafe_allow_html=True)

def generate_demo_data():
    """Generate realistic demo data with tricky cases for testing."""
    data = {
        'Product_Name': [
            'Uppababy Vista V2',           # Case A: Version mismatch
            'Uppababy Vista V3',           # Case A: Version mismatch (different version)
            'Stokke High Chair + Tray',    # Case B: Bundle mismatch
            'Stokke High Chair',           # Case B: Bundle mismatch (no bundle)
            'Graco Pack n Play',           # Case C: Clear price difference
            'BabyBjorn Bouncer',           # Winning case
            '4moms Mamaroo Gen 2',         # Version mismatch
            'Chicco KeyFit 35',            # Action needed
            'Fisher-Price Rock n Play',    # Winning case
            'Doona Car Seat + Stroller'    # Bundle case
        ],
        'Competitor_Product_Name': [
            'Uppababy Vista V3',           # Case A: Different version
            'Uppababy Vista V2',           # Case A: Different version
            'Stokke High Chair',           # Case B: No bundle
            'Stokke High Chair + Tray',    # Case B: Has bundle
            'Graco Pack n Play',           # Case C: Same product, different price
            'BabyBjorn Bouncer',           # Same product, we're cheaper
            '4moms Mamaroo Gen 3',         # Different generation
            'Chicco KeyFit 35',            # Same product, we're more expensive
            'Fisher-Price Rock n Play',    # Same product, we're cheaper
            'Doona Car Seat'               # Bundle vs non-bundle
        ],
        'My_Price': [899.99, 1099.99, 349.99, 299.99, 89.99, 199.99, 249.99, 199.99, 79.99, 499.99],
        'Competitor_Price': [1099.99, 899.99, 299.99, 349.99, 79.99, 219.99, 279.99, 179.99, 89.99, 449.99]
    }
    return pd.DataFrame(data)

def analyze_prices(df):
    """
    Analyze pricing data with smart logic to avoid false alarms.
    Adds 'Status' and 'Audit_Log' columns to the dataframe.
    
    Rules:
    1. Version Safety: Check for version mismatches (V2 vs V3, Gen 2 vs Gen 3)
    2. Bundle Safety: Check if one product is a bundle and the other is not
    3. Price Check: If products match, flag if we're overpriced
    """
    df = df.copy()
    df['Status'] = ''
    df['Audit_Log'] = ''
    df['Price_Difference'] = df['My_Price'] - df['Competitor_Price']
    
    # Check if Competitor_Product_Name column exists, if not, assume products match
    has_competitor_product = 'Competitor_Product_Name' in df.columns
    
    for idx, row in df.iterrows():
        my_product = str(row['Product_Name']).strip()
        competitor_product = str(row.get('Competitor_Product_Name', my_product)).strip() if has_competitor_product else my_product
        my_price = row['My_Price']
        competitor_price = row['Competitor_Price']
        price_diff = row['Price_Difference']
        
        # Helper function to extract base product name (remove version indicators)
        def get_base_name(product_name):
            name = product_name.lower()
            # Remove version indicators
            for pattern in ['v2', 'v3', 'version 2', 'version 3', 'gen 2', 'gen 3', 'generation 2', 'generation 3']:
                name = name.replace(pattern, '')
            # Remove bundle indicators for base comparison
            for pattern in ['+', 'set', 'bundle', 'combo']:
                name = name.replace(pattern, '')
            return name.strip()
        
        # Helper function to check version
        def get_version(product_name):
            name_lower = product_name.lower()
            if any(pattern in name_lower for pattern in ['v3', 'version 3', 'gen 3', 'generation 3']):
                return 3
            elif any(pattern in name_lower for pattern in ['v2', 'version 2', 'gen 2', 'generation 2']):
                return 2
            return None
        
        # Helper function to check if product is a bundle
        def is_bundle(product_name):
            bundle_indicators = ['+', 'Set', 'Bundle', 'Combo', 'set', 'bundle', 'combo']
            return any(indicator in product_name for indicator in bundle_indicators)
        
        # Rule 1: Version Safety Check
        my_version = get_version(my_product)
        competitor_version = get_version(competitor_product)
        base_name_my = get_base_name(my_product)
        base_name_competitor = get_base_name(competitor_product)
        
        version_mismatch = False
        if my_version is not None and competitor_version is not None:
            if my_version != competitor_version and base_name_my == base_name_competitor:
                version_mismatch = True
        
        # Rule 2: Bundle Safety Check
        my_is_bundle = is_bundle(my_product)
        competitor_is_bundle = is_bundle(competitor_product)
        bundle_mismatch = False
        
        if my_is_bundle != competitor_is_bundle:
            # Check if base names are similar (allowing for bundle differences)
            base_my_no_bundle = get_base_name(my_product)
            base_comp_no_bundle = get_base_name(competitor_product)
            if base_my_no_bundle == base_comp_no_bundle:
                bundle_mismatch = True
        
        # Rule 3: Price Check (only if products actually match)
        products_match = (base_name_my == base_name_competitor and 
                         not version_mismatch and 
                         not bundle_mismatch)
        
        # Determine status
        if price_diff < 0:
            # We're cheaper - Winning!
            df.at[idx, 'Status'] = 'Winning'
            df.at[idx, 'Audit_Log'] = '✅ Competitive pricing'
        elif price_diff > 0:
            # We're more expensive - check for mismatches first
            if version_mismatch:
                df.at[idx, 'Status'] = 'Mismatch'
                df.at[idx, 'Audit_Log'] = '⚠️ Version Mismatch'
            elif bundle_mismatch:
                df.at[idx, 'Status'] = 'Mismatch'
                df.at[idx, 'Audit_Log'] = '⚠️ Bundle Mismatch'
            elif products_match:
                df.at[idx, 'Status'] = 'Action Needed'
                df.at[idx, 'Audit_Log'] = f'💰 Overpriced by ${price_diff:.2f}'
            else:
                # Products don't match for other reasons
                df.at[idx, 'Status'] = 'Mismatch'
                df.at[idx, 'Audit_Log'] = '⚠️ Product Mismatch'
        else:
            # Same price
            if version_mismatch or bundle_mismatch:
                df.at[idx, 'Status'] = 'Mismatch'
                df.at[idx, 'Audit_Log'] = '⚠️ Version/Bundle Mismatch (same price)'
            else:
                df.at[idx, 'Status'] = 'Winning'
                df.at[idx, 'Audit_Log'] = '✅ Price matched'
    
    return df

def style_dataframe(df):
    """Apply styling to the dataframe based on Status column."""
    def highlight_row(row):
        status = row['Status']
        if status == 'Winning':
            return ['background-color: #d4edda'] * len(row)
        elif status == 'Action Needed':
            return ['background-color: #f8d7da'] * len(row)
        elif status == 'Mismatch':
            return ['background-color: #fff3cd'] * len(row)
        else:
            return [''] * len(row)
    
    styled_df = df.style.apply(highlight_row, axis=1)
    return styled_df

def main():
    # Header
    st.markdown('<div class="main-header">👶 Baby Gear Pricing Intelligence Dashboard</div>', unsafe_allow_html=True)
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")
        demo_mode = st.checkbox("Enable Demo Mode", value=True)
        
        if not demo_mode:
            st.info("Upload your pricing data CSV file")
            uploaded_file = st.file_uploader("Choose a CSV file", type="csv")
        else:
            st.info("Demo mode is active. Using sample data.")
    
    # Load data
    if demo_mode:
        df = generate_demo_data()
    else:
        if uploaded_file is not None:
            df = pd.read_csv(uploaded_file)
        else:
            st.warning("Please upload a CSV file or enable Demo Mode.")
            st.stop()
    
    # Analyze prices
    df_analyzed = analyze_prices(df)
    
    # Calculate metrics
    total_skus = len(df_analyzed)
    action_needed_df = df_analyzed[df_analyzed['Status'] == 'Action Needed']
    potential_revenue_lost = action_needed_df['Price_Difference'].sum() if len(action_needed_df) > 0 else 0
    
    # Display metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total SKUs Audited", f"{total_skus}")
    
    with col2:
        st.metric("Potential Revenue Lost", f"${potential_revenue_lost:,.2f}")
    
    with col3:
        action_count = len(action_needed_df)
        st.metric("Action Needed", f"{action_count}")
    
    with col4:
        winning_count = len(df_analyzed[df_analyzed['Status'] == 'Winning'])
        st.metric("Winning Products", f"{winning_count}")
    
    st.markdown("---")
    
    # Display styled dataframe
    st.subheader("📊 Pricing Analysis Results")
    
    # Prepare display dataframe
    display_columns = ['Product_Name', 'My_Price', 'Competitor_Price', 'Price_Difference', 'Status', 'Audit_Log']
    if 'Competitor_Product_Name' in df_analyzed.columns:
        display_columns.insert(2, 'Competitor_Product_Name')
    
    # Create a copy for display
    display_df = df_analyzed[display_columns].copy()
    
    # Format numeric columns for display (but keep originals for styling)
    display_df_display = display_df.copy()
    display_df_display['My_Price'] = display_df_display['My_Price'].apply(lambda x: f"${x:,.2f}")
    display_df_display['Competitor_Price'] = display_df_display['Competitor_Price'].apply(lambda x: f"${x:,.2f}")
    display_df_display['Price_Difference'] = display_df_display['Price_Difference'].apply(lambda x: f"${x:,.2f}")
    
    # Apply styling based on Status column (which is still in the dataframe)
    styled_display = style_dataframe(display_df_display)
    st.dataframe(styled_display, use_container_width=True, height=400)
    
    # Price gap visualization
    if len(action_needed_df) > 0:
        st.markdown("---")
        st.subheader("📈 Price Gap Analysis (Action Needed Items)")
        
        chart_df = action_needed_df.copy()
        chart_df = chart_df.sort_values('Price_Difference', ascending=False)
        
        fig = px.bar(
            chart_df,
            x='Product_Name',
            y='Price_Difference',
            title='Price Gap: My Price vs Competitor Price',
            labels={'Price_Difference': 'Price Difference ($)', 'Product_Name': 'Product Name'},
            color='Price_Difference',
            color_continuous_scale='Reds'
        )
        fig.update_layout(
            xaxis_tickangle=-45,
            height=400,
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("✅ No items require action. All products are competitively priced!")
    
    # Status breakdown pie chart
    st.markdown("---")
    st.subheader("📊 Status Breakdown")
    
    status_counts = df_analyzed['Status'].value_counts()
    fig_pie = px.pie(
        values=status_counts.values,
        names=status_counts.index,
        title='Distribution of Product Status',
        color_discrete_map={
            'Winning': '#d4edda',
            'Action Needed': '#f8d7da',
            'Mismatch': '#fff3cd'
        }
    )
    st.plotly_chart(fig_pie, use_container_width=True)

if __name__ == "__main__":
    main()

