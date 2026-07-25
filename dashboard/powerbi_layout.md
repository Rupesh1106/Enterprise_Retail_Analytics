# Power BI Dashboard Layout Specification
**Project:** Enterprise Retail Analytics  
**Objective:** Provide strategic decision support through actionable, data-driven visualization.

## General Configuration
- **Theme/Colors:** Corporate Blue (#004B87), Success Green (#28A745), Warning Yellow (#FFC107), Alert Red (#DC3545), Neutral Gray (#6C757D)
- **Background:** Light Gray (#F8F9FA) for high contrast and readability.
- **Global Filters:** Year, Quarter, Region, Category (applied across all pages unless specified).

---

## Page 1: Executive Summary
**Purpose:** High-level overview of business health and KPIs for C-suite.

- **KPI Cards:**
  - *Total Revenue:* `SUM(Sales[Sales])`
  - *Total Profit:* `SUM(Sales[Profit])`
  - *Profit Margin:* `[Total Profit] / [Total Revenue]`
  - *Total Orders:* `DISTINCTCOUNT(Sales[Order_ID])`
  - *Average Order Value (AOV):* `[Total Revenue] / [Total Orders]`
- **Visuals:**
  - **Revenue Trend (Line Chart):** X=Order_Date (Month/Year), Y=Total Revenue. Shows temporal growth.
  - **Profit Trend (Line Chart):** X=Order_Date (Month/Year), Y=Total Profit. Overlaid with target line.
  - **Regional Performance (Filled Map):** Location=State, Color=Profit Margin (Red to Green scale).
- **Interactions:** Clicking a region filters the KPI cards and trend lines.

---

## Page 2: Sales Analysis
**Purpose:** Deep dive into revenue drivers, channels, and product movement.

- **Visuals:**
  - **Revenue by Category (Column Chart):** X=Category, Y=Total Revenue.
  - **Revenue by Sub-Category (Bar Chart - Horizontal):** Y=Sub-Category, X=Total Revenue. Sorted descending.
  - **Monthly Sales Trend (Area Chart):** X=Month, Y=Sales, Legend=Year. Assesses seasonality.
  - **Segment Comparison (Donut Chart):** Legend=Segment, Values=Total Revenue.
  - **Top 10 Products (Matrix/Table):** Columns: Product Name, Sales, Quantity, YoY Growth.

---

## Page 3: Profit Analysis
**Purpose:** Identify margin drivers, cost leaks, and discounting impact.

- **Visuals:**
  - **Profit by Category (Waterfall Chart):** Category -> Sub-Category breakdowns showing cumulative profit.
  - **Margin by Sub-Category (Clustered Bar Chart):** Y=Sub-Category, X=Profit Margin %. Highlight negatives in Red.
  - **Discount vs Profit (Scatter Plot):** X=Discount, Y=Profit, Size=Sales, Details=Order_ID. Shows diminishing returns of heavy discounting.
  - **Loss-Making Products (Table):** Sub-Category, Total Loss, Units Sold. Filtered for Profit < 0.

---

## Page 4: Customer Analysis
**Purpose:** Understand customer base, loyalty, and lifetime value (CLV).

- **Visuals:**
  - **Customer Segment Distribution (Pie Chart):** Segments by unique customer count.
  - **Top 10 Customers by CLV (Table):** Customer Name, Total Sales, Total Profit, Order Count.
  - **CLV Distribution (Histogram):** X=Revenue Buckets, Y=Count of Customers.
  - **Repeat Rate KPI:** `(Count of Repeat Customers) / (Total Customers)`. Display as Gauge.
- **Interactions:** Selecting a customer filters other pages via drill-through to see their specific purchase history.

---

## Page 5: Forecast & Predictive Analysis
**Purpose:** Forward-looking projections for proactive strategy.

- **Visuals:**
  - **Actual vs Forecast (Line and Stacked Column Chart):** Historical sales (Columns) vs Forecasted sales (Line using built-in forecasting or Python visual).
  - **Growth Projection (Waterfall):** Expected revenue bridges from Current Quarter to Next Quarter.
  - **KPI Card:** Next Quarter Expected Revenue.

---

## Page 6: Inventory & Product Velocity
**Purpose:** Operational insights for supply chain and stock management.

- **Visuals:**
  - **ABC Classification (Stacked Bar):** A (Top 80% Rev), B (Next 15%), C (Bottom 5%).
  - **Product Velocity (Treemap):** Group=Sub-Category, Size=Quantity Sold, Color=Profit Margin.
  - **Inventory Recommendations (Table):** Flags slow-moving, low-margin products for potential delisting or promotion.

---

## Page 7: Strategic Recommendations
**Purpose:** Actionable takeaways presented directly in the dashboard.

- **Visuals:**
  - **Priorities Matrix (Scatter Plot):** X=Effort/Cost, Y=Business Impact. Custom data input for strategic initiatives.
  - **Action Items List (Multi-row Card or Table):** 
    - E.g., "Reduce discounts on Furniture to >15%"
    - "Target 'Home Office' segment in the South Region"
  - **Expected Impact Metrics (Cards):** Projected $ savings if recommendations are implemented.
