-- ============================================================
-- 1. EXECUTIVE SUMMARY METRICS (5 queries)
-- ============================================================

-- Query 1: Total Revenue, Profit, and Orders (High-level snapshot)
-- Gives a high level overview of business health
SELECT 
    COUNT(DISTINCT Order_ID) AS Total_Orders,
    SUM(Sales) AS Total_Revenue,
    SUM(Profit) AS Total_Profit,
    SUM(Profit) / SUM(Sales) * 100 AS Overall_Profit_Margin
FROM sales;

-- Query 2: Year-over-Year (YoY) Growth Summary
-- Assesses business growth trajectory
WITH Yearly_Metrics AS (
    SELECT 
        Order_Year,
        SUM(Sales) AS Revenue,
        SUM(Profit) AS Profit
    FROM sales
    GROUP BY Order_Year
)
SELECT 
    Order_Year,
    Revenue,
    LAG(Revenue) OVER(ORDER BY Order_Year) AS Prev_Year_Revenue,
    (Revenue - LAG(Revenue) OVER(ORDER BY Order_Year)) / LAG(Revenue) OVER(ORDER BY Order_Year) * 100 AS YoY_Revenue_Growth
FROM Yearly_Metrics;

-- Query 3: Average Order Value (AOV)
-- Key indicator for customer purchasing power
SELECT 
    Order_Year, 
    SUM(Sales) / COUNT(DISTINCT Order_ID) AS Average_Order_Value 
FROM sales 
GROUP BY Order_Year 
ORDER BY Order_Year;

-- Query 4: Total Units Sold
-- Measure of volume throughput
SELECT SUM(Quantity) AS Total_Units_Sold FROM sales;

-- Query 5: Number of Active Customers
-- Shows customer base size
SELECT COUNT(DISTINCT Customer_ID) AS Active_Customers FROM sales;

-- ============================================================
-- 2. REVENUE ANALYTICS (8 queries)
-- ============================================================

-- Query 6: Monthly Revenue Trend
-- Identifies seasonality
SELECT Order_Year, Order_Month, SUM(Sales) AS Monthly_Revenue 
FROM sales 
GROUP BY Order_Year, Order_Month 
ORDER BY Order_Year, Order_Month;

-- Query 7: Quarterly Revenue
-- Assesses quarterly business performance
SELECT Order_Year, Order_Quarter, SUM(Sales) AS Quarterly_Revenue 
FROM sales 
GROUP BY Order_Year, Order_Quarter 
ORDER BY Order_Year, Order_Quarter;

-- Query 8: Revenue by Category
-- Shows product portfolio performance
SELECT Category, SUM(Sales) AS Total_Revenue 
FROM sales 
GROUP BY Category 
ORDER BY Total_Revenue DESC;

-- Query 9: Revenue by Region
-- Highlights geographic strengths
SELECT Region, SUM(Sales) AS Regional_Revenue 
FROM sales 
GROUP BY Region 
ORDER BY Regional_Revenue DESC;

-- Query 10: Top 5 Sub-Categories by Revenue
-- Details product revenue drivers
SELECT Sub_Category, SUM(Sales) AS Revenue 
FROM sales 
GROUP BY Sub_Category 
ORDER BY Revenue DESC 
LIMIT 5;

-- Query 11: Revenue by Customer Segment
-- Shows which customer type drives sales
SELECT Segment, SUM(Sales) AS Revenue 
FROM sales 
GROUP BY Segment 
ORDER BY Revenue DESC;

-- Query 12: Sales Contribution by Region (Percentage)
-- Evaluates geographic dependency
WITH Total_Sales AS (SELECT SUM(Sales) as total FROM sales)
SELECT Region, SUM(Sales) AS Revenue, 
       (SUM(Sales) / (SELECT total FROM Total_Sales)) * 100 AS Pct_of_Total 
FROM sales 
GROUP BY Region;

-- Query 13: Revenue by Discount Category
-- Assesses how discounting affects volume
SELECT Discount_Category, SUM(Sales) AS Revenue, COUNT(Order_ID) AS Orders
FROM sales
GROUP BY Discount_Category;

-- ============================================================
-- 3. PROFIT ANALYTICS (7 queries)
-- ============================================================

-- Query 14: Profit Margin by Category
-- Identifies most lucrative product lines
SELECT Category, SUM(Profit) AS Total_Profit, 
       (SUM(Profit) / SUM(Sales)) * 100 AS Margin_Pct 
FROM sales 
GROUP BY Category;

-- Query 15: Loss-Making Products
-- Flags products dragging down profitability
SELECT Sub_Category, SUM(Profit) AS Total_Loss 
FROM sales 
WHERE Is_Profitable = 0 
GROUP BY Sub_Category 
ORDER BY Total_Loss ASC;

-- Query 16: Discount Impact on Profitability
-- Evaluates the cost of discounting
SELECT Discount, AVG(Profit) AS Avg_Profit, AVG(Profit_Margin) AS Avg_Margin 
FROM sales 
GROUP BY Discount 
ORDER BY Discount;

-- Query 17: Regional Profitability
-- Checks which regions are actually profitable
SELECT Region, SUM(Profit) AS Total_Profit 
FROM sales 
GROUP BY Region 
ORDER BY Total_Profit DESC;

-- Query 18: State-level Profit Margins (Top 10)
-- Identifies best performing local markets
SELECT State, SUM(Profit) / SUM(Sales) * 100 AS Margin 
FROM sales 
GROUP BY State 
ORDER BY Margin DESC LIMIT 10;

-- Query 19: Bottom 5 States by Profit
-- Identifies problem areas requiring intervention
SELECT State, SUM(Profit) AS Profit 
FROM sales 
GROUP BY State 
ORDER BY Profit ASC LIMIT 5;

-- Query 20: Segment Profitability
-- Shows which customer segments are most cost-effective to serve
SELECT Segment, SUM(Profit) AS Total_Profit, SUM(Profit)/SUM(Sales)*100 AS Margin
FROM sales
GROUP BY Segment;

-- ============================================================
-- 4. CUSTOMER ANALYTICS (8 queries)
-- ============================================================

-- Query 21: Top 10 Customers by Lifetime Value (CLV)
-- Identifies VIP clients
SELECT Customer_ID, SUM(Sales) AS CLV, SUM(Profit) AS Lifetime_Profit 
FROM sales 
GROUP BY Customer_ID 
ORDER BY CLV DESC LIMIT 10;

-- Query 22: Customer Purchase Frequency
-- Measures customer engagement
SELECT Customer_ID, COUNT(DISTINCT Order_ID) AS Order_Count 
FROM sales 
GROUP BY Customer_ID 
ORDER BY Order_Count DESC;

-- Query 23: Average Orders per Customer
-- Benchmark for customer loyalty
WITH Customer_Orders AS (
    SELECT Customer_ID, COUNT(DISTINCT Order_ID) AS order_cnt 
    FROM sales GROUP BY Customer_ID
)
SELECT AVG(order_cnt) AS Avg_Orders_Per_Customer FROM Customer_Orders;

-- Query 24: Customer Ranking by Profit (DENSE_RANK)
-- Tiers customers based on net value
SELECT Customer_ID, SUM(Profit) as Total_Profit,
       DENSE_RANK() OVER(ORDER BY SUM(Profit) DESC) as Profit_Rank
FROM sales
GROUP BY Customer_ID
LIMIT 20;

-- Query 25: Bottom 10 Customers (Money Losers)
-- Identifies toxic customers buying at high discounts
SELECT Customer_ID, SUM(Profit) AS Net_Loss, SUM(Discount) AS Total_Discount
FROM sales
GROUP BY Customer_ID
ORDER BY Net_Loss ASC
LIMIT 10;

-- Query 26: One-Time vs Repeat Customers
-- Assesses retention effectiveness
WITH Cust_Counts AS (
    SELECT Customer_ID, COUNT(DISTINCT Order_ID) as orders FROM sales GROUP BY Customer_ID
)
SELECT 
    CASE WHEN orders = 1 THEN 'One-Time' ELSE 'Repeat' END AS Customer_Type,
    COUNT(Customer_ID) AS Count
FROM Cust_Counts
GROUP BY CASE WHEN orders = 1 THEN 'One-Time' ELSE 'Repeat' END;

-- Query 27: Customer Segment by Region
-- Cross-tabulation of demographics
SELECT Region, Segment, COUNT(DISTINCT Customer_ID) AS Customers
FROM sales
GROUP BY Region, Segment;

-- Query 28: Top Customer per Region
-- Finds the best customer in each territory
WITH Ranked_Cust AS (
    SELECT Region, Customer_ID, SUM(Sales) as Total_Sales,
           ROW_NUMBER() OVER(PARTITION BY Region ORDER BY SUM(Sales) DESC) as rn
    FROM sales
    GROUP BY Region, Customer_ID
)
SELECT Region, Customer_ID, Total_Sales FROM Ranked_Cust WHERE rn = 1;

-- ============================================================
-- 5. PRODUCT ANALYTICS (5 queries)
-- ============================================================

-- Query 29: Most Sold Sub-Categories (Volume)
-- Identifies high-demand items
SELECT Sub_Category, SUM(Quantity) AS Total_Quantity 
FROM sales 
GROUP BY Sub_Category 
ORDER BY Total_Quantity DESC;

-- Query 30: Product Category Performance Matrix
-- Comprehensive view of category health
SELECT Category, SUM(Sales) AS Revenue, SUM(Profit) AS Profit, SUM(Quantity) AS Units
FROM sales
GROUP BY Category;

-- Query 31: Average Discount by Category
-- Shows pricing pressure across product lines
SELECT Category, AVG(Discount) AS Avg_Discount
FROM sales
GROUP BY Category;

-- Query 32: Highest Profit Margin Sub-Categories
-- Highlights premium product segments
SELECT Sub_Category, (SUM(Profit)/SUM(Sales))*100 AS Margin_Pct
FROM sales
GROUP BY Sub_Category
ORDER BY Margin_Pct DESC LIMIT 5;

-- Query 33: Underperforming Products (High Volume, Negative Profit)
-- Flags products where more sales = more losses
SELECT Sub_Category, SUM(Quantity) AS Units, SUM(Profit) AS Total_Profit
FROM sales
GROUP BY Sub_Category
HAVING Total_Profit < 0
ORDER BY Units DESC;

-- ============================================================
-- 6. OPERATIONS & SHIPPING (4 queries)
-- ============================================================

-- Query 34: Average Delivery Time by Ship Mode
-- Evaluates logistics performance
SELECT Ship_Mode, AVG(Delivery_Days) AS Avg_Delivery_Days 
FROM sales 
GROUP BY Ship_Mode;

-- Query 35: Preferred Shipping Mode
-- Understands customer logistics choices
SELECT Ship_Mode, COUNT(Order_ID) AS Total_Orders 
FROM sales 
GROUP BY Ship_Mode 
ORDER BY Total_Orders DESC;

-- Query 36: Delivery Time Impact on Profitability
-- Checks if fast shipping eats margins
SELECT Delivery_Days, AVG(Profit_Margin) AS Avg_Margin
FROM sales
GROUP BY Delivery_Days
ORDER BY Delivery_Days;

-- Query 37: Late Shipments Analysis
-- Assuming > 5 days is late, checks frequency
SELECT COUNT(Order_ID) AS Late_Orders, 
       (COUNT(Order_ID) * 100.0 / (SELECT COUNT(*) FROM sales)) AS Pct_Late
FROM sales
WHERE Delivery_Days > 5;

-- ============================================================
-- 7. ADVANCED SQL (8 queries)
-- ============================================================

-- Query 38: Running Total of Revenue (Cumulative Sum)
-- Tracks continuous growth over time
WITH Monthly AS (
    SELECT Order_Year, Order_Month, SUM(Sales) as Monthly_Sales 
    FROM sales GROUP BY Order_Year, Order_Month
)
SELECT Order_Year, Order_Month, Monthly_Sales,
       SUM(Monthly_Sales) OVER(ORDER BY Order_Year, Order_Month) AS Cumulative_Revenue
FROM Monthly;

-- Query 39: Moving Average of Sales (3-Month)
-- Smooths out volatility for trend analysis
WITH Monthly AS (
    SELECT Order_Year, Order_Month, SUM(Sales) as Monthly_Sales 
    FROM sales GROUP BY Order_Year, Order_Month
)
SELECT Order_Year, Order_Month, Monthly_Sales,
       AVG(Monthly_Sales) OVER(ORDER BY Order_Year, Order_Month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS Moving_Avg_3M
FROM Monthly;

-- Query 40: State-to-State Comparison (Self-Join)
-- Compares sales between two specific states
SELECT s1.State, s1.Sales, s2.State, s2.Sales
FROM (SELECT State, SUM(Sales) as Sales FROM sales GROUP BY State) s1
JOIN (SELECT State, SUM(Sales) as Sales FROM sales GROUP BY State) s2
ON s1.State = 'California' AND s2.State = 'New York';

-- Query 41: Categorizing Order Sizes (CASE WHEN)
-- Segmentation of transaction values
SELECT Order_ID, Sales,
    CASE 
        WHEN Sales > 1000 THEN 'High Value'
        WHEN Sales BETWEEN 200 AND 1000 THEN 'Medium Value'
        ELSE 'Low Value' 
    END AS Order_Size_Bucket
FROM sales;

-- Query 42: Handling Nulls / Missing Data (COALESCE)
-- Example ensuring no null discount values break calculations
SELECT Order_ID, Sales, COALESCE(Discount, 0) AS Safe_Discount
FROM sales LIMIT 10;

-- Query 43: Subquery in SELECT (Percentage of Total Revenue per Order)
-- Shows contribution of each order to the grand total
SELECT Order_ID, Sales,
       (Sales / (SELECT SUM(Sales) FROM sales)) * 100 AS Pct_of_Total
FROM sales
ORDER BY Sales DESC LIMIT 5;

-- Query 44: Next Purchase Date (LEAD Function)
-- Tracks time between purchases for customers
SELECT Customer_ID, Order_Date,
       LEAD(Order_Date) OVER(PARTITION BY Customer_ID ORDER BY Order_Date) AS Next_Order_Date
FROM sales;

-- Query 45: Finding Orders Above Average Value (Subquery in WHERE)
-- Filters for strictly above-average transactions
SELECT Order_ID, Customer_ID, Sales
FROM sales
WHERE Sales > (SELECT AVG(Sales) FROM sales)
ORDER BY Sales DESC;
