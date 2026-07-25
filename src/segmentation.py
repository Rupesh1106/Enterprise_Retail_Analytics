"""
Customer Segmentation Module
=============================
RFM Analysis and K-Means clustering for strategic customer
segmentation in the Enterprise Retail Analytics project.

Author: Enterprise Analytics Team
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings

warnings.filterwarnings('ignore')

COLORS = ['#2563EB', '#7C3AED', '#059669', '#DC2626', '#D97706', '#0891B2', '#DB2777', '#4F46E5']


class CustomerSegmenter:
    """
    Enterprise customer segmentation engine using RFM analysis
    combined with K-Means clustering.
    
    RFM Framework:
        - Recency (R): How recently did the customer purchase?
        - Frequency (F): How often do they purchase?
        - Monetary (M): How much do they spend?
    
    This is the gold standard approach used by consulting firms
    (McKinsey, BCG, Bain) for customer analytics engagements.
    """
    
    def __init__(self, df: pd.DataFrame, reference_date: str = None):
        """
        Initialize segmenter.
        
        Args:
            df: Cleaned DataFrame with Order_Date, Customer_ID, Sales, Order_ID.
            reference_date: Date to calculate recency from. Defaults to max date + 1 day.
        """
        self.df = df.copy()
        
        if reference_date:
            self.reference_date = pd.to_datetime(reference_date)
        else:
            self.reference_date = self.df['Order_Date'].max() + pd.Timedelta(days=1)
        
        self.rfm_df = None
        self.clustered_df = None
        self.segment_profiles = None
        self.optimal_k = None
    
    def calculate_rfm(self) -> pd.DataFrame:
        """
        Calculate RFM metrics for each customer.
        
        Returns:
            pd.DataFrame: RFM table with Recency, Frequency, Monetary values.
        """
        self.rfm_df = self.df.groupby('Customer_ID').agg(
            Recency=('Order_Date', lambda x: (self.reference_date - x.max()).days),
            Frequency=('Order_ID', 'nunique'),
            Monetary=('Sales', 'sum'),
        ).reset_index()
        
        # Add additional metrics
        cust_agg = self.df.groupby('Customer_ID').agg(
            Avg_Order_Value=('Sales', 'mean'),
            Total_Profit=('Profit', 'sum'),
            Total_Quantity=('Quantity', 'sum'),
            First_Purchase=('Order_Date', 'min'),
            Last_Purchase=('Order_Date', 'max'),
        ).reset_index()
        
        self.rfm_df = self.rfm_df.merge(cust_agg, on='Customer_ID')
        self.rfm_df['Customer_Lifespan_Days'] = (
            self.rfm_df['Last_Purchase'] - self.rfm_df['First_Purchase']
        ).dt.days
        
        print(f"[INFO] RFM calculated for {len(self.rfm_df):,} customers")
        print(f"  Recency  — Mean: {self.rfm_df['Recency'].mean():.0f} days, Median: {self.rfm_df['Recency'].median():.0f} days")
        print(f"  Frequency — Mean: {self.rfm_df['Frequency'].mean():.1f} orders, Median: {self.rfm_df['Frequency'].median():.0f} orders")
        print(f"  Monetary  — Mean: ${self.rfm_df['Monetary'].mean():,.0f}, Median: ${self.rfm_df['Monetary'].median():,.0f}")
        
        return self.rfm_df
    
    def score_rfm(self, n_bins: int = 5) -> pd.DataFrame:
        """
        Assign RFM scores (1-5) using quantile-based binning.
        
        Args:
            n_bins: Number of score bins (default 5).
            
        Returns:
            pd.DataFrame: RFM table with R_Score, F_Score, M_Score, and RFM_Score.
        """
        if self.rfm_df is None:
            self.calculate_rfm()
        
        # Recency: lower is better (score 5 = most recent)
        self.rfm_df['R_Score'] = pd.qcut(
            self.rfm_df['Recency'], q=n_bins, labels=range(n_bins, 0, -1), duplicates='drop'
        ).astype(int)
        
        # Frequency: higher is better
        self.rfm_df['F_Score'] = pd.qcut(
            self.rfm_df['Frequency'].rank(method='first'), q=n_bins,
            labels=range(1, n_bins + 1), duplicates='drop'
        ).astype(int)
        
        # Monetary: higher is better
        self.rfm_df['M_Score'] = pd.qcut(
            self.rfm_df['Monetary'].rank(method='first'), q=n_bins,
            labels=range(1, n_bins + 1), duplicates='drop'
        ).astype(int)
        
        # Combined RFM Score
        self.rfm_df['RFM_Score'] = (
            self.rfm_df['R_Score'].astype(str) +
            self.rfm_df['F_Score'].astype(str) +
            self.rfm_df['M_Score'].astype(str)
        )
        self.rfm_df['RFM_Total'] = self.rfm_df['R_Score'] + self.rfm_df['F_Score'] + self.rfm_df['M_Score']
        
        return self.rfm_df
    
    def assign_segments(self) -> pd.DataFrame:
        """
        Assign business-meaningful segment labels based on RFM scores.
        
        Segment Definitions:
            Champions: Best customers (R≥4, F≥4, M≥4)
            Loyal: Frequent buyers with good spend (F≥3, M≥3)
            Potential Loyalists: Recent, moderate frequency (R≥4, F≥2)
            At Risk: Previously good, declining (R≤2, F≥2, M≥2)
            Lost: Inactive, low engagement (R≤2, F≤2)
            New Customers: Very recent, first-time (R≥4, F=1)
        """
        if 'R_Score' not in self.rfm_df.columns:
            self.score_rfm()
        
        conditions = [
            (self.rfm_df['R_Score'] >= 4) & (self.rfm_df['F_Score'] >= 4) & (self.rfm_df['M_Score'] >= 4),
            (self.rfm_df['F_Score'] >= 3) & (self.rfm_df['M_Score'] >= 3),
            (self.rfm_df['R_Score'] >= 4) & (self.rfm_df['F_Score'] >= 2),
            (self.rfm_df['R_Score'] >= 4) & (self.rfm_df['F_Score'] == 1),
            (self.rfm_df['R_Score'] <= 2) & (self.rfm_df['F_Score'] >= 2),
        ]
        choices = ['Champions', 'Loyal', 'Potential Loyalists', 'New Customers', 'At Risk']
        
        self.rfm_df['Segment'] = np.select(conditions, choices, default='Lost')
        
        return self.rfm_df
    
    def find_optimal_clusters(self, max_k: int = 10) -> int:
        """
        Determine optimal number of clusters using elbow method + silhouette score.
        
        Args:
            max_k: Maximum number of clusters to evaluate.
            
        Returns:
            int: Optimal number of clusters.
        """
        if self.rfm_df is None:
            self.calculate_rfm()
        
        features = self.rfm_df[['Recency', 'Frequency', 'Monetary']].copy()
        scaler = StandardScaler()
        features_scaled = scaler.fit_transform(features)
        
        inertias = []
        silhouettes = []
        K = range(2, max_k + 1)
        
        for k in K:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10, max_iter=300)
            labels = kmeans.fit_predict(features_scaled)
            inertias.append(kmeans.inertia_)
            silhouettes.append(silhouette_score(features_scaled, labels))
        
        self.elbow_data = {'K': list(K), 'Inertia': inertias, 'Silhouette': silhouettes}
        self.optimal_k = list(K)[np.argmax(silhouettes)]
        
        print(f"[INFO] Optimal clusters: {self.optimal_k} (Silhouette: {max(silhouettes):.3f})")
        return self.optimal_k
    
    def apply_kmeans(self, n_clusters: int = None) -> pd.DataFrame:
        """
        Apply K-Means clustering on RFM features.
        
        Args:
            n_clusters: Number of clusters. Uses optimal_k if not specified.
            
        Returns:
            pd.DataFrame: RFM table with cluster assignments.
        """
        if n_clusters is None:
            if self.optimal_k is None:
                self.find_optimal_clusters()
            n_clusters = self.optimal_k
        
        features = self.rfm_df[['Recency', 'Frequency', 'Monetary']].copy()
        scaler = StandardScaler()
        features_scaled = scaler.fit_transform(features)
        
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10, max_iter=300)
        self.rfm_df['Cluster'] = kmeans.fit_predict(features_scaled)
        
        # Label clusters by monetary value (highest spend = Cluster 0)
        cluster_means = self.rfm_df.groupby('Cluster')['Monetary'].mean().sort_values(ascending=False)
        label_map = {old: new for new, old in enumerate(cluster_means.index)}
        self.rfm_df['Cluster'] = self.rfm_df['Cluster'].map(label_map)
        
        # Create cluster profiles
        self.segment_profiles = self.rfm_df.groupby('Cluster').agg(
            Count=('Customer_ID', 'count'),
            Avg_Recency=('Recency', 'mean'),
            Avg_Frequency=('Frequency', 'mean'),
            Avg_Monetary=('Monetary', 'mean'),
            Total_Revenue=('Monetary', 'sum'),
        ).round(1)
        self.segment_profiles['Revenue_Share'] = (
            self.segment_profiles['Total_Revenue'] / self.segment_profiles['Total_Revenue'].sum() * 100
        ).round(1)
        
        self.clustered_df = self.rfm_df.copy()
        return self.clustered_df
    
    def get_segment_recommendations(self) -> pd.DataFrame:
        """
        Generate strategic recommendations for each customer segment.
        
        Returns:
            pd.DataFrame: Segment-level recommendations with actions.
        """
        recommendations = {
            'Champions': {
                'Strategy': 'Retain & Reward',
                'Actions': 'VIP loyalty program, early access to new products, dedicated account manager, referral incentives',
                'Channels': 'Email, Phone, Exclusive Events',
                'Budget_Priority': 'High',
                'Expected_Impact': 'Maintain 95%+ retention, increase AOV by 15%',
            },
            'Loyal': {
                'Strategy': 'Upsell & Cross-sell',
                'Actions': 'Loyalty points acceleration, bundle offers, category expansion campaigns',
                'Channels': 'Email, Push Notifications, In-App',
                'Budget_Priority': 'High',
                'Expected_Impact': 'Increase purchase frequency by 20%, expand category penetration',
            },
            'Potential Loyalists': {
                'Strategy': 'Nurture & Convert',
                'Actions': 'Personalized recommendations, welcome series, satisfaction surveys, first-repeat incentive',
                'Channels': 'Email, SMS, Social Media',
                'Budget_Priority': 'Medium-High',
                'Expected_Impact': 'Convert 40% to Loyal tier within 6 months',
            },
            'New Customers': {
                'Strategy': 'Onboard & Engage',
                'Actions': 'Welcome discount, product education content, onboarding email sequence, NPS survey',
                'Channels': 'Email, In-App, Social',
                'Budget_Priority': 'Medium',
                'Expected_Impact': 'Achieve 30% second-purchase rate within 90 days',
            },
            'At Risk': {
                'Strategy': 'Win-Back Campaign',
                'Actions': 'Re-engagement emails, time-limited discounts, personalized "we miss you" campaigns, feedback surveys',
                'Channels': 'Email, SMS, Direct Mail',
                'Budget_Priority': 'Medium-High',
                'Expected_Impact': 'Reactivate 25% of at-risk customers',
            },
            'Lost': {
                'Strategy': 'Reactivation or Sunset',
                'Actions': 'Final win-back offer, deep discount, survey on reasons for leaving. If unresponsive, sunset from active campaigns.',
                'Channels': 'Email (limited), Direct Mail',
                'Budget_Priority': 'Low',
                'Expected_Impact': 'Reactivate 5-10%, reduce marketing waste on unresponsive contacts',
            },
        }
        
        recs = []
        for segment, details in recommendations.items():
            recs.append({'Segment': segment, **details})
        
        return pd.DataFrame(recs)
    
    # ── Visualization Methods ─────────────────────────────────────────
    
    def plot_rfm_distribution(self) -> go.Figure:
        """Visualize RFM score distributions."""
        fig = make_subplots(rows=1, cols=3, subplot_titles=['Recency', 'Frequency', 'Monetary'])
        
        fig.add_trace(go.Histogram(x=self.rfm_df['Recency'], marker_color=COLORS[0], name='Recency', nbinsx=30), row=1, col=1)
        fig.add_trace(go.Histogram(x=self.rfm_df['Frequency'], marker_color=COLORS[1], name='Frequency', nbinsx=20), row=1, col=2)
        fig.add_trace(go.Histogram(x=self.rfm_df['Monetary'], marker_color=COLORS[2], name='Monetary', nbinsx=30), row=1, col=3)
        
        fig.update_layout(title='RFM Distribution Analysis', height=400, showlegend=False)
        return fig
    
    def plot_segments(self) -> go.Figure:
        """Visualize customer segments."""
        seg_counts = self.rfm_df['Segment'].value_counts().reset_index()
        seg_counts.columns = ['Segment', 'Count']
        
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=['Segment Distribution', 'Segment Revenue'],
            specs=[[{"type": "pie"}, {"type": "bar"}]]
        )
        
        fig.add_trace(go.Pie(
            labels=seg_counts['Segment'], values=seg_counts['Count'],
            marker_colors=COLORS[:len(seg_counts)],
            textinfo='label+percent', hole=0.4
        ), row=1, col=1)
        
        seg_rev = self.rfm_df.groupby('Segment')['Monetary'].sum().sort_values(ascending=True).reset_index()
        fig.add_trace(go.Bar(
            x=seg_rev['Monetary'], y=seg_rev['Segment'], orientation='h',
            marker_color=COLORS[:len(seg_rev)],
            text=seg_rev['Monetary'].apply(lambda x: f'${x:,.0f}'), textposition='outside'
        ), row=1, col=2)
        
        fig.update_layout(title='Customer Segmentation Results', height=450, showlegend=False)
        return fig
    
    def plot_clusters_3d(self) -> go.Figure:
        """3D scatter plot of K-Means clusters."""
        if self.clustered_df is None:
            return None
        
        fig = px.scatter_3d(
            self.clustered_df, x='Recency', y='Frequency', z='Monetary',
            color='Cluster', color_continuous_scale='Viridis',
            title='Customer Clusters (3D — Recency × Frequency × Monetary)',
            labels={'Recency': 'Recency (days)', 'Frequency': 'Order Count', 'Monetary': 'Total Revenue ($)'},
            opacity=0.7,
        )
        fig.update_layout(height=600)
        return fig
    
    def plot_elbow(self) -> go.Figure:
        """Plot elbow curve and silhouette scores."""
        if not hasattr(self, 'elbow_data'):
            return None
        
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Scatter(
            x=self.elbow_data['K'], y=self.elbow_data['Inertia'],
            mode='lines+markers', name='Inertia (Elbow)',
            line=dict(color=COLORS[0], width=2)
        ), secondary_y=False)
        fig.add_trace(go.Scatter(
            x=self.elbow_data['K'], y=self.elbow_data['Silhouette'],
            mode='lines+markers', name='Silhouette Score',
            line=dict(color=COLORS[2], width=2)
        ), secondary_y=True)
        
        if self.optimal_k:
            fig.add_vline(x=self.optimal_k, line_dash="dash", line_color="red",
                          annotation_text=f"Optimal K={self.optimal_k}")
        
        fig.update_layout(title='Cluster Selection — Elbow Method & Silhouette Analysis', height=400)
        fig.update_yaxes(title_text='Inertia', secondary_y=False)
        fig.update_yaxes(title_text='Silhouette Score', secondary_y=True)
        return fig
