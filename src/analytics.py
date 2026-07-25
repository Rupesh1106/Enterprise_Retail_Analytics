"""
Business Analytics Module
=========================
Comprehensive exploratory data analysis and business insights
engine for the Enterprise Retail Analytics project.

Author: Enterprise Analytics Team
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings

warnings.filterwarnings('ignore')

# ── Publication-quality matplotlib defaults ──────────────────────────
plt.rcParams.update({
    'figure.figsize': (14, 7),
    'figure.dpi': 120,
    'font.size': 11,
    'font.family': 'sans-serif',
    'axes.titlesize': 14,
    'axes.titleweight': 'bold',
    'axes.labelsize': 12,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'legend.fontsize': 10,
    'figure.facecolor': 'white',
})

# Corporate color palette
COLORS = {
    'primary': '#2563EB',
    'secondary': '#7C3AED',
    'success': '#059669',
    'danger': '#DC2626',
    'warning': '#D97706',
    'info': '#0891B2',
    'palette': ['#2563EB', '#7C3AED', '#059669', '#DC2626', '#D97706', '#0891B2', '#DB2777', '#4F46E5', '#0D9488', '#EA580C'],
    'gradient': ['#1E40AF', '#2563EB', '#3B82F6', '#60A5FA', '#93C5FD'],
}


class BusinessAnalyzer:
    """
    Enterprise-grade business analytics engine.
    
    Generates publication-quality visualizations with consulting-style
    insights and actionable recommendations for each analysis.
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize analyzer with the cleaned and engineered dataset.
        
        Args:
            df: DataFrame with all features (cleaned + engineered).
        """
        self.df = df.copy()
        self.insights = []
    
    def _add_insight(self, title: str, finding: str, recommendation: str):
        """Store a business insight for the final report."""
        self.insights.append({
            'Analysis': title,
            'Finding': finding,
            'Recommendation': recommendation,
        })
    
    def get_all_insights(self) -> pd.DataFrame:
        """Return all accumulated business insights."""
        return pd.DataFrame(self.insights)
    
    # ── Revenue Analysis ─────────────────────────────────────────────
    
    def revenue_by_category(self, save_path: str = None) -> go.Figure:
        """
        Analyze revenue distribution across product categories.
        
        Business Question: Which product categories drive the most revenue?
        """
        rev = self.df.groupby('Category').agg(
            Revenue=('Sales', 'sum'),
            Orders=('Order_ID', 'nunique'),
            Avg_Order=('Sales', 'mean')
        ).sort_values('Revenue', ascending=False).reset_index()
        
        rev['Revenue_Share'] = (rev['Revenue'] / rev['Revenue'].sum() * 100).round(1)
        
        fig = px.bar(
            rev, x='Category', y='Revenue',
            color='Category', color_discrete_sequence=COLORS['palette'],
            text=rev['Revenue'].apply(lambda x: f'${x:,.0f}'),
            title='Revenue by Product Category',
            labels={'Revenue': 'Total Revenue ($)'},
        )
        fig.update_traces(textposition='outside')
        fig.update_layout(showlegend=False, height=500)
        
        if save_path:
            fig.write_image(save_path)
        
        top = rev.iloc[0]
        self._add_insight(
            'Revenue by Category',
            f"{top['Category']} leads with ${top['Revenue']:,.0f} ({top['Revenue_Share']}% share)",
            f"Increase inventory depth in {top['Category']} and explore premium sub-categories to capture higher margins."
        )
        return fig
    
    def revenue_by_subcategory(self, save_path: str = None) -> go.Figure:
        """
        Drill-down analysis of revenue by sub-category.
        
        Business Question: Which specific product types generate the most revenue?
        """
        rev = self.df.groupby(['Category', 'Sub_Category']).agg(
            Revenue=('Sales', 'sum')
        ).sort_values('Revenue', ascending=True).reset_index()
        
        fig = px.bar(
            rev, x='Revenue', y='Sub_Category',
            color='Category', orientation='h',
            color_discrete_sequence=COLORS['palette'],
            title='Revenue by Sub-Category (Drill-Down)',
            labels={'Revenue': 'Total Revenue ($)', 'Sub_Category': ''},
        )
        fig.update_layout(height=600, yaxis={'categoryorder': 'total ascending'})
        
        if save_path:
            fig.write_image(save_path)
        
        top_sub = rev.iloc[-1]
        self._add_insight(
            'Revenue by Sub-Category',
            f"Top sub-category: {top_sub['Sub_Category']} (${top_sub['Revenue']:,.0f})",
            f"Focus marketing spend on top 5 sub-categories which likely drive 60-80% of revenue (Pareto principle)."
        )
        return fig
    
    def profit_by_category(self, save_path: str = None) -> go.Figure:
        """
        Profit analysis across categories — identifies profitable vs loss-making segments.
        
        Business Question: Which categories are truly profitable after accounting for discounts and costs?
        """
        prof = self.df.groupby('Category').agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
        ).reset_index()
        prof['Margin'] = (prof['Profit'] / prof['Revenue'] * 100).round(1)
        
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(
            go.Bar(x=prof['Category'], y=prof['Profit'], name='Profit ($)',
                   marker_color=[COLORS['success'] if p > 0 else COLORS['danger'] for p in prof['Profit']],
                   text=prof['Profit'].apply(lambda x: f'${x:,.0f}'), textposition='outside'),
            secondary_y=False,
        )
        fig.add_trace(
            go.Scatter(x=prof['Category'], y=prof['Margin'], name='Margin (%)',
                       mode='lines+markers+text', line=dict(color=COLORS['warning'], width=3),
                       marker=dict(size=12), text=prof['Margin'].apply(lambda x: f'{x}%'),
                       textposition='top center'),
            secondary_y=True,
        )
        fig.update_layout(title='Profit & Margin by Category', height=500)
        fig.update_yaxes(title_text='Profit ($)', secondary_y=False)
        fig.update_yaxes(title_text='Profit Margin (%)', secondary_y=True)
        
        if save_path:
            fig.write_image(save_path)
        
        best = prof.loc[prof['Margin'].idxmax()]
        worst = prof.loc[prof['Margin'].idxmin()]
        self._add_insight(
            'Profit by Category',
            f"Highest margin: {best['Category']} ({best['Margin']}%). Lowest: {worst['Category']} ({worst['Margin']}%)",
            f"Investigate {worst['Category']} pricing strategy and discount policies to improve margin by 5-10 percentage points."
        )
        return fig
    
    def profit_by_subcategory(self, save_path: str = None) -> go.Figure:
        """Identify profitable and loss-making sub-categories."""
        prof = self.df.groupby('Sub_Category')['Profit'].sum().sort_values().reset_index()
        
        fig = px.bar(
            prof, x='Profit', y='Sub_Category', orientation='h',
            color=prof['Profit'].apply(lambda x: 'Profitable' if x > 0 else 'Loss-Making'),
            color_discrete_map={'Profitable': COLORS['success'], 'Loss-Making': COLORS['danger']},
            title='Profit by Sub-Category — Identifying Loss-Makers',
            labels={'Profit': 'Total Profit ($)', 'Sub_Category': ''},
        )
        fig.update_layout(height=600, yaxis={'categoryorder': 'total ascending'})
        
        if save_path:
            fig.write_image(save_path)
        
        loss_makers = prof[prof['Profit'] < 0]
        if len(loss_makers) > 0:
            self._add_insight(
                'Loss-Making Sub-Categories',
                f"{len(loss_makers)} sub-categories are loss-making: {', '.join(loss_makers['Sub_Category'].tolist())}",
                "Review pricing, reduce discounts, or consider discontinuing persistently unprofitable sub-categories."
            )
        return fig
    
    # ── Discount Analysis ─────────────────────────────────────────────
    
    def discount_impact_analysis(self, save_path: str = None) -> go.Figure:
        """
        Analyze the relationship between discount levels and profitability.
        
        Business Question: Are we discounting ourselves into losses?
        """
        fig = px.scatter(
            self.df, x='Discount', y='Profit',
            color='Category', size='Sales',
            color_discrete_sequence=COLORS['palette'],
            title='Discount vs. Profit — Are Discounts Eroding Margins?',
            labels={'Discount': 'Discount Rate', 'Profit': 'Profit ($)'},
            opacity=0.6,
        )
        
        # Add trend line
        z = np.polyfit(self.df['Discount'], self.df['Profit'], 1)
        p = np.poly1d(z)
        x_line = np.linspace(0, self.df['Discount'].max(), 100)
        fig.add_trace(go.Scatter(
            x=x_line, y=p(x_line), mode='lines',
            name=f'Trend (slope: {z[0]:,.1f})',
            line=dict(color='red', width=2, dash='dash')
        ))
        fig.update_layout(height=500)
        
        if save_path:
            fig.write_image(save_path)
        
        avg_profit_no_disc = self.df[self.df['Discount'] == 0]['Profit'].mean()
        avg_profit_high_disc = self.df[self.df['Discount'] >= 0.3]['Profit'].mean()
        self._add_insight(
            'Discount Impact',
            f"Avg profit with no discount: ${avg_profit_no_disc:,.2f}. With 30%+ discount: ${avg_profit_high_disc:,.2f}",
            "Cap maximum discount at 20% for non-clearance items. Require manager approval for discounts above 30%."
        )
        return fig
    
    # ── Regional Performance ──────────────────────────────────────────
    
    def regional_performance(self, save_path: str = None) -> go.Figure:
        """
        Compare revenue and profit performance across geographic regions.
        
        Business Question: Which regions are underperforming and need strategic intervention?
        """
        regional = self.df.groupby('Region').agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
            Orders=('Order_ID', 'nunique'),
            Customers=('Customer_ID', 'nunique'),
        ).reset_index()
        regional['Margin'] = (regional['Profit'] / regional['Revenue'] * 100).round(1)
        regional['AOV'] = (regional['Revenue'] / regional['Orders']).round(2)
        
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=['Revenue & Profit by Region', 'Profit Margin by Region'],
            specs=[[{"type": "bar"}, {"type": "bar"}]]
        )
        
        fig.add_trace(go.Bar(x=regional['Region'], y=regional['Revenue'], name='Revenue',
                             marker_color=COLORS['primary']), row=1, col=1)
        fig.add_trace(go.Bar(x=regional['Region'], y=regional['Profit'], name='Profit',
                             marker_color=COLORS['success']), row=1, col=1)
        fig.add_trace(go.Bar(x=regional['Region'], y=regional['Margin'], name='Margin (%)',
                             marker_color=COLORS['warning'],
                             text=regional['Margin'].apply(lambda x: f'{x}%'),
                             textposition='outside'), row=1, col=2)
        
        fig.update_layout(title='Regional Performance Dashboard', height=450)
        
        if save_path:
            fig.write_image(save_path)
        
        worst_region = regional.loc[regional['Margin'].idxmin()]
        self._add_insight(
            'Regional Performance',
            f"Lowest margin region: {worst_region['Region']} ({worst_region['Margin']}%)",
            f"Deploy targeted sales team in {worst_region['Region']}. Review product mix and discount policies in the region."
        )
        return fig
    
    def state_performance(self, save_path: str = None) -> go.Figure:
        """State-level revenue heatmap across the US."""
        state_rev = self.df.groupby('State').agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
        ).reset_index()
        state_rev['Margin'] = (state_rev['Profit'] / state_rev['Revenue'] * 100).round(1)
        
        top_states = state_rev.nlargest(15, 'Revenue')
        
        fig = px.bar(
            top_states.sort_values('Revenue', ascending=True),
            x='Revenue', y='State', orientation='h',
            color='Margin',
            color_continuous_scale='RdYlGn',
            title='Top 15 States by Revenue (Color = Profit Margin)',
            labels={'Revenue': 'Total Revenue ($)', 'State': ''},
        )
        fig.update_layout(height=500)
        
        if save_path:
            fig.write_image(save_path)
        
        top = top_states.iloc[0] if len(top_states) > 0 else None
        if top is not None:
            self._add_insight(
                'State Performance',
                f"Top state: {state_rev.nlargest(1, 'Revenue').iloc[0]['State']} with ${state_rev.nlargest(1, 'Revenue').iloc[0]['Revenue']:,.0f} revenue",
                "Concentrate field sales and marketing resources in top 5 states for maximum ROI."
            )
        return fig
    
    # ── Trend Analysis ────────────────────────────────────────────────
    
    def monthly_sales_trend(self, save_path: str = None) -> go.Figure:
        """
        Monthly revenue and profit trends over time.
        
        Business Question: Is the business growing month-over-month?
        """
        monthly = self.df.groupby(self.df['Order_Date'].dt.to_period('M')).agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
            Orders=('Order_ID', 'nunique'),
        ).reset_index()
        monthly['Order_Date'] = monthly['Order_Date'].astype(str)
        
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Scatter(
            x=monthly['Order_Date'], y=monthly['Revenue'],
            mode='lines+markers', name='Revenue',
            line=dict(color=COLORS['primary'], width=2),
            fill='tozeroy', fillcolor='rgba(37, 99, 235, 0.1)'),
            secondary_y=False)
        fig.add_trace(go.Scatter(
            x=monthly['Order_Date'], y=monthly['Profit'],
            mode='lines+markers', name='Profit',
            line=dict(color=COLORS['success'], width=2)),
            secondary_y=True)
        
        fig.update_layout(
            title='Monthly Revenue & Profit Trend',
            height=500,
            xaxis_title='Month',
        )
        fig.update_yaxes(title_text='Revenue ($)', secondary_y=False)
        fig.update_yaxes(title_text='Profit ($)', secondary_y=True)
        
        if save_path:
            fig.write_image(save_path)
        
        # Calculate growth
        if len(monthly) >= 2:
            recent_rev = monthly['Revenue'].iloc[-3:].mean()
            earlier_rev = monthly['Revenue'].iloc[:3].mean()
            growth = ((recent_rev - earlier_rev) / earlier_rev * 100) if earlier_rev > 0 else 0
            self._add_insight(
                'Monthly Sales Trend',
                f"Revenue growth (first 3 vs last 3 months): {growth:+.1f}%",
                "Maintain growth momentum through seasonal promotions and new customer acquisition campaigns."
            )
        return fig
    
    def quarterly_trend(self, save_path: str = None) -> go.Figure:
        """Quarterly revenue trend with year-over-year comparison."""
        if 'Order_Year' not in self.df.columns or 'Order_Quarter' not in self.df.columns:
            return None
        
        qtr = self.df.groupby(['Order_Year', 'Order_Quarter']).agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
        ).reset_index()
        qtr['Quarter_Label'] = 'Q' + qtr['Order_Quarter'].astype(str)
        
        fig = px.bar(
            qtr, x='Quarter_Label', y='Revenue',
            color='Order_Year', barmode='group',
            color_discrete_sequence=COLORS['palette'],
            title='Quarterly Revenue — Year-over-Year Comparison',
            labels={'Revenue': 'Revenue ($)', 'Quarter_Label': 'Quarter'},
        )
        fig.update_layout(height=450)
        
        if save_path:
            fig.write_image(save_path)
        
        self._add_insight(
            'Quarterly Trends',
            f"Q4 typically shows strongest performance due to holiday shopping season",
            "Plan inventory buildup and marketing campaigns 6-8 weeks before Q4. Allocate 40% of annual marketing budget to Q4."
        )
        return fig
    
    def yearly_trend(self, save_path: str = None) -> go.Figure:
        """Annual revenue, profit, and order trends."""
        if 'Order_Year' not in self.df.columns:
            return None
        
        yearly = self.df.groupby('Order_Year').agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
            Orders=('Order_ID', 'nunique'),
            Customers=('Customer_ID', 'nunique'),
        ).reset_index()
        yearly['YoY_Growth'] = yearly['Revenue'].pct_change() * 100
        
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(
            x=yearly['Order_Year'], y=yearly['Revenue'], name='Revenue',
            marker_color=COLORS['primary'],
            text=yearly['Revenue'].apply(lambda x: f'${x/1e6:.1f}M'),
            textposition='outside'), secondary_y=False)
        fig.add_trace(go.Scatter(
            x=yearly['Order_Year'], y=yearly['YoY_Growth'], name='YoY Growth (%)',
            mode='lines+markers+text', line=dict(color=COLORS['danger'], width=3),
            text=yearly['YoY_Growth'].apply(lambda x: f'{x:+.1f}%' if pd.notna(x) else ''),
            textposition='top center'), secondary_y=True)
        
        fig.update_layout(title='Annual Revenue & Growth Rate', height=450)
        
        if save_path:
            fig.write_image(save_path)
        
        if len(yearly) >= 2:
            cagr_years = yearly['Order_Year'].max() - yearly['Order_Year'].min()
            if cagr_years > 0:
                cagr = ((yearly['Revenue'].iloc[-1] / yearly['Revenue'].iloc[0]) ** (1/cagr_years) - 1) * 100
                self._add_insight(
                    'Annual Trend',
                    f"CAGR over {cagr_years} years: {cagr:.1f}%",
                    "Set annual growth targets 2-3% above CAGR to drive continuous improvement."
                )
        return fig
    
    # ── Customer Analysis ─────────────────────────────────────────────
    
    def top_bottom_customers(self, n: int = 10, save_path: str = None) -> go.Figure:
        """
        Identify top and bottom customers by revenue contribution.
        
        Business Question: Who are our most valuable customers, and who are our least engaged?
        """
        cust = self.df.groupby('Customer_ID').agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
            Orders=('Order_ID', 'nunique'),
        ).reset_index()
        
        top = cust.nlargest(n, 'Revenue')
        bottom = cust.nsmallest(n, 'Revenue')
        
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=[f'Top {n} Customers by Revenue', f'Bottom {n} Customers by Revenue']
        )
        fig.add_trace(go.Bar(
            x=top['Customer_ID'], y=top['Revenue'],
            marker_color=COLORS['success'], name='Top',
            text=top['Revenue'].apply(lambda x: f'${x:,.0f}'), textposition='outside'
        ), row=1, col=1)
        fig.add_trace(go.Bar(
            x=bottom['Customer_ID'], y=bottom['Revenue'],
            marker_color=COLORS['danger'], name='Bottom',
            text=bottom['Revenue'].apply(lambda x: f'${x:,.0f}'), textposition='outside'
        ), row=1, col=2)
        
        fig.update_layout(title='Customer Revenue Analysis — Top vs Bottom', height=450, showlegend=False)
        
        if save_path:
            fig.write_image(save_path)
        
        top_pct = top['Revenue'].sum() / cust['Revenue'].sum() * 100
        self._add_insight(
            'Customer Concentration',
            f"Top {n} customers contribute {top_pct:.1f}% of total revenue",
            "Implement VIP program for top customers with dedicated account managers and priority support."
        )
        return fig
    
    def top_bottom_products(self, n: int = 10, save_path: str = None) -> go.Figure:
        """Identify highest and lowest profit products."""
        prod = self.df.groupby('Sub_Category').agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
        ).reset_index()
        prod['Margin'] = (prod['Profit'] / prod['Revenue'] * 100).round(1)
        
        top = prod.nlargest(n, 'Profit')
        bottom = prod.nsmallest(n, 'Profit')
        
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=[f'Top {n} Products by Profit', f'Bottom {n} Products by Profit']
        )
        fig.add_trace(go.Bar(
            y=top['Sub_Category'], x=top['Profit'], orientation='h',
            marker_color=COLORS['success'], name='Top Profit'
        ), row=1, col=1)
        fig.add_trace(go.Bar(
            y=bottom['Sub_Category'], x=bottom['Profit'], orientation='h',
            marker_color=COLORS['danger'], name='Bottom Profit'
        ), row=1, col=2)
        
        fig.update_layout(title='Product Profitability — Winners vs Losers', height=500, showlegend=False)
        
        if save_path:
            fig.write_image(save_path)
        
        loss_products = prod[prod['Profit'] < 0]
        if len(loss_products) > 0:
            self._add_insight(
                'Product Profitability',
                f"{len(loss_products)} sub-categories generating losses totaling ${loss_products['Profit'].sum():,.0f}",
                "Review cost structure and pricing for loss-making products. Consider discontinuation or repositioning."
            )
        return fig
    
    # ── Shipping Analysis ─────────────────────────────────────────────
    
    def shipping_analysis(self, save_path: str = None) -> go.Figure:
        """Analyze shipping modes — cost, speed, and customer preference."""
        ship = self.df.groupby('Ship_Mode').agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
            Orders=('Order_ID', 'nunique'),
        ).reset_index()
        ship['Avg_Revenue'] = (ship['Revenue'] / ship['Orders']).round(2)
        ship['Margin'] = (ship['Profit'] / ship['Revenue'] * 100).round(1)
        
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=['Orders by Ship Mode', 'Profit Margin by Ship Mode'],
            specs=[[{"type": "pie"}, {"type": "bar"}]]
        )
        fig.add_trace(go.Pie(
            labels=ship['Ship_Mode'], values=ship['Orders'],
            marker_colors=COLORS['palette'][:len(ship)],
            textinfo='label+percent', hole=0.4
        ), row=1, col=1)
        fig.add_trace(go.Bar(
            x=ship['Ship_Mode'], y=ship['Margin'],
            marker_color=COLORS['palette'][:len(ship)],
            text=ship['Margin'].apply(lambda x: f'{x}%'), textposition='outside'
        ), row=1, col=2)
        
        fig.update_layout(title='Shipping Mode Analysis', height=450)
        
        if save_path:
            fig.write_image(save_path)
        
        std_class_pct = ship[ship['Ship_Mode'] == 'Standard Class']['Orders'].values
        if len(std_class_pct) > 0:
            std_pct = std_class_pct[0] / ship['Orders'].sum() * 100
            self._add_insight(
                'Shipping Analysis',
                f"Standard Class accounts for {std_pct:.0f}% of orders — most cost-effective for the business",
                "Incentivize Standard Class with free shipping threshold to reduce expedited shipping costs."
            )
        return fig
    
    # ── Segment Analysis ──────────────────────────────────────────────
    
    def segment_analysis(self, save_path: str = None) -> go.Figure:
        """Analyze customer segments (Consumer, Corporate, Home Office)."""
        seg = self.df.groupby('Segment').agg(
            Revenue=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
            Orders=('Order_ID', 'nunique'),
            Customers=('Customer_ID', 'nunique'),
        ).reset_index()
        seg['AOV'] = (seg['Revenue'] / seg['Orders']).round(2)
        seg['Margin'] = (seg['Profit'] / seg['Revenue'] * 100).round(1)
        seg['Rev_Per_Customer'] = (seg['Revenue'] / seg['Customers']).round(2)
        
        fig = make_subplots(
            rows=1, cols=3,
            subplot_titles=['Revenue Share', 'Avg Order Value', 'Revenue per Customer'],
            specs=[[{"type": "pie"}, {"type": "bar"}, {"type": "bar"}]]
        )
        fig.add_trace(go.Pie(
            labels=seg['Segment'], values=seg['Revenue'],
            marker_colors=COLORS['palette'][:3],
            textinfo='label+percent', hole=0.4
        ), row=1, col=1)
        fig.add_trace(go.Bar(
            x=seg['Segment'], y=seg['AOV'], marker_color=COLORS['palette'][:3],
            text=seg['AOV'].apply(lambda x: f'${x:,.0f}'), textposition='outside'
        ), row=1, col=2)
        fig.add_trace(go.Bar(
            x=seg['Segment'], y=seg['Rev_Per_Customer'], marker_color=COLORS['palette'][:3],
            text=seg['Rev_Per_Customer'].apply(lambda x: f'${x:,.0f}'), textposition='outside'
        ), row=1, col=3)
        
        fig.update_layout(title='Customer Segment Analysis', height=400, showlegend=False)
        
        if save_path:
            fig.write_image(save_path)
        
        best_seg = seg.loc[seg['Rev_Per_Customer'].idxmax()]
        self._add_insight(
            'Segment Analysis',
            f"{best_seg['Segment']} has highest revenue per customer (${best_seg['Rev_Per_Customer']:,.0f})",
            f"Develop targeted B2B programs for {best_seg['Segment']} segment to increase wallet share."
        )
        return fig
    
    # ── Correlation & Pareto ──────────────────────────────────────────
    
    def correlation_heatmap(self, save_path: str = None):
        """Generate correlation heatmap for numeric features."""
        numeric_df = self.df.select_dtypes(include=[np.number])
        corr = numeric_df.corr()
        
        fig = px.imshow(
            corr, text_auto='.2f',
            color_continuous_scale='RdBu_r',
            title='Feature Correlation Heatmap',
            aspect='auto',
        )
        fig.update_layout(height=600, width=800)
        
        if save_path:
            fig.write_image(save_path)
        
        # Find strongest correlations with Profit
        if 'Profit' in corr.columns:
            profit_corr = corr['Profit'].drop('Profit').abs().sort_values(ascending=False)
            top_corr = profit_corr.index[0]
            self._add_insight(
                'Correlation Analysis',
                f"Strongest predictor of Profit: {top_corr} (r = {corr.loc[top_corr, 'Profit']:.2f})",
                f"Use {top_corr} as a primary lever for profit optimization strategies."
            )
        return fig
    
    def pareto_analysis(self, save_path: str = None) -> go.Figure:
        """
        80/20 Pareto Analysis — identify the vital few that drive most revenue.
        
        Business Question: What percentage of products/customers drive 80% of revenue?
        """
        cust = self.df.groupby('Customer_ID')['Sales'].sum().sort_values(ascending=False).reset_index()
        cust['Cumulative_Revenue'] = cust['Sales'].cumsum()
        cust['Cumulative_Pct'] = cust['Cumulative_Revenue'] / cust['Sales'].sum() * 100
        cust['Customer_Pct'] = (np.arange(1, len(cust) + 1) / len(cust) * 100)
        
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=cust['Customer_Pct'], y=cust['Sales'],
            name='Individual Revenue', marker_color=COLORS['primary'], opacity=0.4
        ))
        fig.add_trace(go.Scatter(
            x=cust['Customer_Pct'], y=cust['Cumulative_Pct'],
            name='Cumulative %', mode='lines', yaxis='y2',
            line=dict(color=COLORS['danger'], width=3)
        ))
        # 80% line
        fig.add_hline(y=80, line_dash="dash", line_color="gray",
                      annotation_text="80% Revenue", yref='y2')
        
        fig.update_layout(
            title='Pareto Analysis — Customer Revenue Concentration (80/20 Rule)',
            xaxis_title='Cumulative % of Customers',
            yaxis_title='Individual Revenue ($)',
            yaxis2=dict(title='Cumulative Revenue (%)', overlaying='y', side='right', range=[0, 105]),
            height=500,
        )
        
        if save_path:
            fig.write_image(save_path)
        
        pct_for_80 = cust[cust['Cumulative_Pct'] <= 80].shape[0] / len(cust) * 100
        self._add_insight(
            'Pareto (80/20) Analysis',
            f"{pct_for_80:.0f}% of customers generate 80% of revenue",
            "Prioritize retention of top-tier customers. Develop differentiated service tiers based on contribution."
        )
        return fig
    
    # ── Customer Lifetime Value (Simplified) ──────────────────────────
    
    def customer_lifetime_value(self, save_path: str = None) -> go.Figure:
        """
        Calculate simplified Customer Lifetime Value (CLV).
        
        Formula: CLV = Avg Order Value × Purchase Frequency × Avg Customer Lifespan
        """
        cust = self.df.groupby('Customer_ID').agg(
            Revenue=('Sales', 'sum'),
            Orders=('Order_ID', 'nunique'),
            First_Order=('Order_Date', 'min'),
            Last_Order=('Order_Date', 'max'),
        ).reset_index()
        
        cust['AOV'] = cust['Revenue'] / cust['Orders']
        cust['Lifespan_Days'] = (cust['Last_Order'] - cust['First_Order']).dt.days
        cust['Lifespan_Years'] = np.maximum(cust['Lifespan_Days'] / 365.25, 0.25)  # Min 3 months
        cust['Purchase_Freq'] = cust['Orders'] / cust['Lifespan_Years']
        cust['CLV'] = cust['AOV'] * cust['Purchase_Freq'] * cust['Lifespan_Years']
        
        fig = px.histogram(
            cust, x='CLV', nbins=50,
            color_discrete_sequence=[COLORS['primary']],
            title='Customer Lifetime Value Distribution',
            labels={'CLV': 'Estimated CLV ($)', 'count': 'Number of Customers'},
        )
        fig.add_vline(x=cust['CLV'].median(), line_dash="dash", line_color="red",
                      annotation_text=f"Median: ${cust['CLV'].median():,.0f}")
        fig.update_layout(height=450)
        
        if save_path:
            fig.write_image(save_path)
        
        self._add_insight(
            'Customer Lifetime Value',
            f"Median CLV: ${cust['CLV'].median():,.0f}. Top 10% CLV: ${cust['CLV'].quantile(0.9):,.0f}",
            "Invest up to 20% of CLV in customer acquisition. Focus retention on customers above median CLV."
        )
        return fig, cust
    
    # ── Average Order Value ───────────────────────────────────────────
    
    def avg_order_value_trend(self, save_path: str = None) -> go.Figure:
        """Track Average Order Value over time."""
        monthly = self.df.groupby(self.df['Order_Date'].dt.to_period('M')).agg(
            Revenue=('Sales', 'sum'),
            Orders=('Order_ID', 'nunique'),
        ).reset_index()
        monthly['AOV'] = monthly['Revenue'] / monthly['Orders']
        monthly['Order_Date'] = monthly['Order_Date'].astype(str)
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=monthly['Order_Date'], y=monthly['AOV'],
            mode='lines+markers', name='AOV',
            line=dict(color=COLORS['secondary'], width=2),
            fill='tozeroy', fillcolor='rgba(124, 58, 237, 0.1)',
        ))
        # Moving average
        monthly['AOV_MA'] = monthly['AOV'].rolling(3, min_periods=1).mean()
        fig.add_trace(go.Scatter(
            x=monthly['Order_Date'], y=monthly['AOV_MA'],
            mode='lines', name='3-Month Moving Avg',
            line=dict(color=COLORS['danger'], width=2, dash='dash'),
        ))
        fig.update_layout(
            title='Average Order Value (AOV) Trend',
            xaxis_title='Month', yaxis_title='AOV ($)',
            height=450
        )
        
        if save_path:
            fig.write_image(save_path)
        
        overall_aov = self.df.groupby('Order_ID')['Sales'].sum().mean()
        self._add_insight(
            'Average Order Value',
            f"Overall AOV: ${overall_aov:,.2f}",
            "Implement cross-selling and upselling strategies (bundles, add-ons) to increase AOV by 10-15%."
        )
        return fig
    
    # ── Master Analysis Runner ────────────────────────────────────────
    
    def run_all_analyses(self, save_dir: str = None) -> dict:
        """
        Execute all analyses and return figures dictionary.
        
        Args:
            save_dir: Directory to save all visualizations.
            
        Returns:
            dict: Dictionary of figure name → Plotly figure.
        """
        figures = {}
        
        sp = lambda name: f"{save_dir}/{name}.png" if save_dir else None
        
        print("=" * 60)
        print("ENTERPRISE RETAIL ANALYTICS — FULL EDA SUITE")
        print("=" * 60)
        
        analyses = [
            ('revenue_by_category', self.revenue_by_category),
            ('revenue_by_subcategory', self.revenue_by_subcategory),
            ('profit_by_category', self.profit_by_category),
            ('profit_by_subcategory', self.profit_by_subcategory),
            ('discount_impact', self.discount_impact_analysis),
            ('regional_performance', self.regional_performance),
            ('state_performance', self.state_performance),
            ('monthly_trend', self.monthly_sales_trend),
            ('quarterly_trend', self.quarterly_trend),
            ('yearly_trend', self.yearly_trend),
            ('top_bottom_customers', self.top_bottom_customers),
            ('top_bottom_products', self.top_bottom_products),
            ('shipping_analysis', self.shipping_analysis),
            ('segment_analysis', self.segment_analysis),
            ('correlation_heatmap', self.correlation_heatmap),
            ('pareto_analysis', self.pareto_analysis),
            ('clv_distribution', lambda sp=None: self.customer_lifetime_value(sp)[0]),
            ('aov_trend', self.avg_order_value_trend),
        ]
        
        for name, func in analyses:
            try:
                print(f"  ▸ Running: {name}...")
                fig = func(save_path=sp(name))
                if fig is not None:
                    figures[name] = fig
            except Exception as e:
                print(f"  ✗ Error in {name}: {e}")
        
        print(f"\n✓ Completed {len(figures)} analyses with {len(self.insights)} business insights")
        return figures
