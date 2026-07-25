"""
Data Preprocessing Module
=========================
Professional data cleaning and feature engineering pipeline
for the Enterprise Retail Analytics project.

Author: Enterprise Analytics Team
"""

import pandas as pd
import numpy as np
from pathlib import Path
from scipy import stats
import warnings

warnings.filterwarnings('ignore')


class DataCleaner:
    """
    Production-grade data cleaning pipeline for retail datasets.
    
    Implements industry-standard preprocessing steps:
        - Duplicate detection and removal
        - Missing value imputation
        - Outlier detection (IQR and Z-score methods)
        - Data type casting and validation
        - Invalid value handling
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize cleaner with a copy of the raw DataFrame.
        
        Args:
            df: Raw DataFrame to clean.
        """
        self.df = df.copy()
        self.cleaning_log = []
        self._log("Initialized DataCleaner", f"Shape: {self.df.shape}")
    
    def _log(self, action: str, detail: str):
        """Record a cleaning action for audit trail."""
        self.cleaning_log.append({'action': action, 'detail': detail})
    
    def get_cleaning_report(self) -> pd.DataFrame:
        """Return the full cleaning audit log as a DataFrame."""
        return pd.DataFrame(self.cleaning_log)
    
    def remove_duplicates(self) -> 'DataCleaner':
        """
        Remove exact duplicate rows.
        
        Business Rationale:
            Duplicate records inflate revenue and order metrics,
            leading to incorrect KPIs and flawed decision-making.
        """
        before = len(self.df)
        self.df = self.df.drop_duplicates()
        removed = before - len(self.df)
        self._log("Remove Duplicates", f"Removed {removed:,} duplicate rows ({removed/before*100:.2f}%)")
        return self
    
    def handle_missing_values(self) -> 'DataCleaner':
        """
        Impute missing values using appropriate strategies per column type.
        
        Strategy:
            - Numeric columns: Median imputation (robust to outliers)
            - Categorical columns: Mode imputation (most frequent value)
            - Date columns: Forward fill (preserve temporal ordering)
            
        Business Rationale:
            Missing data reduces sample size and can bias analysis.
            Median imputation preserves distribution shape while mode
            maintains the most common business pattern.
        """
        null_before = self.df.isnull().sum()
        total_nulls = null_before.sum()
        
        if total_nulls == 0:
            self._log("Handle Missing Values", "No missing values found")
            return self
        
        # Numeric columns: median
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if self.df[col].isnull().any():
                median_val = self.df[col].median()
                self.df[col].fillna(median_val, inplace=True)
                self._log("Impute Missing", f"{col}: filled {int(null_before[col])} nulls with median ({median_val:.2f})")
        
        # Categorical columns: mode
        cat_cols = self.df.select_dtypes(include=['object']).columns
        for col in cat_cols:
            if self.df[col].isnull().any():
                mode_val = self.df[col].mode().iloc[0] if not self.df[col].mode().empty else 'Unknown'
                self.df[col].fillna(mode_val, inplace=True)
                self._log("Impute Missing", f"{col}: filled {int(null_before[col])} nulls with mode ('{mode_val}')")
        
        # Date columns: forward fill
        date_cols = self.df.select_dtypes(include=['datetime64']).columns
        for col in date_cols:
            if self.df[col].isnull().any():
                self.df[col].fillna(method='ffill', inplace=True)
                self.df[col].fillna(method='bfill', inplace=True)
                self._log("Impute Missing", f"{col}: forward/backward filled {int(null_before[col])} nulls")
        
        remaining = self.df.isnull().sum().sum()
        self._log("Handle Missing Values", f"Resolved {total_nulls - remaining} of {total_nulls} missing values")
        return self
    
    def detect_outliers(self, method: str = 'iqr', threshold: float = 1.5) -> pd.DataFrame:
        """
        Detect outliers in numeric columns using IQR or Z-score method.
        
        Args:
            method: 'iqr' for Interquartile Range or 'zscore' for Z-score.
            threshold: IQR multiplier (default 1.5) or Z-score threshold (default 3.0).
            
        Returns:
            pd.DataFrame: Summary of outliers detected per column.
            
        Business Rationale:
            Outliers can represent data entry errors, fraud, or genuinely
            exceptional transactions. Identifying them enables proper handling
            (cap, remove, or investigate).
        """
        outlier_summary = []
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            if method == 'iqr':
                Q1 = self.df[col].quantile(0.25)
                Q3 = self.df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower = Q1 - threshold * IQR
                upper = Q3 + threshold * IQR
                outliers = self.df[(self.df[col] < lower) | (self.df[col] > upper)]
            elif method == 'zscore':
                z_scores = np.abs(stats.zscore(self.df[col].dropna()))
                outliers = self.df[col].dropna()[z_scores > (threshold if threshold > 1.5 else 3.0)]
            else:
                raise ValueError(f"Unknown method: {method}. Use 'iqr' or 'zscore'.")
            
            count = len(outliers)
            pct = count / len(self.df) * 100
            outlier_summary.append({
                'Column': col,
                'Method': method.upper(),
                'Outlier_Count': count,
                'Outlier_Pct': round(pct, 2),
                'Lower_Bound': round(lower, 2) if method == 'iqr' else 'N/A',
                'Upper_Bound': round(upper, 2) if method == 'iqr' else 'N/A',
            })
        
        summary_df = pd.DataFrame(outlier_summary)
        self._log("Detect Outliers", f"Method: {method.upper()}, Found outliers in {(summary_df['Outlier_Count'] > 0).sum()} columns")
        return summary_df
    
    def cap_outliers(self, columns: list = None, method: str = 'iqr', threshold: float = 1.5) -> 'DataCleaner':
        """
        Cap outliers at the boundary values (winsorization).
        
        Args:
            columns: List of columns to cap. Defaults to all numeric columns.
            method: 'iqr' for IQR-based capping.
            threshold: IQR multiplier for boundary calculation.
        """
        if columns is None:
            columns = self.df.select_dtypes(include=[np.number]).columns.tolist()
        
        for col in columns:
            if col in self.df.columns:
                Q1 = self.df[col].quantile(0.25)
                Q3 = self.df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower = Q1 - threshold * IQR
                upper = Q3 + threshold * IQR
                
                capped_low = (self.df[col] < lower).sum()
                capped_high = (self.df[col] > upper).sum()
                
                self.df[col] = self.df[col].clip(lower=lower, upper=upper)
                
                if capped_low + capped_high > 0:
                    self._log("Cap Outliers", f"{col}: capped {capped_low} low, {capped_high} high values")
        
        return self
    
    def convert_data_types(self) -> 'DataCleaner':
        """
        Ensure correct data types for all columns.
        
        Business Rationale:
            Correct types enable proper aggregation, sorting, and
            time-series analysis. String dates cannot be used for
            trend analysis without conversion.
        """
        # Date columns
        for col in ['Order_Date', 'Ship_Date']:
            if col in self.df.columns and not pd.api.types.is_datetime64_any_dtype(self.df[col]):
                self.df[col] = pd.to_datetime(self.df[col], errors='coerce')
                self._log("Type Conversion", f"{col}: converted to datetime")
        
        # Numeric columns
        for col in ['Sales', 'Profit', 'Discount']:
            if col in self.df.columns and not pd.api.types.is_float_dtype(self.df[col]):
                self.df[col] = pd.to_numeric(self.df[col], errors='coerce').astype(float)
                self._log("Type Conversion", f"{col}: converted to float64")
        
        if 'Quantity' in self.df.columns and not pd.api.types.is_integer_dtype(self.df['Quantity']):
            self.df['Quantity'] = pd.to_numeric(self.df['Quantity'], errors='coerce').astype('Int64')
            self._log("Type Conversion", "Quantity: converted to Int64")
        
        return self
    
    def handle_invalid_values(self) -> 'DataCleaner':
        """
        Detect and handle business-rule violations.
        
        Rules:
            - Sales must be >= 0
            - Quantity must be >= 1
            - Discount must be between 0 and 1
            - Ship_Date must be >= Order_Date
        """
        # Negative sales
        if 'Sales' in self.df.columns:
            neg_sales = (self.df['Sales'] < 0).sum()
            if neg_sales > 0:
                self.df.loc[self.df['Sales'] < 0, 'Sales'] = self.df['Sales'].abs()
                self._log("Fix Invalid", f"Sales: corrected {neg_sales} negative values to absolute")
        
        # Zero or negative quantity
        if 'Quantity' in self.df.columns:
            bad_qty = (self.df['Quantity'] < 1).sum()
            if bad_qty > 0:
                self.df.loc[self.df['Quantity'] < 1, 'Quantity'] = 1
                self._log("Fix Invalid", f"Quantity: set {bad_qty} zero/negative values to 1")
        
        # Discount out of range
        if 'Discount' in self.df.columns:
            bad_disc = ((self.df['Discount'] < 0) | (self.df['Discount'] > 1)).sum()
            if bad_disc > 0:
                self.df['Discount'] = self.df['Discount'].clip(0, 1)
                self._log("Fix Invalid", f"Discount: clipped {bad_disc} out-of-range values to [0, 1]")
        
        # Ship date before order date
        if 'Ship_Date' in self.df.columns and 'Order_Date' in self.df.columns:
            bad_dates = (self.df['Ship_Date'] < self.df['Order_Date']).sum()
            if bad_dates > 0:
                mask = self.df['Ship_Date'] < self.df['Order_Date']
                self.df.loc[mask, 'Ship_Date'] = self.df.loc[mask, 'Order_Date'] + pd.Timedelta(days=3)
                self._log("Fix Invalid", f"Ship_Date: corrected {bad_dates} dates earlier than Order_Date")
        
        return self
    
    def clean(self) -> pd.DataFrame:
        """
        Execute the full cleaning pipeline and return the cleaned DataFrame.
        
        Pipeline:
            1. Remove duplicates
            2. Convert data types
            3. Handle invalid values
            4. Handle missing values
            5. Detect outliers (report only, no removal)
        """
        self.remove_duplicates()
        self.convert_data_types()
        self.handle_invalid_values()
        self.handle_missing_values()
        self.detect_outliers()
        
        self._log("Pipeline Complete", f"Final shape: {self.df.shape}")
        return self.df


class FeatureEngineer:
    """
    Feature engineering pipeline for retail analytics.
    
    Creates business-meaningful derived features that power
    downstream analysis, segmentation, and modeling.
    """
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with a cleaned DataFrame.
        
        Args:
            df: Cleaned DataFrame from DataCleaner.
        """
        self.df = df.copy()
        self.features_added = []
    
    def add_temporal_features(self) -> 'FeatureEngineer':
        """
        Extract time-based features from Order_Date.
        
        Business Value:
            Temporal features enable seasonality detection, trend analysis,
            and time-based segmentation critical for demand forecasting.
        """
        if 'Order_Date' not in self.df.columns:
            return self
        
        self.df['Order_Year'] = self.df['Order_Date'].dt.year
        self.df['Order_Month'] = self.df['Order_Date'].dt.month
        self.df['Order_Quarter'] = self.df['Order_Date'].dt.quarter
        self.df['Order_DayOfWeek'] = self.df['Order_Date'].dt.dayofweek
        self.df['Order_WeekOfYear'] = self.df['Order_Date'].dt.isocalendar().week.astype(int)
        self.df['Order_MonthName'] = self.df['Order_Date'].dt.month_name()
        self.df['Order_DayName'] = self.df['Order_Date'].dt.day_name()
        self.df['Is_Weekend'] = self.df['Order_DayOfWeek'].isin([5, 6]).astype(int)
        self.df['Is_MonthEnd'] = self.df['Order_Date'].dt.is_month_end.astype(int)
        self.df['Is_QuarterEnd'] = self.df['Order_Date'].dt.is_quarter_end.astype(int)
        
        self.features_added.extend([
            'Order_Year', 'Order_Month', 'Order_Quarter', 'Order_DayOfWeek',
            'Order_WeekOfYear', 'Order_MonthName', 'Order_DayName',
            'Is_Weekend', 'Is_MonthEnd', 'Is_QuarterEnd'
        ])
        return self
    
    def add_delivery_features(self) -> 'FeatureEngineer':
        """
        Calculate shipping and delivery metrics.
        
        Business Value:
            Delivery time directly impacts customer satisfaction and repeat
            purchase rate. Understanding shipping patterns helps optimize
            logistics costs and set realistic delivery expectations.
        """
        if 'Ship_Date' in self.df.columns and 'Order_Date' in self.df.columns:
            self.df['Delivery_Days'] = (self.df['Ship_Date'] - self.df['Order_Date']).dt.days
            self.df['Is_Late_Delivery'] = 0
            
            # Define expected delivery times by ship mode
            expected_days = {
                'Same Day': 0, 'First Class': 2,
                'Second Class': 4, 'Standard Class': 6
            }
            
            if 'Ship_Mode' in self.df.columns:
                for mode, max_days in expected_days.items():
                    mask = (self.df['Ship_Mode'] == mode) & (self.df['Delivery_Days'] > max_days)
                    self.df.loc[mask, 'Is_Late_Delivery'] = 1
            
            self.features_added.extend(['Delivery_Days', 'Is_Late_Delivery'])
        return self
    
    def add_financial_features(self) -> 'FeatureEngineer':
        """
        Create derived financial metrics.
        
        Business Value:
            Profit margin reveals true product economics beyond top-line
            revenue. Discount categorization enables analysis of pricing
            strategy effectiveness.
        """
        # Profit Margin
        if 'Profit' in self.df.columns and 'Sales' in self.df.columns:
            self.df['Profit_Margin'] = np.where(
                self.df['Sales'] != 0,
                (self.df['Profit'] / self.df['Sales'] * 100).round(2),
                0
            )
            self.df['Is_Profitable'] = (self.df['Profit'] > 0).astype(int)
            self.features_added.extend(['Profit_Margin', 'Is_Profitable'])
        
        # Revenue per unit
        if 'Sales' in self.df.columns and 'Quantity' in self.df.columns:
            self.df['Revenue_Per_Unit'] = (self.df['Sales'] / self.df['Quantity']).round(2)
            self.features_added.append('Revenue_Per_Unit')
        
        # Discount Category
        if 'Discount' in self.df.columns:
            self.df['Discount_Category'] = pd.cut(
                self.df['Discount'],
                bins=[-0.001, 0.0, 0.1, 0.3, 1.0],
                labels=['No Discount', 'Low (1-10%)', 'Medium (11-30%)', 'High (31%+)']
            )
            self.features_added.append('Discount_Category')
        
        # Revenue Bucket
        if 'Sales' in self.df.columns:
            self.df['Revenue_Bucket'] = pd.qcut(
                self.df['Sales'],
                q=4,
                labels=['Small', 'Medium', 'Large', 'Enterprise'],
                duplicates='drop'
            )
            self.features_added.append('Revenue_Bucket')
        
        return self
    
    def add_all_features(self) -> pd.DataFrame:
        """
        Execute the full feature engineering pipeline.
        
        Returns:
            pd.DataFrame: DataFrame with all engineered features.
        """
        self.add_temporal_features()
        self.add_delivery_features()
        self.add_financial_features()
        
        print(f"[INFO] Feature Engineering Complete: Added {len(self.features_added)} new features")
        print(f"[INFO] New columns: {', '.join(self.features_added)}")
        return self.df
    
    def get_features_summary(self) -> pd.DataFrame:
        """Return a summary of all engineered features."""
        summary = []
        for feat in self.features_added:
            if feat in self.df.columns:
                dtype = str(self.df[feat].dtype)
                nulls = int(self.df[feat].isnull().sum())
                unique = int(self.df[feat].nunique()) if hasattr(self.df[feat], 'nunique') else 'N/A'
                summary.append({
                    'Feature': feat,
                    'Type': dtype,
                    'Nulls': nulls,
                    'Unique_Values': unique,
                })
        return pd.DataFrame(summary)
