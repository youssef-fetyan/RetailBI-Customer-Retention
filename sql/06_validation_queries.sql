/*
    RetailBI - 06_validation_queries.sql
    Owner: Zain
    Purpose: Validate the loaded warehouse against docs/database_contract.md
             section 12 and docs/business_definitions.md section 3.

    Run only after:
      1) Package 1 has loaded both staging tables.
      2) Package 2 has completed successfully, including the customer procedure.
      3) ETL_CurrentVersion has been updated with the successful Package 2 run.

    This script reports the checks first, then raises an error if a required
    reference value does not match. It does not modify project data.
*/
USE [RetailBI];
GO

SET NOCOUNT ON;
GO

IF DB_NAME() <> N'RetailBI'
    THROW 50060, 'Run validation in the RetailBI database.', 1;
GO

/* 1. Main row counts and sales totals. */
SELECT
    (SELECT COUNT(*) FROM dbo.stg_InvoiceLines) AS StagedInvoiceLines,
    (SELECT COUNT(*) FROM dbo.FactSales) AS FactSalesRows,
    (SELECT COUNT(*) FROM dbo.Audit_RejectedRows) AS RejectedRows,
    (SELECT COUNT(*) FROM dbo.stg_InvoiceLines)
      - (SELECT COUNT(*) FROM dbo.FactSales)
      - (SELECT COUNT(*) FROM dbo.Audit_RejectedRows) AS StagedMinusLoadedAndRejected;

SELECT
    COUNT(*) AS FactSalesRows,
    SUM(CASE WHEN CustomerKey <> -1 THEN 1 ELSE 0 END) AS IdentifiedCustomerLines,
    SUM(CASE WHEN CustomerKey = -1 THEN 1 ELSE 0 END) AS UnknownCustomerLines,
    CAST(SUM(LineAmount) AS DECIMAL(18,2)) AS TotalStoreSales,
    CAST(SUM(CASE WHEN CustomerKey <> -1 THEN LineAmount ELSE 0 END) AS DECIMAL(18,2))
        AS IdentifiedCustomerSales,
    CAST(SUM(CASE WHEN CustomerKey = -1 THEN LineAmount ELSE 0 END) AS DECIMAL(18,2))
        AS UnknownCustomerSales
FROM dbo.FactSales;

/* 2. Audit reason-code distribution. */
SELECT ReasonCode, COUNT(*) AS RejectedRows
FROM dbo.Audit_RejectedRows
GROUP BY ReasonCode
ORDER BY CASE ReasonCode
    WHEN 'CXL' THEN 1
    WHEN 'CONVERT_ERROR' THEN 2
    WHEN 'QTY_NONPOS' THEN 3
    WHEN 'PRICE_NONPOS' THEN 4
    WHEN 'NON_MERCH' THEN 5
    WHEN 'NO_CATEGORY' THEN 6
    ELSE 7
END;

/* 3. Dimension counts and Unknown-member integrity. */
SELECT
    (SELECT COUNT(*) FROM dbo.DimDate) AS DimDateRows,
    (SELECT COUNT(*) FROM dbo.DimProduct) AS DimProductRows,
    (SELECT COUNT(*) FROM dbo.DimCustomer) AS DimCustomerRows,
    (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1) AS EligibleCustomers,
    (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey = -1) AS UnknownCustomerRows;

SELECT *
FROM dbo.DimCustomer
WHERE CustomerKey = -1;

/* 4. Customer retention and first-basket reference checks. */
SELECT
    COUNT(*) AS EligibleCustomers,
    SUM(CASE WHEN IsLifetimeRepeat = 1 THEN 1 ELSE 0 END) AS LifetimeRepeatCustomers,
    CAST
    (
        100.0 * SUM(CASE WHEN IsLifetimeRepeat = 1 THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0)
        AS DECIMAL(9,2)
    ) AS LifetimeRepeatRatePct,
    SUM(CASE WHEN HasComplete90DayWindow = 1 THEN 1 ELSE 0 END)
        AS CustomersWithComplete90DayWindow,
    SUM(CASE WHEN IsRepeat90Day = 1 THEN 1 ELSE 0 END)
        AS RepeatWithin90Days,
    CAST
    (
        100.0 * SUM(CASE WHEN IsRepeat90Day = 1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN HasComplete90DayWindow = 1 THEN 1 ELSE 0 END), 0)
        AS DECIMAL(9,2)
    ) AS Repeat90DayRatePct,
    SUM(CASE WHEN FirstBasketCategoryCount > 1 THEN 1 ELSE 0 END)
        AS FirstPurchasesWithMultipleCategories
FROM dbo.DimCustomer
WHERE CustomerKey <> -1;

/* 5. ML view and D12 sensitivity split. */
SELECT
    COUNT(*) AS MLViewRows,
    SUM(CASE WHEN Target90DayRepeat = 1 THEN 1 ELSE 0 END) AS MLRepeatTargets,
    SUM(CASE WHEN Target90DayRepeat = 0 THEN 1 ELSE 0 END) AS MLNonRepeatTargets,
    SUM(CASE WHEN Target90DayRepeat IS NULL THEN 1 ELSE 0 END) AS NullTargets,
    SUM(CASE WHEN CustomerKey = -1 THEN 1 ELSE 0 END) AS UnknownCustomers
FROM dbo.vw_ML_Dataset;

SELECT
    COUNT(*) AS PrimaryModelRows,
    SUM(CASE WHEN Target90DayRepeat = 1 THEN 1 ELSE 0 END) AS PrimaryModelRepeatTargets,
    SUM(CASE WHEN Target90DayRepeat = 0 THEN 1 ELSE 0 END) AS PrimaryModelNonRepeatTargets
FROM dbo.vw_ML_Dataset
WHERE CohortMonthKey <> 200912;

/* 6. DimDate integrity and locale-independent weekday checks. */
SELECT
    COUNT(*) AS DimDateRows,
    SUM(CONVERT(INT, IsObserved)) AS ObservedDays,
    MIN(FullDate) AS FirstDate,
    MAX(FullDate) AS LastDate
FROM dbo.DimDate;

SELECT FullDate, DayOfWeek, DayOfWeekName, IsWeekend, IsObserved
FROM dbo.DimDate
WHERE FullDate IN
(
    CONVERT(DATE, '20100315', 112),
    CONVERT(DATE, '20100320', 112),
    CONVERT(DATE, '20100321', 112)
)
ORDER BY FullDate;

/* 7. Orphan fact rows: every count must be zero. */
SELECT
    SUM(CASE WHEN dd.DateKey IS NULL THEN 1 ELSE 0 END) AS OrphanDateKeys,
    SUM(CASE WHEN dc.CustomerKey IS NULL THEN 1 ELSE 0 END) AS OrphanCustomerKeys,
    SUM(CASE WHEN dp.ProductKey IS NULL THEN 1 ELSE 0 END) AS OrphanProductKeys
FROM dbo.FactSales AS fs
LEFT JOIN dbo.DimDate AS dd ON dd.DateKey = fs.DateKey
LEFT JOIN dbo.DimCustomer AS dc ON dc.CustomerKey = fs.CustomerKey
LEFT JOIN dbo.DimProduct AS dp ON dp.ProductKey = fs.ProductKey;

/* 8. Duplicate-line audit. Expected: 1,821 extra valid copies. */
SELECT
    SUM(CASE WHEN DuplicateSeqNo > 1 THEN 1 ELSE 0 END) AS ExtraDuplicateCopies,
    SUM(CASE WHEN DuplicateSeqNo IS NULL OR DuplicateSeqNo < 1 THEN 1 ELSE 0 END)
        AS InvalidDuplicateSequenceRows
FROM dbo.FactSales;

/* 9. ETL control state. */
SELECT *
FROM dbo.ETL_CurrentVersion;

SELECT PackageName, Status, COUNT(*) AS RunCount
FROM dbo.ETL_RunLog
GROUP BY PackageName, Status
ORDER BY PackageName, Status;

SELECT *
FROM dbo.ETL_RunLog
WHERE Status = N'Running'
ORDER BY StartedAt;

/* 10. Final hard checks. */
DECLARE @Failures TABLE
(
    CheckName NVARCHAR(200) NOT NULL,
    ActualValue NVARCHAR(200) NULL,
    ExpectedValue NVARCHAR(200) NOT NULL
);

IF (SELECT COUNT(*) FROM dbo.stg_InvoiceLines) <> 170078
    INSERT INTO @Failures VALUES (N'Staging invoice-line rows',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.stg_InvoiceLines)), N'170078');

IF (SELECT COUNT(*) FROM dbo.stg_InvoiceLines)
   <> (SELECT COUNT(*) FROM dbo.FactSales) + (SELECT COUNT(*) FROM dbo.Audit_RejectedRows)
    INSERT INTO @Failures VALUES (N'Staged = loaded + rejected',
        CONVERT(NVARCHAR(200),
            (SELECT COUNT(*) FROM dbo.FactSales) + (SELECT COUNT(*) FROM dbo.Audit_RejectedRows)),
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.stg_InvoiceLines)));

IF (SELECT COUNT(*) FROM dbo.FactSales) <> 165479
    INSERT INTO @Failures VALUES (N'FactSales rows',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.FactSales)), N'165479');

IF (SELECT COUNT(*) FROM dbo.FactSales WHERE CustomerKey <> -1) <> 128442
    INSERT INTO @Failures VALUES (N'Identified-customer fact lines',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.FactSales WHERE CustomerKey <> -1)), N'128442');

IF (SELECT COUNT(*) FROM dbo.FactSales WHERE CustomerKey = -1) <> 37037
    INSERT INTO @Failures VALUES (N'Unknown-customer fact lines',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.FactSales WHERE CustomerKey = -1)), N'37037');

IF (SELECT COUNT(*) FROM dbo.Audit_RejectedRows) <> 4599
    INSERT INTO @Failures VALUES (N'Audit rejected rows',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.Audit_RejectedRows)), N'4599');

IF EXISTS
(
    SELECT 1
    FROM (VALUES
        ('CXL', 2948),
        ('QTY_NONPOS', 556),
        ('PRICE_NONPOS', 396),
        ('NON_MERCH', 699),
        ('CONVERT_ERROR', 0),
        ('NO_CATEGORY', 0)
    ) AS expected(ReasonCode, ExpectedRows)
    FULL OUTER JOIN
    (
        SELECT ReasonCode, COUNT(*) AS ActualRows
        FROM dbo.Audit_RejectedRows
        GROUP BY ReasonCode
    ) AS actual
      ON actual.ReasonCode = expected.ReasonCode
    WHERE ISNULL(actual.ActualRows, 0) <> ISNULL(expected.ExpectedRows, 0)
       OR expected.ReasonCode IS NULL
)
    INSERT INTO @Failures VALUES (N'Audit reason-code counts', N'Mismatch', N'CXL 2948; QTY_NONPOS 556; PRICE_NONPOS 396; NON_MERCH 699; other 0');

IF (SELECT COUNT(*) FROM dbo.stg_ProductCategory) <> 4537
    INSERT INTO @Failures VALUES (N'Staging product-category rows',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.stg_ProductCategory)), N'4537');

IF (SELECT COUNT(*) FROM dbo.DimProduct) <> 4537
    INSERT INTO @Failures VALUES (N'DimProduct rows',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.DimProduct)), N'4537');

IF (SELECT COUNT(*) FROM dbo.DimCustomer) <> 987
    INSERT INTO @Failures VALUES (N'DimCustomer total rows',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.DimCustomer)), N'987');

IF (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1) <> 986
    INSERT INTO @Failures VALUES (N'Eligible customers',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1)), N'986');

IF (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey = -1 AND CustomerID IS NULL AND Country = N'Unknown'
    AND FirstPurchaseDate IS NULL AND FirstPurchaseDateTime IS NULL AND CohortMonthKey IS NULL
    AND FirstPurchaseCategory IS NULL AND FirstBasketValue IS NULL
    AND FirstBasketLineCount IS NULL AND FirstBasketDistinctProducts IS NULL
    AND FirstBasketQuantity IS NULL AND FirstBasketCategoryCount IS NULL
    AND FirstBasketTopCategoryShare IS NULL AND SecondPurchaseDate IS NULL
    AND DaysToSecondPurchase IS NULL AND LastPurchaseDate IS NULL
    AND PurchaseDayCount IS NULL AND DaysObserved IS NULL
    AND HasComplete90DayWindow IS NULL AND IsLifetimeRepeat IS NULL
    AND IsRepeat90Day IS NULL) <> 1
    INSERT INTO @Failures VALUES (N'Unknown customer member',
        N'Missing, duplicated, or populated incorrectly', N'one clean row: key -1, Country Unknown');

IF (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1 AND IsLifetimeRepeat = 1) <> 701
    INSERT INTO @Failures VALUES (N'Lifetime repeat customers',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1 AND IsLifetimeRepeat = 1)), N'701');

IF (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1 AND HasComplete90DayWindow = 1) <> 891
    INSERT INTO @Failures VALUES (N'Complete 90-day customers',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1 AND HasComplete90DayWindow = 1)), N'891');

IF (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1 AND IsRepeat90Day = 1) <> 392
    INSERT INTO @Failures VALUES (N'90-day repeat customers',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1 AND IsRepeat90Day = 1)), N'392');

IF (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1 AND FirstBasketCategoryCount > 1) <> 908
    INSERT INTO @Failures VALUES (N'First purchases with multiple categories',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.DimCustomer WHERE CustomerKey <> -1 AND FirstBasketCategoryCount > 1)), N'908');

IF (SELECT COUNT(*) FROM dbo.vw_ML_Dataset) <> 891
    INSERT INTO @Failures VALUES (N'ML view rows',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.vw_ML_Dataset)), N'891');

IF (SELECT COUNT(*) FROM dbo.vw_ML_Dataset WHERE Target90DayRepeat = 1) <> 392
    INSERT INTO @Failures VALUES (N'ML view positive targets',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.vw_ML_Dataset WHERE Target90DayRepeat = 1)), N'392');

IF (SELECT COUNT(*) FROM dbo.vw_ML_Dataset WHERE Target90DayRepeat IS NULL OR CustomerKey = -1) <> 0
    INSERT INTO @Failures VALUES (N'ML view null targets or Unknown rows', N'Found', N'0');

IF (SELECT COUNT(*) FROM dbo.vw_ML_Dataset WHERE CohortMonthKey <> 200912) <> 722
    INSERT INTO @Failures VALUES (N'D12 primary-model rows',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.vw_ML_Dataset WHERE CohortMonthKey <> 200912)), N'722');

IF (SELECT COUNT(*) FROM dbo.vw_ML_Dataset WHERE CohortMonthKey <> 200912 AND Target90DayRepeat = 1) <> 295
    INSERT INTO @Failures VALUES (N'D12 primary-model repeat targets',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.vw_ML_Dataset WHERE CohortMonthKey <> 200912 AND Target90DayRepeat = 1)), N'295');

IF (SELECT COUNT(*) FROM dbo.DimDate) <> 1095
    INSERT INTO @Failures VALUES (N'DimDate rows',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.DimDate)), N'1095');

IF (SELECT COUNT(*) FROM dbo.DimDate WHERE IsObserved = 1) <> 739
    INSERT INTO @Failures VALUES (N'Observed DimDate rows',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.DimDate WHERE IsObserved = 1)), N'739');

IF NOT EXISTS
(
    SELECT 1 FROM dbo.DimDate
    WHERE FullDate = CONVERT(DATE, '20100315', 112)
      AND DayOfWeek = 1 AND DayOfWeekName = N'Monday'
)
    INSERT INTO @Failures VALUES (N'Monday weekday mapping', N'Incorrect', N'2010-03-15 = 1 / Monday');

IF NOT EXISTS
(
    SELECT 1 FROM dbo.DimDate
    WHERE FullDate = CONVERT(DATE, '20100321', 112)
      AND DayOfWeek = 7 AND DayOfWeekName = N'Sunday'
)
    INSERT INTO @Failures VALUES (N'Sunday weekday mapping', N'Incorrect', N'2010-03-21 = 7 / Sunday');

IF ABS
(
    (SELECT CAST(SUM(LineAmount) AS DECIMAL(18,2)) FROM dbo.FactSales)
    - CONVERT(DECIMAL(18,2), 3302897.96)
) > 0.01
    INSERT INTO @Failures VALUES (N'Total store sales',
        CONVERT(NVARCHAR(200), (SELECT CAST(SUM(LineAmount) AS DECIMAL(18,2)) FROM dbo.FactSales)), N'3302897.96');

IF ABS
(
    (SELECT CAST(SUM(LineAmount) AS DECIMAL(18,2)) FROM dbo.FactSales WHERE CustomerKey <> -1)
    - CONVERT(DECIMAL(18,2), 2920360.60)
) > 0.01
    INSERT INTO @Failures VALUES (N'Identified customer sales',
        CONVERT(NVARCHAR(200), (SELECT CAST(SUM(LineAmount) AS DECIMAL(18,2)) FROM dbo.FactSales WHERE CustomerKey <> -1)), N'2920360.60');

IF ABS
(
    (SELECT CAST(SUM(LineAmount) AS DECIMAL(18,2)) FROM dbo.FactSales WHERE CustomerKey = -1)
    - CONVERT(DECIMAL(18,2), 382537.36)
) > 0.01
    INSERT INTO @Failures VALUES (N'Unknown-customer sales',
        CONVERT(NVARCHAR(200), (SELECT CAST(SUM(LineAmount) AS DECIMAL(18,2)) FROM dbo.FactSales WHERE CustomerKey = -1)), N'382537.36');

IF (SELECT COUNT(*) FROM dbo.FactSales WHERE DuplicateSeqNo > 1) <> 1821
    INSERT INTO @Failures VALUES (N'Extra duplicate copies',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.FactSales WHERE DuplicateSeqNo > 1)), N'1821');

IF EXISTS
(
    SELECT 1
    FROM dbo.vw_ML_Dataset
    WHERE FirstPurchaseCategory IS NULL OR LTRIM(RTRIM(FirstPurchaseCategory)) = N''
)
    INSERT INTO @Failures VALUES (N'ML first-purchase category completeness', N'NULL or blank found', N'0');

IF (SELECT MIN(FullDate) FROM dbo.DimDate) <> CONVERT(DATE, '20090101', 112)
   OR (SELECT MAX(FullDate) FROM dbo.DimDate) <> CONVERT(DATE, '20111231', 112)
    INSERT INTO @Failures VALUES (N'DimDate boundaries', N'Incorrect', N'2009-01-01 to 2011-12-31');

IF (SELECT COUNT(*) FROM dbo.ETL_CurrentVersion) <> 1
    INSERT INTO @Failures VALUES (N'ETL_CurrentVersion row count',
        CONVERT(NVARCHAR(200), (SELECT COUNT(*) FROM dbo.ETL_CurrentVersion)), N'1');

IF EXISTS (SELECT 1 FROM dbo.ETL_CurrentVersion WHERE VersionStamp = N'NOT_LOADED')
    INSERT INTO @Failures VALUES (N'ETL_CurrentVersion stamp', N'NOT_LOADED', N'A successful run stamp');

IF NOT EXISTS
(
    SELECT 1
    FROM dbo.ETL_CurrentVersion AS cv
    INNER JOIN dbo.ETL_RunLog AS rl
        ON rl.RunID = cv.RunID
    WHERE rl.PackageName = N'02_Transform_Load_And_Finalize'
      AND rl.Status = N'Succeeded'
)
    INSERT INTO @Failures VALUES (N'Current version successful Package 2 run', N'No matching run', N'One successful Package 2 run');

IF EXISTS (SELECT 1 FROM dbo.ETL_RunLog WHERE Status = N'Running')
    INSERT INTO @Failures VALUES (N'Open ETL runs', N'At least one Running row', N'0');

IF EXISTS
(
    SELECT 1
    FROM dbo.FactSales AS fs
    LEFT JOIN dbo.DimDate AS dd ON dd.DateKey = fs.DateKey
    LEFT JOIN dbo.DimCustomer AS dc ON dc.CustomerKey = fs.CustomerKey
    LEFT JOIN dbo.DimProduct AS dp ON dp.ProductKey = fs.ProductKey
    WHERE dd.DateKey IS NULL OR dc.CustomerKey IS NULL OR dp.ProductKey IS NULL
)
    INSERT INTO @Failures VALUES (N'Orphan fact rows', N'Found', N'0');

SELECT
    CheckName,
    ActualValue,
    ExpectedValue
FROM @Failures
ORDER BY CheckName;

IF EXISTS (SELECT 1 FROM @Failures)
    THROW 50061, 'RetailBI validation failed. Review the failed checks above.', 1;

PRINT 'RetailBI validation PASSED: all required contract reference checks matched.';
GO
