# Enterprise Retail Analytics & Strategic Decision Support System

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)
![License MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Status Complete](https://img.shields.io/badge/Status-Complete-success.svg)

## 📋 Project Overview
This repository contains the deliverables, code, and analysis for a comprehensive consulting engagement focused on **Enterprise Retail Analytics**. Utilizing a robust dataset of nearly 10,000 retail transactions spanning four years, this project applies the CRISP-DM methodology to diagnose profitability leakage, forecast future demand, segment customers, and prescribe actionable, data-driven strategies. The ultimate goal is to transition the business from simple revenue growth to optimized, high-margin, sustainable profitability.

## 🎯 Business Questions Answered
This analysis provides data-backed answers to the following critical executive questions:
1. What are the primary drivers of revenue and profit across regions and categories?
2. Why is the overall profit margin stagnating despite consistent top-line revenue growth?
3. What is the financial impact of current discounting strategies, and at what threshold do discounts destroy value?
4. Who are our most valuable customers, and what proportion of revenue do they represent?
5. How many customers are at risk of churning, and what is the potential lost revenue?
6. What is the forecasted sales demand for the next 6 months?
7. Which products represent "dead stock" and are costing more to store than they return in profit?
8. How should inventory be categorized and managed to optimize working capital (ABC Analysis)?
9. Which products have the highest purchase affinity, presenting immediate cross-selling/bundling opportunities?
10. What specific, prioritized actions must be taken in the next 30/60/90 days to improve the bottom line?

## 🏗️ Project Architecture
```text
Enterprise_Retail_Analytics/
├── data/                  # Raw and processed datasets
├── notebooks/             # Jupyter notebooks for EDA and Modeling
├── src/                   # Reusable Python scripts and modules
├── reports/               # Detailed markdown and PDF consulting reports
├── presentation/          # Executive slide decks
└── README.md              # Project overview and instructions
```

## 📊 Key Findings
- **Profitability Leakage**: The Furniture category generates $741K in revenue but yields a net margin of just 2.5%, largely driven by unmanaged discounts exceeding 20% in the Central region.
- **Customer Concentration**: 15% of the customer base ("Champions") generates 60% of total revenue, highlighting significant concentration risk.
- **Forecasting Accuracy**: Machine learning models (XGBoost) predict future demand with ~8% MAPE, identifying a recurring Q1 seasonal slump.
- **Inventory Inefficiency**: 50% of the product catalog (C-Items) generates only 5% of revenue, with over 150 identified dead-stock SKUs.
- **Untapped Bundling**: High-confidence purchase affinities exist (e.g., Copiers & Paper), but only 12% of transactions capitalize on these natural bundles.

## 🛠️ Tech Stack

| Tool / Technology | Purpose |
| :--- | :--- |
| **Python 3.10** | Core programming language |
| **Pandas / NumPy** | Data manipulation, cleaning, and aggregation |
| **Scikit-learn** | Machine learning (Clustering, Regression) |
| **XGBoost** | Advanced time-series demand forecasting |
| **MLxtend** | Association rules and Market Basket Analysis (Apriori) |
| **Matplotlib / Seaborn** | Static data visualization and charting |
| **Jupyter Notebooks** | Interactive development and analysis environment |

## 📁 Project Structure
- `reports/consulting_report.md`: The comprehensive, 3000+ word strategic consulting deliverable detailing methodology, findings, and a 90-day roadmap.
- `presentation/executive_presentation.md`: A 15-slide executive summary presentation designed for C-suite stakeholders.
- `README.md`: This file.

## 🚀 Getting Started

### Prerequisites
- Python 3.10 or higher
- Git

### Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/Enterprise_Retail_Analytics.git
   cd Enterprise_Retail_Analytics
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```
3. Install required dependencies:
   ```bash
   pip install pandas numpy scikit-learn xgboost mlxtend matplotlib seaborn jupyter
   ```

### Running the Analysis
1. Ensure the `Superstore.csv` dataset is located in the `data/` directory.
2. Launch Jupyter Notebook:
   ```bash
   jupyter notebook
   ```
3. Open and run the notebooks in the `notebooks/` directory in sequential order to reproduce the data cleaning, EDA, and modeling steps.

## 📈 Dashboard Preview
*(Note: A live BI dashboard is recommended for production. The proposed layout includes:)*
- **Executive Overview**: High-level KPIs (Total Sales, Net Profit, Margin %, Year-over-Year Growth).
- **Profitability Deep-Dive**: Waterfall charts showing gross to net profit, and scatter plots mapping discount % against profit margin.
- **Customer 360**: RFM segmentation breakdown, CLV by segment, and churn risk indicators.
- **Operations & Inventory**: Demand forecast curves, ABC inventory classification tables, and cross-sell association rules.

## 🤝 Contributing
Contributions, issues, and feature requests are welcome. Feel free to check the issues page.

## 📄 License
This project is licensed under the MIT License.

## 👤 Author
**Analytics Consulting Team**
- Lead Consultant / Data Scientist
