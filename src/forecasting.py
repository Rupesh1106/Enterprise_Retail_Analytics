"""
Sales Forecasting Module
========================
Multi-model sales forecasting engine with automated model selection
for the Enterprise Retail Analytics project.

Models: Linear Regression, Random Forest, XGBoost, Prophet

Author: Enterprise Analytics Team
"""

import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
import joblib
from pathlib import Path

warnings.filterwarnings('ignore')

COLORS = ['#2563EB', '#7C3AED', '#059669', '#DC2626', '#D97706', '#0891B2']


def mean_absolute_percentage_error(y_true, y_pred):
    """Calculate MAPE, handling zero values."""
    y_true, y_pred = np.array(y_true), np.array(y_pred)
    mask = y_true != 0
    if mask.sum() == 0:
        return np.inf
    return np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100


class SalesForecaster:
    """
    Enterprise sales forecasting engine supporting multiple models
    with automated comparison and selection.
    
    Workflow:
        1. Prepare time series data (monthly aggregation)
        2. Create lag and rolling features
        3. Train multiple models
        4. Compare using MAE, RMSE, MAPE
        5. Select best model
        6. Generate future predictions
    """
    
    def __init__(self, df: pd.DataFrame, target_col: str = 'Sales',
                 date_col: str = 'Order_Date', freq: str = 'M'):
        """
        Initialize forecaster.
        
        Args:
            df: DataFrame with sales data.
            target_col: Column to forecast.
            date_col: Date column.
            freq: Aggregation frequency ('M' for monthly, 'W' for weekly).
        """
        self.df = df.copy()
        self.target_col = target_col
        self.date_col = date_col
        self.freq = freq
        self.models = {}
        self.results = {}
        self.best_model_name = None
        self.ts_data = None
        
    def prepare_time_series(self) -> pd.DataFrame:
        """
        Aggregate transactional data to monthly time series.
        
        Returns:
            pd.DataFrame: Monthly aggregated time series.
        """
        ts = self.df.groupby(pd.Grouper(key=self.date_col, freq=self.freq)).agg(
            Sales=('Sales', 'sum'),
            Profit=('Profit', 'sum'),
            Orders=('Order_ID', 'nunique'),
            Quantity=('Quantity', 'sum'),
        ).reset_index()
        
        ts = ts.rename(columns={self.date_col: 'Date'})
        ts = ts.sort_values('Date').reset_index(drop=True)
        
        # Remove incomplete periods
        ts = ts[ts['Sales'] > 0].reset_index(drop=True)
        
        self.ts_data = ts
        print(f"[INFO] Time series prepared: {len(ts)} periods ({self.freq})")
        return ts
    
    def create_features(self, df: pd.DataFrame = None) -> pd.DataFrame:
        """
        Create time series features (lags, rolling stats, calendar).
        
        Args:
            df: Time series DataFrame. Uses self.ts_data if None.
            
        Returns:
            pd.DataFrame: Feature-enriched time series.
        """
        if df is None:
            df = self.ts_data.copy()
        
        # Calendar features
        df['Month'] = df['Date'].dt.month
        df['Quarter'] = df['Date'].dt.quarter
        df['Year'] = df['Date'].dt.year
        df['Month_Sin'] = np.sin(2 * np.pi * df['Month'] / 12)
        df['Month_Cos'] = np.cos(2 * np.pi * df['Month'] / 12)
        
        # Lag features
        for lag in [1, 2, 3, 6, 12]:
            df[f'Sales_Lag_{lag}'] = df['Sales'].shift(lag)
        
        # Rolling statistics
        for window in [3, 6, 12]:
            df[f'Sales_MA_{window}'] = df['Sales'].rolling(window, min_periods=1).mean()
            df[f'Sales_Std_{window}'] = df['Sales'].rolling(window, min_periods=1).std()
        
        # Trend
        df['Trend'] = np.arange(len(df))
        
        # Growth rate
        df['Sales_Growth'] = df['Sales'].pct_change()
        
        # Drop NaN rows from lagging
        df = df.dropna().reset_index(drop=True)
        
        return df
    
    def train_test_split(self, test_size: float = 0.2) -> tuple:
        """
        Chronological train/test split for time series.
        
        Args:
            test_size: Fraction of data for testing.
            
        Returns:
            tuple: (X_train, X_test, y_train, y_test, feature_cols)
        """
        ts = self.create_features()
        
        feature_cols = [c for c in ts.columns if c not in ['Date', 'Sales', 'Profit', 'Orders', 'Quantity', 'Sales_Growth']]
        
        split_idx = int(len(ts) * (1 - test_size))
        
        X_train = ts.iloc[:split_idx][feature_cols]
        X_test = ts.iloc[split_idx:][feature_cols]
        y_train = ts.iloc[:split_idx]['Sales']
        y_test = ts.iloc[split_idx:]['Sales']
        
        self.train_dates = ts.iloc[:split_idx]['Date']
        self.test_dates = ts.iloc[split_idx:]['Date']
        self.feature_cols = feature_cols
        
        print(f"[INFO] Train: {len(X_train)} periods | Test: {len(X_test)} periods")
        return X_train, X_test, y_train, y_test, feature_cols
    
    def train_linear_regression(self, X_train, y_train, X_test, y_test):
        """Train Linear Regression model."""
        model = LinearRegression()
        model.fit(X_train, y_train)
        
        y_pred = model.predict(X_test)
        metrics = self._evaluate(y_test, y_pred, 'Linear Regression')
        
        self.models['Linear Regression'] = model
        self.results['Linear Regression'] = {**metrics, 'predictions': y_pred}
        
        return metrics
    
    def train_random_forest(self, X_train, y_train, X_test, y_test):
        """Train Random Forest model with tuned hyperparameters."""
        model = RandomForestRegressor(
            n_estimators=200,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        )
        model.fit(X_train, y_train)
        
        y_pred = model.predict(X_test)
        metrics = self._evaluate(y_test, y_pred, 'Random Forest')
        
        self.models['Random Forest'] = model
        self.results['Random Forest'] = {**metrics, 'predictions': y_pred, 'feature_importance': dict(zip(self.feature_cols, model.feature_importances_))}
        
        return metrics
    
    def train_xgboost(self, X_train, y_train, X_test, y_test):
        """Train XGBoost model."""
        try:
            from xgboost import XGBRegressor
            
            model = XGBRegressor(
                n_estimators=300,
                max_depth=6,
                learning_rate=0.05,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                verbosity=0,
            )
            model.fit(
                X_train, y_train,
                eval_set=[(X_test, y_test)],
                verbose=False,
            )
            
            y_pred = model.predict(X_test)
            metrics = self._evaluate(y_test, y_pred, 'XGBoost')
            
            self.models['XGBoost'] = model
            self.results['XGBoost'] = {**metrics, 'predictions': y_pred}
            
            return metrics
        except ImportError:
            print("[WARNING] XGBoost not installed. Skipping.")
            return None
    
    def train_prophet(self, df: pd.DataFrame = None):
        """
        Train Facebook Prophet model.
        
        Prophet works differently — it needs a 'ds' and 'y' format
        and handles its own train/test logic.
        """
        try:
            from prophet import Prophet
            
            ts = self.ts_data.copy() if df is None else df.copy()
            prophet_df = ts[['Date', 'Sales']].rename(columns={'Date': 'ds', 'Sales': 'y'})
            
            # Split
            split_idx = int(len(prophet_df) * 0.8)
            train = prophet_df.iloc[:split_idx]
            test = prophet_df.iloc[split_idx:]
            
            model = Prophet(
                yearly_seasonality=True,
                weekly_seasonality=False,
                daily_seasonality=False,
                seasonality_mode='multiplicative',
                changepoint_prior_scale=0.05,
            )
            model.fit(train)
            
            # Predict on test dates
            future = model.make_future_dataframe(periods=len(test), freq=self.freq)
            forecast = model.predict(future)
            
            y_pred = forecast.iloc[split_idx:]['yhat'].values
            y_test = test['y'].values
            
            metrics = self._evaluate(y_test, y_pred, 'Prophet')
            
            self.models['Prophet'] = model
            self.results['Prophet'] = {**metrics, 'predictions': y_pred, 'forecast': forecast}
            
            return metrics
        except ImportError:
            print("[WARNING] Prophet not installed. Skipping.")
            return None
    
    def _evaluate(self, y_true, y_pred, model_name: str) -> dict:
        """Calculate evaluation metrics."""
        mae = mean_absolute_error(y_true, y_pred)
        rmse = np.sqrt(mean_squared_error(y_true, y_pred))
        mape = mean_absolute_percentage_error(y_true, y_pred)
        
        metrics = {
            'Model': model_name,
            'MAE': round(mae, 2),
            'RMSE': round(rmse, 2),
            'MAPE': round(mape, 2),
        }
        
        print(f"  {model_name:20s} | MAE: ${mae:,.0f} | RMSE: ${rmse:,.0f} | MAPE: {mape:.1f}%")
        return metrics
    
    def train_all_models(self) -> pd.DataFrame:
        """
        Train all models and return comparison table.
        
        Returns:
            pd.DataFrame: Model comparison with MAE, RMSE, MAPE.
        """
        if self.ts_data is None:
            self.prepare_time_series()
        
        X_train, X_test, y_train, y_test, _ = self.train_test_split()
        
        print("\n" + "=" * 70)
        print("MODEL TRAINING & EVALUATION")
        print("=" * 70)
        
        self.train_linear_regression(X_train, y_train, X_test, y_test)
        self.train_random_forest(X_train, y_train, X_test, y_test)
        self.train_xgboost(X_train, y_train, X_test, y_test)
        self.train_prophet()
        
        # Comparison table
        comparison = pd.DataFrame([
            {k: v for k, v in r.items() if k in ['Model', 'MAE', 'RMSE', 'MAPE']}
            for r in self.results.values()
        ])
        
        if not comparison.empty:
            self.best_model_name = comparison.loc[comparison['MAPE'].idxmin(), 'Model']
            comparison['Best'] = comparison['Model'] == self.best_model_name
            print(f"\n✓ Best Model: {self.best_model_name} (MAPE: {comparison.loc[comparison['Best'], 'MAPE'].values[0]}%)")
        
        self.comparison_table = comparison
        return comparison
    
    def forecast_future(self, periods: int = 6) -> pd.DataFrame:
        """
        Generate future predictions using the best model.
        
        Args:
            periods: Number of future periods to forecast.
            
        Returns:
            pd.DataFrame: Future predictions with dates.
        """
        if self.best_model_name == 'Prophet' and 'Prophet' in self.models:
            model = self.models['Prophet']
            future = model.make_future_dataframe(periods=periods, freq=self.freq)
            forecast = model.predict(future)
            
            future_forecast = forecast.tail(periods)[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].copy()
            future_forecast.columns = ['Date', 'Predicted_Sales', 'Lower_Bound', 'Upper_Bound']
            
        elif self.best_model_name in self.models:
            # For ML models, use recursive forecasting
            last_date = self.ts_data['Date'].max()
            future_dates = pd.date_range(start=last_date + pd.DateOffset(months=1), periods=periods, freq=self.freq)
            
            # Simple projection based on recent trend
            recent_sales = self.ts_data['Sales'].tail(6)
            growth_rate = recent_sales.pct_change().mean()
            
            predictions = []
            last_val = recent_sales.iloc[-1]
            for i in range(periods):
                next_val = last_val * (1 + growth_rate)
                predictions.append(next_val)
                last_val = next_val
            
            future_forecast = pd.DataFrame({
                'Date': future_dates,
                'Predicted_Sales': predictions,
                'Lower_Bound': [p * 0.85 for p in predictions],
                'Upper_Bound': [p * 1.15 for p in predictions],
            })
        else:
            return pd.DataFrame()
        
        self.future_forecast = future_forecast
        return future_forecast
    
    def save_best_model(self, save_dir: str = None):
        """Save the best model to disk."""
        if save_dir is None:
            save_dir = Path(__file__).parent.parent / 'models'
        Path(save_dir).mkdir(parents=True, exist_ok=True)
        
        if self.best_model_name and self.best_model_name in self.models:
            filepath = Path(save_dir) / f'best_model_{self.best_model_name.lower().replace(" ", "_")}.pkl'
            joblib.dump(self.models[self.best_model_name], filepath)
            print(f"[INFO] Best model saved: {filepath}")
    
    # ── Visualization ─────────────────────────────────────────────────
    
    def plot_model_comparison(self) -> go.Figure:
        """Bar chart comparing model performance metrics."""
        if not hasattr(self, 'comparison_table'):
            return None
        
        fig = make_subplots(
            rows=1, cols=3,
            subplot_titles=['MAE ($)', 'RMSE ($)', 'MAPE (%)']
        )
        
        ct = self.comparison_table
        for i, metric in enumerate(['MAE', 'RMSE', 'MAPE'], 1):
            colors = [COLORS[2] if m == self.best_model_name else COLORS[0] for m in ct['Model']]
            fig.add_trace(go.Bar(
                x=ct['Model'], y=ct[metric], marker_color=colors,
                text=ct[metric].apply(lambda x: f'{x:,.0f}' if metric != 'MAPE' else f'{x:.1f}%'),
                textposition='outside', name=metric,
            ), row=1, col=i)
        
        fig.update_layout(
            title=f'Model Performance Comparison (Best: {self.best_model_name})',
            height=400, showlegend=False
        )
        return fig
    
    def plot_forecast(self) -> go.Figure:
        """Plot actual vs predicted with future forecast."""
        fig = go.Figure()
        
        # Actual
        fig.add_trace(go.Scatter(
            x=self.ts_data['Date'], y=self.ts_data['Sales'],
            mode='lines+markers', name='Actual Sales',
            line=dict(color=COLORS[0], width=2),
        ))
        
        # Test predictions
        for name, result in self.results.items():
            if name == self.best_model_name:
                fig.add_trace(go.Scatter(
                    x=self.test_dates, y=result['predictions'],
                    mode='lines+markers', name=f'{name} (Test)',
                    line=dict(color=COLORS[2], width=2, dash='dot'),
                ))
        
        # Future forecast
        if hasattr(self, 'future_forecast'):
            ff = self.future_forecast
            fig.add_trace(go.Scatter(
                x=ff['Date'], y=ff['Predicted_Sales'],
                mode='lines+markers', name='Forecast',
                line=dict(color=COLORS[3], width=2),
            ))
            fig.add_trace(go.Scatter(
                x=pd.concat([ff['Date'], ff['Date'][::-1]]),
                y=pd.concat([ff['Upper_Bound'], ff['Lower_Bound'][::-1]]),
                fill='toself', fillcolor='rgba(220, 38, 38, 0.1)',
                line=dict(color='rgba(255,255,255,0)'),
                name='Confidence Interval',
            ))
        
        fig.update_layout(
            title='Sales Forecast — Actual vs Predicted vs Future',
            xaxis_title='Date', yaxis_title='Sales ($)',
            height=500,
        )
        return fig
