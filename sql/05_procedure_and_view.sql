/*
    RetailBI - 05_procedure_and_view.sql
    Owner: Zain
    Creates:
      1) dbo.usp_PopulateCustomerAttributes
      2) dbo.vw_ML_Dataset

    Run after:
      - 03_create_star_schema.sql
      - 04_populate_dimdate.sql
      - SSIS Package 2 has loaded FactSales and removed customers without facts.

    Contract safeguards:
      - Unknown CustomerKey = -1 is excluded from every customer calculation.
      - The procedure updates DimCustomer only; it never inserts/deletes customers.
      - A purchase event is a distinct calendar day, not an invoice.
      - The data end date is derived from FactSales, never hard-coded.
      - First-purchase weekday/quarter are read from DimDate in the ML view.
      - The view returns all complete-window customers, including cohort 200912.
*/
USE [RetailBI];
GO

/* DROP/CREATE keeps this script compatible with SQL Server 2012+.
   It is safe to re-run before Package 2; it recreates the procedure and view. */
IF OBJECT_ID(N'dbo.vw_ML_Dataset', N'V') IS NOT NULL
    DROP VIEW dbo.vw_ML_Dataset;
GO

IF OBJECT_ID(N'dbo.usp_PopulateCustomerAttributes', N'P') IS NOT NULL
    DROP PROCEDURE dbo.usp_PopulateCustomerAttributes;
GO

CREATE PROCEDURE dbo.usp_PopulateCustomerAttributes
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @DataEndDate DATE;

    /* The contract defines the data end as the latest FactSales timestamp,
       including valid unidentified-customer sales. */
    SELECT @DataEndDate = MAX(CONVERT(DATE, fs.InvoiceDateTime))
    FROM dbo.FactSales AS fs;

    IF @DataEndDate IS NULL
        THROW 51001, 'FactSales is empty; customer attributes cannot be calculated.', 1;

    IF NOT EXISTS
    (
        SELECT 1
        FROM dbo.FactSales
        WHERE CustomerKey <> -1
    )
        THROW 51002, 'FactSales has no identified-customer rows; customer attributes cannot be calculated.', 1;

    ;WITH SalesLines AS
    (
        SELECT
            fs.Source_Row_ID,
            fs.CustomerKey,
            CONVERT(DATE, fs.InvoiceDateTime) AS PurchaseDate,
            fs.InvoiceDateTime,
            fs.Quantity,
            fs.UnitPrice,
            fs.LineAmount,
            dp.StockCode,
            dp.Category,
            fs.Country
        FROM dbo.FactSales AS fs
        INNER JOIN dbo.DimProduct AS dp
            ON dp.ProductKey = fs.ProductKey
        WHERE fs.CustomerKey <> -1
    ),
    PurchaseDays AS
    (
        SELECT CustomerKey, PurchaseDate
        FROM SalesLines
        GROUP BY CustomerKey, PurchaseDate
    ),
    RankedPurchaseDays AS
    (
        SELECT
            CustomerKey,
            PurchaseDate,
            ROW_NUMBER() OVER
            (
                PARTITION BY CustomerKey
                ORDER BY PurchaseDate
            ) AS PurchaseDayRank
        FROM PurchaseDays
    ),
    FirstPurchase AS
    (
        SELECT
            CustomerKey,
            PurchaseDate AS FirstPurchaseDate
        FROM RankedPurchaseDays
        WHERE PurchaseDayRank = 1
    ),
    SecondPurchase AS
    (
        SELECT
            CustomerKey,
            PurchaseDate AS SecondPurchaseDate
        FROM RankedPurchaseDays
        WHERE PurchaseDayRank = 2
    ),
    PurchaseSummary AS
    (
        SELECT
            CustomerKey,
            COUNT(*) AS PurchaseDayCount,
            MAX(PurchaseDate) AS LastPurchaseDate
        FROM PurchaseDays
        GROUP BY CustomerKey
    ),
    FirstDayLines AS
    (
        SELECT sl.*
        FROM SalesLines AS sl
        INNER JOIN FirstPurchase AS fp
            ON fp.CustomerKey = sl.CustomerKey
           AND fp.FirstPurchaseDate = sl.PurchaseDate
    ),
    FirstPurchaseDateTime AS
    (
        SELECT
            CustomerKey,
            MIN(InvoiceDateTime) AS FirstPurchaseDateTime
        FROM FirstDayLines
        GROUP BY CustomerKey
    ),
    /* D11: country from the earliest line on the first purchase day.
       Source_Row_ID provides a deterministic tie-break for equal timestamps. */
    FirstPurchaseCountryRanked AS
    (
        SELECT
            CustomerKey,
            Country,
            ROW_NUMBER() OVER
            (
                PARTITION BY CustomerKey
                ORDER BY InvoiceDateTime, Source_Row_ID
            ) AS rn
        FROM FirstDayLines
    ),
    FirstPurchaseCountry AS
    (
        SELECT CustomerKey, Country
        FROM FirstPurchaseCountryRanked
        WHERE rn = 1
    ),
    FirstBasket AS
    (
        SELECT
            CustomerKey,
            SUM(LineAmount) AS FirstBasketValue,
            COUNT(*) AS FirstBasketLineCount,
            COUNT(DISTINCT Category) AS FirstBasketCategoryCount,
            SUM(Quantity) AS FirstBasketQuantity
        FROM FirstDayLines
        GROUP BY CustomerKey
    ),
    FirstBasketProducts AS
    (
        SELECT
            CustomerKey,
            COUNT(DISTINCT StockCode) AS FirstBasketDistinctProducts
        FROM FirstDayLines
        GROUP BY CustomerKey
    ),
    CategoryTotals AS
    (
        SELECT
            CustomerKey,
            Category,
            SUM(LineAmount) AS CategorySalesAmount,
            SUM(Quantity) AS CategoryQuantity,
            COUNT(*) AS CategoryLineCount
        FROM FirstDayLines
        GROUP BY CustomerKey, Category
    ),
    RankedCategories AS
    (
        SELECT
            CustomerKey,
            Category,
            CategorySalesAmount,
            ROW_NUMBER() OVER
            (
                PARTITION BY CustomerKey
                ORDER BY
                    CategorySalesAmount DESC,
                    CategoryQuantity DESC,
                    CategoryLineCount DESC,
                    Category ASC
            ) AS CategoryRank
        FROM CategoryTotals
    ),
    DominantCategory AS
    (
        SELECT CustomerKey, Category, CategorySalesAmount
        FROM RankedCategories
        WHERE CategoryRank = 1
    ),
    Attributes AS
    (
        SELECT
            fp.CustomerKey,
            fpc.Country,
            fp.FirstPurchaseDate,
            fpdt.FirstPurchaseDateTime,
            YEAR(fp.FirstPurchaseDate) * 100
                + MONTH(fp.FirstPurchaseDate) AS CohortMonthKey,
            dc.Category AS FirstPurchaseCategory,
            fb.FirstBasketValue,
            fb.FirstBasketLineCount,
            fbp.FirstBasketDistinctProducts,
            fb.FirstBasketQuantity,
            fb.FirstBasketCategoryCount,
            CAST
            (
                CASE
                    WHEN NULLIF(fb.FirstBasketValue, 0) IS NULL THEN NULL
                    ELSE dc.CategorySalesAmount
                         / NULLIF(fb.FirstBasketValue, 0)
                END
                AS DECIMAL(9,4)
            ) AS FirstBasketTopCategoryShare,
            sp.SecondPurchaseDate,
            CASE
                WHEN sp.SecondPurchaseDate IS NULL THEN NULL
                ELSE DATEDIFF(DAY, fp.FirstPurchaseDate, sp.SecondPurchaseDate)
            END AS DaysToSecondPurchase,
            ps.LastPurchaseDate,
            ps.PurchaseDayCount,
            DATEDIFF(DAY, fp.FirstPurchaseDate, @DataEndDate) AS DaysObserved,
            CAST
            (
                CASE
                    WHEN DATEDIFF(DAY, fp.FirstPurchaseDate, @DataEndDate) >= 90
                    THEN 1 ELSE 0
                END AS BIT
            ) AS HasComplete90DayWindow,
            CAST
            (
                CASE WHEN ps.PurchaseDayCount >= 2 THEN 1 ELSE 0 END
                AS BIT
            ) AS IsLifetimeRepeat,
            CAST
            (
                CASE
                    WHEN DATEDIFF(DAY, fp.FirstPurchaseDate, @DataEndDate) < 90
                        THEN NULL
                    WHEN sp.SecondPurchaseDate IS NOT NULL
                     AND DATEDIFF(DAY, fp.FirstPurchaseDate, sp.SecondPurchaseDate)
                         BETWEEN 1 AND 90
                        THEN 1
                    ELSE 0
                END AS BIT
            ) AS IsRepeat90Day
        FROM FirstPurchase AS fp
        INNER JOIN FirstPurchaseDateTime AS fpdt
            ON fpdt.CustomerKey = fp.CustomerKey
        INNER JOIN FirstPurchaseCountry AS fpc
            ON fpc.CustomerKey = fp.CustomerKey
        INNER JOIN FirstBasket AS fb
            ON fb.CustomerKey = fp.CustomerKey
        INNER JOIN FirstBasketProducts AS fbp
            ON fbp.CustomerKey = fp.CustomerKey
        INNER JOIN DominantCategory AS dc
            ON dc.CustomerKey = fp.CustomerKey
        INNER JOIN PurchaseSummary AS ps
            ON ps.CustomerKey = fp.CustomerKey
        LEFT JOIN SecondPurchase AS sp
            ON sp.CustomerKey = fp.CustomerKey
    )
    UPDATE c
       SET c.Country = a.Country,
           c.FirstPurchaseDate = a.FirstPurchaseDate,
           c.FirstPurchaseDateTime = a.FirstPurchaseDateTime,
           c.CohortMonthKey = a.CohortMonthKey,
           c.FirstPurchaseCategory = a.FirstPurchaseCategory,
           c.FirstBasketValue = a.FirstBasketValue,
           c.FirstBasketLineCount = a.FirstBasketLineCount,
           c.FirstBasketDistinctProducts = a.FirstBasketDistinctProducts,
           c.FirstBasketQuantity = a.FirstBasketQuantity,
           c.FirstBasketCategoryCount = a.FirstBasketCategoryCount,
           c.FirstBasketTopCategoryShare = a.FirstBasketTopCategoryShare,
           c.SecondPurchaseDate = a.SecondPurchaseDate,
           c.DaysToSecondPurchase = a.DaysToSecondPurchase,
           c.LastPurchaseDate = a.LastPurchaseDate,
           c.PurchaseDayCount = a.PurchaseDayCount,
           c.DaysObserved = a.DaysObserved,
           c.HasComplete90DayWindow = a.HasComplete90DayWindow,
           c.IsLifetimeRepeat = a.IsLifetimeRepeat,
           c.IsRepeat90Day = a.IsRepeat90Day
    FROM dbo.DimCustomer AS c
    INNER JOIN Attributes AS a
        ON a.CustomerKey = c.CustomerKey
    WHERE c.CustomerKey <> -1;
END;
GO

CREATE VIEW dbo.vw_ML_Dataset
AS
    SELECT
        c.CustomerKey,
        c.CohortMonthKey,
        c.Country,
        MONTH(c.FirstPurchaseDate) AS FirstPurchaseMonth,
        dd.Quarter AS FirstPurchaseQuarter,
        dd.DayOfWeek AS FirstPurchaseDayOfWeek,
        DATEPART(HOUR, c.FirstPurchaseDateTime) AS FirstPurchaseHour,
        c.FirstPurchaseCategory,
        c.FirstBasketValue,
        c.FirstBasketLineCount,
        c.FirstBasketDistinctProducts,
        c.FirstBasketQuantity,
        c.FirstBasketCategoryCount,
        c.FirstBasketTopCategoryShare,
        CAST
        (
            c.FirstBasketValue / NULLIF(c.FirstBasketQuantity, 0)
            AS DECIMAL(18,4)
        ) AS AvgUnitPrice,
        c.IsRepeat90Day AS Target90DayRepeat
    FROM dbo.DimCustomer AS c
    INNER JOIN dbo.DimDate AS dd
        ON dd.FullDate = c.FirstPurchaseDate
    WHERE c.CustomerKey <> -1
      AND c.HasComplete90DayWindow = 1;
GO

/* Object-existence checks; data-row checks are in 06_validation_queries.sql. */
SELECT
    OBJECT_ID(N'dbo.usp_PopulateCustomerAttributes', N'P') AS ProcedureObjectId,
    OBJECT_ID(N'dbo.vw_ML_Dataset', N'V') AS ViewObjectId;
GO
