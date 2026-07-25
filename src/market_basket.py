"""
Market Basket Analysis Module
==============================
Association rule mining using the Apriori algorithm for
cross-selling and bundling strategies.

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


class MarketBasketAnalyzer:
    """
    Market Basket Analysis engine for retail cross-selling.
    
    Uses the Apriori algorithm to discover product associations:
        - Which products are frequently bought together?
        - What cross-sell opportunities exist?
        - What product bundles should be created?
    
    Key Metrics:
        - Support: % of transactions containing the itemset
        - Confidence: P(B | A) — probability of buying B given A was bought
        - Lift: How much more likely B is bought when A is bought vs randomly
    """
    
    def __init__(self, df: pd.DataFrame, product_col: str = 'Sub_Category',
                 order_col: str = 'Order_ID'):
        """
        Initialize market basket analyzer.
        
        Args:
            df: Sales DataFrame.
            product_col: Column containing product identifiers.
            order_col: Column containing transaction/order identifiers.
        """
        self.df = df.copy()
        self.product_col = product_col
        self.order_col = order_col
        self.transaction_matrix = None
        self.frequent_itemsets = None
        self.rules = None
    
    def create_transaction_matrix(self) -> pd.DataFrame:
        """
        Create a binary transaction matrix (basket format).
        
        Each row = one transaction, each column = one product,
        values = 1 if product was in the transaction, 0 otherwise.
        
        Returns:
            pd.DataFrame: Binary transaction matrix.
        """
        basket = self.df.groupby([self.order_col, self.product_col])['Quantity'].sum().unstack(fill_value=0)
        basket = (basket > 0).astype(int)
        
        self.transaction_matrix = basket
        
        print(f"[INFO] Transaction matrix created: {basket.shape[0]:,} transactions × {basket.shape[1]} products")
        print(f"  Sparsity: {(1 - basket.sum().sum() / (basket.shape[0] * basket.shape[1])) * 100:.1f}%")
        
        return basket
    
    def find_frequent_itemsets(self, min_support: float = 0.01) -> pd.DataFrame:
        """
        Find frequent itemsets using the Apriori algorithm.
        
        Args:
            min_support: Minimum support threshold (default 1%).
            
        Returns:
            pd.DataFrame: Frequent itemsets with support values.
        """
        if self.transaction_matrix is None:
            self.create_transaction_matrix()
        
        try:
            from mlxtend.frequent_patterns import apriori
            
            self.frequent_itemsets = apriori(
                self.transaction_matrix,
                min_support=min_support,
                use_colnames=True,
                max_len=3,  # Up to 3-item combinations
            )
            
            self.frequent_itemsets['itemsets_str'] = self.frequent_itemsets['itemsets'].apply(
                lambda x: ', '.join(sorted(list(x)))
            )
            self.frequent_itemsets['num_items'] = self.frequent_itemsets['itemsets'].apply(len)
            self.frequent_itemsets = self.frequent_itemsets.sort_values('support', ascending=False)
            
            print(f"[INFO] Found {len(self.frequent_itemsets)} frequent itemsets (min_support={min_support})")
            
            return self.frequent_itemsets
            
        except ImportError:
            print("[WARNING] mlxtend not installed. Using manual implementation.")
            return self._manual_frequent_itemsets(min_support)
    
    def _manual_frequent_itemsets(self, min_support: float) -> pd.DataFrame:
        """Fallback: Manual frequent itemset calculation for single and pair items."""
        basket = self.transaction_matrix
        n_transactions = len(basket)
        
        results = []
        
        # Single items
        for col in basket.columns:
            support = basket[col].sum() / n_transactions
            if support >= min_support:
                results.append({
                    'itemsets': frozenset([col]),
                    'support': round(support, 4),
                    'itemsets_str': col,
                    'num_items': 1,
                })
        
        # Pairs
        cols = basket.columns.tolist()
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                pair_support = ((basket[cols[i]] == 1) & (basket[cols[j]] == 1)).sum() / n_transactions
                if pair_support >= min_support:
                    results.append({
                        'itemsets': frozenset([cols[i], cols[j]]),
                        'support': round(pair_support, 4),
                        'itemsets_str': f"{cols[i]}, {cols[j]}",
                        'num_items': 2,
                    })
        
        self.frequent_itemsets = pd.DataFrame(results).sort_values('support', ascending=False).reset_index(drop=True)
        return self.frequent_itemsets
    
    def generate_association_rules(self, min_confidence: float = 0.3,
                                   min_lift: float = 1.0) -> pd.DataFrame:
        """
        Generate association rules from frequent itemsets.
        
        Args:
            min_confidence: Minimum confidence threshold (default 30%).
            min_lift: Minimum lift threshold (default 1.0 = no worse than random).
            
        Returns:
            pd.DataFrame: Association rules with support, confidence, lift.
        """
        if self.frequent_itemsets is None:
            self.find_frequent_itemsets()
        
        try:
            from mlxtend.frequent_patterns import association_rules
            
            self.rules = association_rules(
                self.frequent_itemsets,
                metric='confidence',
                min_threshold=min_confidence,
            )
            
            # Filter by lift
            self.rules = self.rules[self.rules['lift'] >= min_lift]
            
            # Format for readability
            self.rules['antecedents_str'] = self.rules['antecedents'].apply(lambda x: ', '.join(sorted(list(x))))
            self.rules['consequents_str'] = self.rules['consequents'].apply(lambda x: ', '.join(sorted(list(x))))
            self.rules['rule'] = self.rules['antecedents_str'] + ' → ' + self.rules['consequents_str']
            
            self.rules = self.rules.sort_values('lift', ascending=False).reset_index(drop=True)
            
            print(f"[INFO] Generated {len(self.rules)} association rules")
            
        except ImportError:
            self.rules = self._manual_association_rules(min_confidence, min_lift)
        
        return self.rules
    
    def _manual_association_rules(self, min_confidence: float, min_lift: float) -> pd.DataFrame:
        """Fallback: Manual association rule generation."""
        basket = self.transaction_matrix
        n_transactions = len(basket)
        
        # Get pair itemsets
        pairs = self.frequent_itemsets[self.frequent_itemsets['num_items'] == 2]
        singles = {row['itemsets_str']: row['support'] for _, row in
                   self.frequent_itemsets[self.frequent_itemsets['num_items'] == 1].iterrows()}
        
        rules = []
        for _, row in pairs.iterrows():
            items = list(row['itemsets'])
            pair_support = row['support']
            
            # Generate rules A→B and B→A
            for a, b in [(items[0], items[1]), (items[1], items[0])]:
                if a in singles:
                    confidence = pair_support / singles[a]
                    lift = confidence / singles.get(b, 0.001)
                    
                    if confidence >= min_confidence and lift >= min_lift:
                        rules.append({
                            'antecedents': frozenset([a]),
                            'consequents': frozenset([b]),
                            'antecedents_str': a,
                            'consequents_str': b,
                            'support': pair_support,
                            'confidence': round(confidence, 4),
                            'lift': round(lift, 4),
                            'rule': f'{a} → {b}',
                        })
        
        self.rules = pd.DataFrame(rules).sort_values('lift', ascending=False).reset_index(drop=True)
        print(f"[INFO] Generated {len(self.rules)} association rules (manual)")
        return self.rules
    
    def get_cross_sell_opportunities(self, top_n: int = 10) -> pd.DataFrame:
        """
        Extract top cross-selling opportunities from association rules.
        
        Args:
            top_n: Number of top opportunities to return.
            
        Returns:
            pd.DataFrame: Cross-sell recommendations with business context.
        """
        if self.rules is None or len(self.rules) == 0:
            return pd.DataFrame()
        
        top_rules = self.rules.nlargest(top_n, 'lift').copy()
        
        top_rules['Strategy'] = top_rules.apply(
            lambda r: f"When customer buys {r['antecedents_str']}, recommend {r['consequents_str']} "
                      f"(they're {r['lift']:.1f}x more likely to buy it)",
            axis=1
        )
        
        top_rules['Implementation'] = top_rules.apply(
            lambda r: 'Product page cross-sell' if r['lift'] > 2
                      else 'Cart recommendation' if r['lift'] > 1.5
                      else 'Email follow-up',
            axis=1
        )
        
        return top_rules[['rule', 'support', 'confidence', 'lift', 'Strategy', 'Implementation']]
    
    def get_bundle_recommendations(self, min_lift: float = 1.5) -> pd.DataFrame:
        """
        Generate product bundle recommendations.
        
        Args:
            min_lift: Minimum lift for bundle consideration.
            
        Returns:
            pd.DataFrame: Bundle recommendations with pricing strategy.
        """
        if self.rules is None or len(self.rules) == 0:
            return pd.DataFrame()
        
        bundles = self.rules[self.rules['lift'] >= min_lift].copy()
        
        if len(bundles) == 0:
            return pd.DataFrame()
        
        bundles['Bundle_Name'] = bundles.apply(
            lambda r: f"{r['antecedents_str']} + {r['consequents_str']} Bundle", axis=1
        )
        bundles['Pricing_Strategy'] = bundles['lift'].apply(
            lambda l: '5% bundle discount' if l > 3
                      else '10% bundle discount' if l > 2
                      else '15% bundle discount'
        )
        bundles['Priority'] = bundles['lift'].apply(
            lambda l: 'HIGH' if l > 3 else 'MEDIUM' if l > 2 else 'LOW'
        )
        
        return bundles[['Bundle_Name', 'support', 'confidence', 'lift', 'Pricing_Strategy', 'Priority']]
    
    # ── Visualizations ────────────────────────────────────────────────
    
    def plot_top_associations(self, top_n: int = 15) -> go.Figure:
        """Visualize top association rules by lift."""
        if self.rules is None or len(self.rules) == 0:
            return None
        
        top = self.rules.nlargest(top_n, 'lift')
        
        fig = px.bar(
            top, x='lift', y='rule', orientation='h',
            color='confidence',
            color_continuous_scale='Viridis',
            title=f'Top {min(top_n, len(top))} Association Rules by Lift',
            labels={'lift': 'Lift', 'rule': 'Association Rule', 'confidence': 'Confidence'},
        )
        fig.update_layout(height=500, yaxis={'categoryorder': 'total ascending'})
        return fig
    
    def plot_support_confidence(self) -> go.Figure:
        """Scatter plot of support vs confidence, sized by lift."""
        if self.rules is None or len(self.rules) == 0:
            return None
        
        fig = px.scatter(
            self.rules, x='support', y='confidence', size='lift',
            color='lift', color_continuous_scale='RdYlGn',
            hover_data=['rule'],
            title='Association Rules — Support vs Confidence (Size = Lift)',
            labels={'support': 'Support', 'confidence': 'Confidence', 'lift': 'Lift'},
        )
        fig.update_layout(height=500)
        return fig
    
    def plot_product_cooccurrence(self) -> go.Figure:
        """Heatmap of product co-occurrence frequencies."""
        if self.transaction_matrix is None:
            self.create_transaction_matrix()
        
        basket = self.transaction_matrix
        cooccurrence = basket.T.dot(basket)
        np.fill_diagonal(cooccurrence.values, 0)
        
        fig = px.imshow(
            cooccurrence, text_auto=True,
            color_continuous_scale='Blues',
            title='Product Co-occurrence Matrix',
            aspect='auto',
        )
        fig.update_layout(height=600, width=700)
        return fig
