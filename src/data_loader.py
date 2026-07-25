"""
Data Loader Module
==================
Handles dataset acquisition, validation, and profiling for the
Enterprise Retail Analytics project.

Author: Enterprise Analytics Team
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime


class DataLoader:
    """
    Production-grade data loader for retail analytics datasets.
    
    Responsibilities:
        - Load CSV/Excel datasets with schema validation
        - Profile dataset quality metrics
        - Generate synthetic fallback data if primary source unavailable
        - Document column business context
    """
    
    # Expected schema for Superstore Sales dataset
    EXPECTED_COLUMNS = {
        'Order_ID': {'dtype': 'object', 'description': 'Unique identifier for each sales order. One order can contain multiple line items (products). Critical for calculating order-level metrics like Average Order Value.', 'business_importance': 'HIGH'},
        'Order_Date': {'dtype': 'datetime64', 'description': 'Date when the customer placed the order. Foundation for all time-series analysis, trend detection, and seasonality modeling.', 'business_importance': 'HIGH'},
        'Ship_Date': {'dtype': 'datetime64', 'description': 'Date when the order was shipped. Used to calculate delivery lead time and assess shipping efficiency.', 'business_importance': 'MEDIUM'},
        'Ship_Mode': {'dtype': 'object', 'description': 'Shipping method selected (Standard Class, Second Class, First Class, Same Day). Impacts delivery speed, cost, and customer satisfaction.', 'business_importance': 'MEDIUM'},
        'Customer_ID': {'dtype': 'object', 'description': 'Unique identifier for each customer. Essential for customer-level analytics, segmentation, CLV, and retention analysis.', 'business_importance': 'HIGH'},
        'Segment': {'dtype': 'object', 'description': 'Customer segment (Consumer, Corporate, Home Office). Determines pricing strategy, marketing approach, and service levels.', 'business_importance': 'HIGH'},
        'Country': {'dtype': 'object', 'description': 'Country where the order was placed. Used for geographic analysis and market sizing.', 'business_importance': 'LOW'},
        'State': {'dtype': 'object', 'description': 'US state where the order was delivered. Enables state-level performance benchmarking and regional strategy.', 'business_importance': 'MEDIUM'},
        'Region': {'dtype': 'object', 'description': 'Geographic region (East, West, Central, South). Primary dimension for regional performance comparison and resource allocation.', 'business_importance': 'HIGH'},
        'Category': {'dtype': 'object', 'description': 'Product category (Technology, Furniture, Office Supplies). Top-level product hierarchy for portfolio strategy and category management.', 'business_importance': 'HIGH'},
        'Sub_Category': {'dtype': 'object', 'description': 'Product sub-category (e.g., Phones, Chairs, Binders). Granular product classification for assortment planning and margin analysis.', 'business_importance': 'HIGH'},
        'Sales': {'dtype': 'float64', 'description': 'Revenue generated from the transaction in USD. Primary top-line metric. Does not include returns or adjustments.', 'business_importance': 'HIGH'},
        'Quantity': {'dtype': 'int64', 'description': 'Number of units sold in the transaction. Used for volume analysis, inventory planning, and unit economics.', 'business_importance': 'MEDIUM'},
        'Discount': {'dtype': 'float64', 'description': 'Discount percentage applied (0.0 to 0.8). Key lever affecting profitability. High discounts often correlate with negative margins.', 'business_importance': 'HIGH'},
        'Profit': {'dtype': 'float64', 'description': 'Net profit from the transaction in USD. Can be negative (loss-making). The ultimate measure of business health and sustainability.', 'business_importance': 'HIGH'},
    }
    
    def __init__(self, data_dir: str = None):
        """
        Initialize DataLoader with project data directory.
        
        Args:
            data_dir: Path to the data directory. Defaults to project's data/ folder.
        """
        if data_dir is None:
            self.data_dir = Path(__file__).parent.parent / 'data'
        else:
            self.data_dir = Path(data_dir)
        
        self.raw_dir = self.data_dir / 'raw'
        self.cleaned_dir = self.data_dir / 'cleaned'
        self.generated_dir = self.data_dir / 'generated'
        
        # Ensure directories exist
        for d in [self.raw_dir, self.cleaned_dir, self.generated_dir]:
            d.mkdir(parents=True, exist_ok=True)
    
    def load_dataset(self, filename: str = 'superstore_sales.csv') -> pd.DataFrame:
        """
        Load the retail sales dataset from the raw data directory.
        
        Args:
            filename: Name of the CSV file to load.
            
        Returns:
            pd.DataFrame: Loaded dataset with parsed dates.
            
        Raises:
            FileNotFoundError: If dataset file is not found and synthetic generation fails.
        """
        filepath = self.raw_dir / filename
        
        if not filepath.exists():
            print(f"[INFO] Dataset not found at {filepath}")
            print("[INFO] Generating synthetic dataset as fallback...")
            df = self.generate_synthetic_dataset()
            df.to_csv(filepath, index=False)
            print(f"[INFO] Synthetic dataset saved to {filepath}")
            return df
        
        print(f"[INFO] Loading dataset from {filepath}")
        df = pd.read_csv(
            filepath,
            parse_dates=['Order_Date', 'Ship_Date'] if 'Order_Date' in pd.read_csv(filepath, nrows=0).columns else None
        )
        
        # Parse dates if not already parsed
        for col in ['Order_Date', 'Ship_Date']:
            if col in df.columns and df[col].dtype == 'object':
                df[col] = pd.to_datetime(df[col], errors='coerce')
        
        print(f"[INFO] Dataset loaded: {df.shape[0]:,} rows × {df.shape[1]} columns")
        return df
    
    def validate_schema(self, df: pd.DataFrame) -> dict:
        """
        Validate dataset schema against expected column definitions.
        
        Args:
            df: DataFrame to validate.
            
        Returns:
            dict: Validation report with status, missing columns, extra columns, and type mismatches.
        """
        report = {
            'status': 'PASS',
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'missing_columns': [],
            'extra_columns': [],
            'type_warnings': [],
            'null_summary': {},
            'duplicate_rows': int(df.duplicated().sum()),
        }
        
        expected_cols = set(self.EXPECTED_COLUMNS.keys())
        actual_cols = set(df.columns)
        
        report['missing_columns'] = list(expected_cols - actual_cols)
        report['extra_columns'] = list(actual_cols - expected_cols)
        
        if report['missing_columns']:
            report['status'] = 'WARNING'
        
        # Check for nulls
        null_counts = df.isnull().sum()
        report['null_summary'] = {col: int(count) for col, count in null_counts.items() if count > 0}
        
        # Check data types
        for col, spec in self.EXPECTED_COLUMNS.items():
            if col in df.columns:
                if spec['dtype'] == 'datetime64' and not pd.api.types.is_datetime64_any_dtype(df[col]):
                    report['type_warnings'].append(f"{col}: expected datetime, got {df[col].dtype}")
                elif spec['dtype'] == 'float64' and not pd.api.types.is_float_dtype(df[col]):
                    report['type_warnings'].append(f"{col}: expected float, got {df[col].dtype}")
                elif spec['dtype'] == 'int64' and not pd.api.types.is_integer_dtype(df[col]):
                    report['type_warnings'].append(f"{col}: expected int, got {df[col].dtype}")
        
        if report['type_warnings']:
            report['status'] = 'WARNING'
        
        return report
    
    def profile_dataset(self, df: pd.DataFrame) -> dict:
        """
        Generate a comprehensive dataset profile for business documentation.
        
        Args:
            df: DataFrame to profile.
            
        Returns:
            dict: Comprehensive profile including shape, types, statistics, and quality metrics.
        """
        profile = {
            'shape': {'rows': len(df), 'columns': len(df.columns)},
            'memory_usage_mb': round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
            'date_range': {},
            'numeric_summary': {},
            'categorical_summary': {},
            'quality_score': 0.0,
        }
        
        # Date range
        if 'Order_Date' in df.columns and pd.api.types.is_datetime64_any_dtype(df['Order_Date']):
            profile['date_range'] = {
                'start': str(df['Order_Date'].min().date()),
                'end': str(df['Order_Date'].max().date()),
                'span_days': (df['Order_Date'].max() - df['Order_Date'].min()).days,
            }
        
        # Numeric summary
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            profile['numeric_summary'][col] = {
                'mean': round(float(df[col].mean()), 2),
                'median': round(float(df[col].median()), 2),
                'std': round(float(df[col].std()), 2),
                'min': round(float(df[col].min()), 2),
                'max': round(float(df[col].max()), 2),
                'null_count': int(df[col].isnull().sum()),
                'null_pct': round(float(df[col].isnull().mean()) * 100, 2),
            }
        
        # Categorical summary
        cat_cols = df.select_dtypes(include=['object']).columns
        for col in cat_cols:
            profile['categorical_summary'][col] = {
                'unique_values': int(df[col].nunique()),
                'top_value': str(df[col].mode().iloc[0]) if not df[col].mode().empty else 'N/A',
                'null_count': int(df[col].isnull().sum()),
                'null_pct': round(float(df[col].isnull().mean()) * 100, 2),
            }
        
        # Quality score (0-100)
        completeness = 1 - df.isnull().mean().mean()
        uniqueness = 1 - (df.duplicated().sum() / len(df)) if len(df) > 0 else 1
        profile['quality_score'] = round((completeness * 0.7 + uniqueness * 0.3) * 100, 1)
        
        return profile
    
    def get_column_documentation(self) -> pd.DataFrame:
        """
        Generate a documentation table for all expected columns.
        
        Returns:
            pd.DataFrame: Column documentation with name, type, description, and business importance.
        """
        docs = []
        for col_name, spec in self.EXPECTED_COLUMNS.items():
            docs.append({
                'Column': col_name,
                'Data Type': spec['dtype'],
                'Business Importance': spec['business_importance'],
                'Description': spec['description'],
            })
        return pd.DataFrame(docs)
    
    def generate_synthetic_dataset(self, n_rows: int = 9994, seed: int = 42) -> pd.DataFrame:
        """
        Generate a realistic synthetic retail dataset matching the Superstore schema.
        
        Used as a fallback when the primary dataset is unavailable.
        
        Args:
            n_rows: Number of rows to generate.
            seed: Random seed for reproducibility.
            
        Returns:
            pd.DataFrame: Synthetic dataset with realistic distributions.
        """
        np.random.seed(seed)
        
        # Reference data
        segments = ['Consumer', 'Corporate', 'Home Office']
        segment_weights = [0.52, 0.30, 0.18]
        
        regions = ['West', 'East', 'Central', 'South']
        region_weights = [0.32, 0.29, 0.22, 0.17]
        
        states = {
            'West': ['California', 'Washington', 'Oregon', 'Colorado', 'Arizona', 'Nevada', 'Utah', 'New Mexico', 'Montana', 'Idaho'],
            'East': ['New York', 'Pennsylvania', 'New Jersey', 'Massachusetts', 'Connecticut', 'Virginia', 'Maryland', 'North Carolina', 'Florida', 'Georgia'],
            'Central': ['Texas', 'Illinois', 'Ohio', 'Michigan', 'Indiana', 'Minnesota', 'Wisconsin', 'Missouri', 'Iowa', 'Kansas'],
            'South': ['Tennessee', 'Kentucky', 'Alabama', 'Louisiana', 'Mississippi', 'Arkansas', 'Oklahoma', 'South Carolina', 'West Virginia', 'Nebraska'],
        }
        
        categories = {
            'Technology': {'weight': 0.36, 'sub_cats': ['Phones', 'Accessories', 'Machines', 'Copiers']},
            'Furniture': {'weight': 0.32, 'sub_cats': ['Chairs', 'Tables', 'Bookcases', 'Furnishings']},
            'Office Supplies': {'weight': 0.32, 'sub_cats': ['Storage', 'Binders', 'Art', 'Paper', 'Supplies', 'Labels', 'Fasteners', 'Envelopes', 'Appliances']},
        }
        
        ship_modes = ['Standard Class', 'Second Class', 'First Class', 'Same Day']
        ship_weights = [0.60, 0.19, 0.15, 0.06]
        
        # Generate data
        data = []
        start_date = datetime(2020, 1, 1)
        end_date = datetime(2023, 12, 31)
        date_range = (end_date - start_date).days
        
        n_customers = int(n_rows * 0.08)  # ~800 unique customers
        customer_ids = [f'CG-{np.random.randint(10000, 99999)}' for _ in range(n_customers)]
        
        for i in range(n_rows):
            # Order basics
            order_date = start_date + pd.Timedelta(days=np.random.randint(0, date_range))
            region = np.random.choice(regions, p=region_weights)
            state = np.random.choice(states[region])
            category = np.random.choice(list(categories.keys()), p=[c['weight'] for c in categories.values()])
            sub_cat = np.random.choice(categories[category]['sub_cats'])
            
            # Ship date (1-7 days after order)
            ship_days = {'Standard Class': np.random.randint(3, 8), 'Second Class': np.random.randint(2, 5),
                         'First Class': np.random.randint(1, 3), 'Same Day': 0}
            ship_mode = np.random.choice(ship_modes, p=ship_weights)
            ship_date = order_date + pd.Timedelta(days=ship_days[ship_mode])
            
            # Financial metrics with realistic distributions
            quantity = np.random.choice([1, 2, 3, 4, 5, 6, 7], p=[0.25, 0.25, 0.20, 0.12, 0.08, 0.05, 0.05])
            discount = np.random.choice([0.0, 0.1, 0.2, 0.3, 0.4, 0.5], p=[0.40, 0.15, 0.20, 0.10, 0.10, 0.05])
            
            # Sales based on category
            base_sales = {'Technology': np.random.lognormal(5.5, 1.2), 'Furniture': np.random.lognormal(5.2, 1.0),
                          'Office Supplies': np.random.lognormal(3.8, 1.3)}
            sales = round(base_sales[category] * quantity * (1 - discount * 0.3), 2)
            
            # Profit (margin depends on discount)
            margin = max(-0.3, np.random.normal(0.12 - discount * 0.4, 0.08))
            profit = round(sales * margin, 2)
            
            data.append({
                'Order_ID': f'CA-{order_date.year}-{100000 + i}',
                'Order_Date': order_date,
                'Ship_Date': ship_date,
                'Ship_Mode': ship_mode,
                'Customer_ID': np.random.choice(customer_ids),
                'Segment': np.random.choice(segments, p=segment_weights),
                'Country': 'United States',
                'State': state,
                'Region': region,
                'Category': category,
                'Sub_Category': sub_cat,
                'Sales': sales,
                'Quantity': quantity,
                'Discount': discount,
                'Profit': profit,
            })
        
        return pd.DataFrame(data)
