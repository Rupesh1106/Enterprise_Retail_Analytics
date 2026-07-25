"""
Inventory Optimization Module
==============================
ABC Analysis, Safety Stock, Reorder Points, and product
classification for the Enterprise Retail Analytics project.

Author: Enterprise Analytics Team
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings

warnings.filterwarnings('ignore')

COLORS = ['#2563EB', '#7C3AED', '#059669', '#DC2626', '#D97706', '#0891B2']


class InventoryOptimizer:
    """
    Inventory optimization engine for retail operations.
    
    Implements:
        - ABC Analysis (revenue-based product classification)
        - Safety Stock calculation
        - Reorder Point determination
        - Product velocity classification (Fast/Slow/Dead)
        - Seasonal product identification
    """
    
    # Assumptions for inventory calculations
    LEAD_TIME_DAYS = 7          # Average supplier lead time
    SERVICE_LEVEL_Z = 1.65      # Z-score for 95% service level
    WORKING_DAYS_MONTH = 22     # Business days per month
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with the cleaned sales DataFrame.
        
        Args:
            df: DataFrame with Sales, Quantity, Order_Date, Sub_Category columns.
        """
        self.df = df.copy()
        self.product_analysis = None
        self.abc_classification = None
        self.recommendations = None
    
    def abc_analysis(self) -> pd.DataFrame:
        """
        Perform ABC Analysis to classify products by revenue contribution.
        
        Classification:
            - A: Top products contributing 80% of revenue (vital few)
            - B: Next products contributing 15% of revenue (important)
            - C: Remaining products contributing 5% of revenue (trivial many)
            
        Business Value:
            ABC Analysis drives differentiated inventory investment:
            - A items: High safety stock, frequent reordering, premium placement
            - B items: Moderate stock levels, standard reorder cycles
            - C items: Minimal stock, consider consolidation or discontinuation
        """
        product_rev = self.df.groupby('Sub_Category').agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
            Quantity=('Quantity', 'sum'),
            Orders=('Order_ID', 'nunique'),
            Avg_Price=('Sales', 'mean'),
        ).sort_values('Revenue', ascending=False).reset_index()
        
        product_rev['Revenue_Share'] = (product_rev['Revenue'] / product_rev['Revenue'].sum() * 100).round(2)
        product_rev['Cumulative_Share'] = product_rev['Revenue_Share'].cumsum().round(2)
        product_rev['Profit_Margin'] = (product_rev['Profit'] / product_rev['Revenue'] * 100).round(1)
        
        # ABC Classification
        product_rev['ABC_Class'] = np.where(
            product_rev['Cumulative_Share'] <= 80, 'A',
            np.where(product_rev['Cumulative_Share'] <= 95, 'B', 'C')
        )
        
        self.abc_classification = product_rev
        
        # Summary
        abc_summary = product_rev.groupby('ABC_Class').agg(
            Product_Count=('Sub_Category', 'count'),
            Revenue_Share=('Revenue_Share', 'sum'),
            Avg_Margin=('Profit_Margin', 'mean'),
        ).round(1)
        
        print("\n" + "=" * 50)
        print("ABC ANALYSIS SUMMARY")
        print("=" * 50)
        print(abc_summary.to_string())
        
        return product_rev
    
    def calculate_safety_stock(self) -> pd.DataFrame:
        """
        Calculate Safety Stock and Reorder Points for each product.
        
        Formulas:
            Safety Stock = Z × σ_demand × √(Lead Time in days)
            Reorder Point = (Avg Daily Demand × Lead Time) + Safety Stock
            
        Assumptions:
            - Lead time: 7 days
            - Service level: 95% (Z = 1.65)
            - Demand calculated from historical daily averages
        """
        # Calculate daily demand statistics per product
        date_range = (self.df['Order_Date'].max() - self.df['Order_Date'].min()).days
        
        product_demand = self.df.groupby('Sub_Category').agg(
            Total_Quantity=('Quantity', 'sum'),
            Total_Revenue=('Sales', 'sum'),
            Std_Quantity=('Quantity', 'std'),
            Order_Count=('Order_ID', 'nunique'),
        ).reset_index()
        
        product_demand['Avg_Daily_Demand'] = (product_demand['Total_Quantity'] / max(date_range, 1)).round(2)
        product_demand['Std_Daily_Demand'] = (product_demand['Std_Quantity']).round(2)
        
        # Safety Stock
        product_demand['Safety_Stock'] = (
            self.SERVICE_LEVEL_Z *
            product_demand['Std_Daily_Demand'] *
            np.sqrt(self.LEAD_TIME_DAYS)
        ).round(0)
        
        # Reorder Point
        product_demand['Reorder_Point'] = (
            product_demand['Avg_Daily_Demand'] * self.LEAD_TIME_DAYS +
            product_demand['Safety_Stock']
        ).round(0)
        
        # Monthly demand estimate
        product_demand['Est_Monthly_Demand'] = (
            product_demand['Avg_Daily_Demand'] * self.WORKING_DAYS_MONTH
        ).round(0)
        
        self.product_analysis = product_demand
        return product_demand
    
    def classify_products(self) -> pd.DataFrame:
        """
        Classify products by velocity and strategic importance.
        
        Categories:
            - Fast Moving: Top 33% by order frequency
            - Slow Moving: Middle 33%
            - Dead Stock: Bottom 33% (candidates for clearance/discontinuation)
        """
        if self.product_analysis is None:
            self.calculate_safety_stock()
        
        pa = self.product_analysis.copy()
        
        # Velocity classification
        pa['Velocity_Rank'] = pa['Order_Count'].rank(pct=True)
        pa['Velocity'] = np.where(
            pa['Velocity_Rank'] > 0.67, 'Fast Moving',
            np.where(pa['Velocity_Rank'] > 0.33, 'Slow Moving', 'Dead Stock')
        )
        
        self.product_analysis = pa
        return pa
    
    def identify_seasonal_products(self) -> pd.DataFrame:
        """
        Identify products with seasonal demand patterns.
        
        Method: Calculate coefficient of variation across quarters.
        Products with CV > 0.5 are considered seasonal.
        """
        if 'Order_Quarter' not in self.df.columns:
            self.df['Order_Quarter'] = self.df['Order_Date'].dt.quarter
        
        quarterly = self.df.groupby(['Sub_Category', 'Order_Quarter']).agg(
            Quantity=('Quantity', 'sum'),
        ).reset_index()
        
        seasonal = quarterly.groupby('Sub_Category')['Quantity'].agg(['mean', 'std']).reset_index()
        seasonal.columns = ['Sub_Category', 'Avg_Quarterly_Demand', 'Std_Quarterly_Demand']
        seasonal['CV'] = (seasonal['Std_Quarterly_Demand'] / seasonal['Avg_Quarterly_Demand']).round(3)
        seasonal['Is_Seasonal'] = seasonal['CV'] > 0.5
        seasonal['Seasonality'] = np.where(seasonal['Is_Seasonal'], 'Seasonal', 'Stable')
        
        return seasonal
    
    def generate_recommendations(self) -> pd.DataFrame:
        """
        Generate actionable inventory recommendations for each product.
        
        Returns:
            pd.DataFrame: Product recommendations with priority and actions.
        """
        if self.abc_classification is None:
            self.abc_analysis()
        if self.product_analysis is None:
            self.classify_products()
        
        # Merge ABC with velocity
        recs = self.abc_classification[['Sub_Category', 'ABC_Class', 'Revenue_Share', 'Profit_Margin']].merge(
            self.product_analysis[['Sub_Category', 'Velocity', 'Safety_Stock', 'Reorder_Point', 'Est_Monthly_Demand']],
            on='Sub_Category', how='left'
        )
        
        # Generate recommendations
        def get_recommendation(row):
            if row['ABC_Class'] == 'A' and row['Velocity'] == 'Fast Moving':
                return 'STOCK MORE — High priority. Increase safety stock by 20%. Set up auto-replenishment.'
            elif row['ABC_Class'] == 'A':
                return 'MAINTAIN — Important product. Monitor closely and maintain current stock levels.'
            elif row['Profit_Margin'] < 0:
                return 'DISCONTINUE — Loss-making product. Phase out or renegotiate supplier pricing.'
            elif row['Velocity'] == 'Dead Stock' and row['ABC_Class'] == 'C':
                return 'CLEARANCE — Run clearance sale to free up capital and warehouse space.'
            elif row['Velocity'] == 'Dead Stock':
                return 'PROMOTE — Low velocity. Run targeted promotions or bundle with fast-movers.'
            elif row['ABC_Class'] == 'B':
                return 'OPTIMIZE — Moderate priority. Review quarterly and adjust stock levels.'
            else:
                return 'MONITOR — Low priority. Maintain minimal stock with longer reorder cycles.'
        
        recs['Recommendation'] = recs.apply(get_recommendation, axis=1)
        recs['Action'] = recs['Recommendation'].str.split(' — ').str[0]
        
        self.recommendations = recs
        return recs
    
    # ── Visualizations ────────────────────────────────────────────────
    
    def plot_abc_analysis(self) -> go.Figure:
        """Visualize ABC classification with Pareto curve."""
        if self.abc_classification is None:
            self.abc_analysis()
        
        abc = self.abc_classification
        color_map = {'A': COLORS[2], 'B': COLORS[4], 'C': COLORS[3]}
        
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=abc['Sub_Category'], y=abc['Revenue_Share'],
            marker_color=[color_map[c] for c in abc['ABC_Class']],
            name='Revenue Share',
            text=abc['Revenue_Share'].apply(lambda x: f'{x:.1f}%'),
            textposition='outside',
        ))
        fig.add_trace(go.Scatter(
            x=abc['Sub_Category'], y=abc['Cumulative_Share'],
            mode='lines+markers', name='Cumulative %',
            yaxis='y2', line=dict(color=COLORS[0], width=2),
        ))
        
        # 80% and 95% lines
        fig.add_hline(y=80, line_dash="dash", line_color="gray", annotation_text="80% (A/B boundary)", yref='y2')
        fig.add_hline(y=95, line_dash="dash", line_color="lightgray", annotation_text="95% (B/C boundary)", yref='y2')
        
        fig.update_layout(
            title='ABC Analysis — Product Revenue Classification',
            xaxis_title='Sub-Category',
            yaxis_title='Revenue Share (%)',
            yaxis2=dict(title='Cumulative %', overlaying='y', side='right', range=[0, 105]),
            height=500,
            xaxis={'tickangle': -45},
        )
        return fig
    
    def plot_velocity_matrix(self) -> go.Figure:
        """Velocity classification visualization."""
        if self.product_analysis is None:
            self.classify_products()
        
        vel_counts = self.product_analysis['Velocity'].value_counts().reset_index()
        vel_counts.columns = ['Velocity', 'Count']
        
        color_map = {'Fast Moving': COLORS[2], 'Slow Moving': COLORS[4], 'Dead Stock': COLORS[3]}
        
        fig = px.pie(
            vel_counts, values='Count', names='Velocity',
            color='Velocity', color_discrete_map=color_map,
            title='Product Velocity Classification',
            hole=0.4,
        )
        fig.update_traces(textinfo='label+percent+value')
        fig.update_layout(height=400)
        return fig
    
    def plot_recommendations_summary(self) -> go.Figure:
        """Summary of inventory recommendations by action."""
        if self.recommendations is None:
            self.generate_recommendations()
        
        action_counts = self.recommendations['Action'].value_counts().reset_index()
        action_counts.columns = ['Action', 'Count']
        
        fig = px.bar(
            action_counts, x='Count', y='Action', orientation='h',
            color='Action', color_discrete_sequence=COLORS,
            title='Inventory Recommendation Summary',
            text='Count',
        )
        fig.update_layout(height=400, showlegend=False)
        return fig
