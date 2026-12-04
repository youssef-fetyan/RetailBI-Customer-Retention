/*
    RetailBI - 04_populate_dimdate.sql
    Owner: Zain
    Purpose: Populate every calendar date from 2009-01-01 through 2011-12-31.

    Contract: docs/database_contract.md, section 3.
    DayOfWeek is computed independently of language and DATEFIRST:
      Monday = 1, ..., Sunday = 7.
    Safe to re-run: inserts only missing dates; existing dates are not overwritten.
*/
USE [RetailBI];
GO

SET NOCOUNT ON;
GO

IF DB_NAME() <> N'RetailBI'
BEGIN
    THROW 50004, 'This script must be run in the RetailBI database.', 1;
END;
GO

;WITH CalendarDates AS
(
    SELECT CONVERT(DATE, '20090101', 112) AS CalendarDate

    UNION ALL

    SELECT DATEADD(DAY, 1, CalendarDate)
    FROM CalendarDates
    WHERE CalendarDate < CONVERT(DATE, '20111231', 112)
)
INSERT INTO dbo.DimDate
(
    DateKey,
    FullDate,
    [Year],
    [Quarter],
    MonthKey,
    MonthNumber,
    MonthName,
    DayOfMonth,
    DayOfWeek,
    DayOfWeekName,
    IsWeekend,
    IsObserved
)
SELECT
    CONVERT(INT, CONVERT(CHAR(8), c.CalendarDate, 112)) AS DateKey,
    c.CalendarDate AS FullDate,
    YEAR(c.CalendarDate) AS [Year],
    DATEPART(QUARTER, c.CalendarDate) AS [Quarter],
    YEAR(c.CalendarDate) * 100 + MONTH(c.CalendarDate) AS MonthKey,
    MONTH(c.CalendarDate) AS MonthNumber,
    CASE MONTH(c.CalendarDate)
        WHEN 1 THEN N'January'
        WHEN 2 THEN N'February'
        WHEN 3 THEN N'March'
        WHEN 4 THEN N'April'
        WHEN 5 THEN N'May'
        WHEN 6 THEN N'June'
        WHEN 7 THEN N'July'
        WHEN 8 THEN N'August'
        WHEN 9 THEN N'September'
        WHEN 10 THEN N'October'
        WHEN 11 THEN N'November'
        WHEN 12 THEN N'December'
    END AS MonthName,
    DAY(c.CalendarDate) AS DayOfMonth,
    wd.DayOfWeekNumber AS DayOfWeek,
    CASE wd.DayOfWeekNumber
        WHEN 1 THEN N'Monday'
        WHEN 2 THEN N'Tuesday'
        WHEN 3 THEN N'Wednesday'
        WHEN 4 THEN N'Thursday'
        WHEN 5 THEN N'Friday'
        WHEN 6 THEN N'Saturday'
        WHEN 7 THEN N'Sunday'
    END AS DayOfWeekName,
    CONVERT(BIT, CASE WHEN wd.DayOfWeekNumber IN (6, 7) THEN 1 ELSE 0 END) AS IsWeekend,
    CONVERT(BIT, CASE
        WHEN c.CalendarDate >= CONVERT(DATE, '20091201', 112)
         AND c.CalendarDate <= CONVERT(DATE, '20111209', 112)
        THEN 1 ELSE 0
    END) AS IsObserved
FROM CalendarDates AS c
CROSS APPLY
(
    SELECT ((DATEDIFF(DAY, CONVERT(DATE, '19000101', 112), c.CalendarDate) % 7) + 1)
           AS DayOfWeekNumber
) AS wd
WHERE NOT EXISTS
(
    SELECT 1
    FROM dbo.DimDate AS existing
    WHERE existing.FullDate = c.CalendarDate
)
OPTION (MAXRECURSION 0);
GO

/* Diagnostic totals. Expected: 1,095 dates; 739 observed dates. */
SELECT
    COUNT(*) AS TotalDateRows,
    SUM(CONVERT(INT, IsObserved)) AS ObservedDateRows,
    MIN(FullDate) AS FirstDate,
    MAX(FullDate) AS LastDate
FROM dbo.DimDate;
GO

/* Required weekday examples. Expected: 1, 6, 7 respectively. */
SELECT
    FullDate,
    DayOfWeek,
    DayOfWeekName,
    IsWeekend,
    IsObserved
FROM dbo.DimDate
WHERE FullDate IN
(
    CONVERT(DATE, '20100315', 112),
    CONVERT(DATE, '20100320', 112),
    CONVERT(DATE, '20100321', 112)
)
ORDER BY FullDate;
GO

IF (SELECT COUNT(*) FROM dbo.DimDate) <> 1095
    THROW 50041, 'DimDate validation failed: expected 1,095 rows.', 1;

IF (SELECT COUNT(*) FROM dbo.DimDate WHERE IsObserved = 1) <> 739
    THROW 50042, 'DimDate validation failed: expected 739 observed days.', 1;

IF NOT EXISTS
(
    SELECT 1 FROM dbo.DimDate
    WHERE FullDate = CONVERT(DATE, '20100315', 112)
      AND DayOfWeek = 1 AND DayOfWeekName = N'Monday'
)
    THROW 50043, 'DimDate validation failed: 2010-03-15 must be Monday = 1.', 1;

IF NOT EXISTS
(
    SELECT 1 FROM dbo.DimDate
    WHERE FullDate = CONVERT(DATE, '20100321', 112)
      AND DayOfWeek = 7 AND DayOfWeekName = N'Sunday'
)
    THROW 50044, 'DimDate validation failed: 2010-03-21 must be Sunday = 7.', 1;
GO
