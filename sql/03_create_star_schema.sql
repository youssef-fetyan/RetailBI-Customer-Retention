/*
    RetailBI - 03_create_star_schema.sql
    Owner: Zain
    Purpose: Create the agreed star-schema tables, keys, indexes, audit table,
             current-version control row, and the Unknown customer member.

    Source of truth: docs/database_contract.md, sections 3-8 and 11.
    This is create-only: it does not drop or overwrite existing objects.

    IMPORTANT:
    - Run after 01_create_database.sql and 02_create_staging.sql.
    - Run before 04_populate_dimdate.sql and before SSIS Package 2.
    - Package 2 clears the star schema with DELETE in the exact reverse-FK
      order specified in the contract. Never TRUNCATE these warehouse tables.
*/
USE [RetailBI];
GO

SET NOCOUNT ON;
GO

IF DB_NAME() <> N'RetailBI'
BEGIN
    THROW 50003, 'This script must be run in the RetailBI database.', 1;
END;
GO

/* 1. DimDate: its 1,095 rows are inserted by 04_populate_dimdate.sql. */
IF OBJECT_ID(N'dbo.DimDate', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.DimDate
    (
        DateKey         INT           NOT NULL,
        FullDate        DATE          NOT NULL,
        [Year]          INT           NOT NULL,
        [Quarter]       INT           NOT NULL,
        MonthKey        INT           NOT NULL,
        MonthNumber     INT           NOT NULL,
        MonthName       NVARCHAR(10)  NOT NULL,
        DayOfMonth      INT           NOT NULL,
        DayOfWeek       INT           NOT NULL,
        DayOfWeekName   NVARCHAR(10)  NOT NULL,
        IsWeekend       BIT           NOT NULL,
        IsObserved      BIT           NOT NULL,
        CONSTRAINT PK_DimDate PRIMARY KEY CLUSTERED (DateKey),
        CONSTRAINT UQ_DimDate_FullDate UNIQUE (FullDate)
    );
END;
GO

/* 2. DimProduct: loaded by SSIS Package 2. */
IF OBJECT_ID(N'dbo.DimProduct', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.DimProduct
    (
        ProductKey  INT IDENTITY(1,1) NOT NULL,
        StockCode   NVARCHAR(20)      NOT NULL,
        Description NVARCHAR(100)     NULL,
        Category    NVARCHAR(50)      NULL,
        CONSTRAINT PK_DimProduct PRIMARY KEY CLUSTERED (ProductKey),
        CONSTRAINT UQ_DimProduct_StockCode UNIQUE (StockCode)
    );
END;
GO

/* 3. DimCustomer: key/ID loaded by SSIS; customer attributes by the procedure. */
IF OBJECT_ID(N'dbo.DimCustomer', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.DimCustomer
    (
        CustomerKey                  INT            NOT NULL,
        CustomerID                   INT            NULL,
        Country                      NVARCHAR(50)   NULL,
        FirstPurchaseDate            DATE           NULL,
        FirstPurchaseDateTime        DATETIME       NULL,
        CohortMonthKey               INT            NULL,
        FirstPurchaseCategory        NVARCHAR(50)   NULL,
        FirstBasketValue             DECIMAL(18,2)  NULL,
        FirstBasketLineCount         INT            NULL,
        FirstBasketDistinctProducts  INT            NULL,
        FirstBasketQuantity          INT            NULL,
        FirstBasketCategoryCount     INT            NULL,
        FirstBasketTopCategoryShare  DECIMAL(9,4)   NULL,
        SecondPurchaseDate           DATE           NULL,
        DaysToSecondPurchase         INT            NULL,
        LastPurchaseDate             DATE           NULL,
        PurchaseDayCount             INT            NULL,
        DaysObserved                 INT            NULL,
        HasComplete90DayWindow       BIT            NULL,
        IsLifetimeRepeat             BIT            NULL,
        IsRepeat90Day                BIT            NULL,
        CONSTRAINT PK_DimCustomer PRIMARY KEY CLUSTERED (CustomerKey),
        CONSTRAINT UQ_DimCustomer_CustomerID UNIQUE (CustomerID)
    );
END;
GO

/* Keep exactly one special Unknown member; all its other attributes remain NULL. */
IF NOT EXISTS
(
    SELECT 1
    FROM dbo.DimCustomer
    WHERE CustomerKey = -1
)
BEGIN
    INSERT INTO dbo.DimCustomer (CustomerKey, CustomerID, Country)
    VALUES (-1, NULL, N'Unknown');
END;
GO

/* 4. FactSales: one row per valid merchandise line. */
IF OBJECT_ID(N'dbo.FactSales', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.FactSales
    (
        Source_Row_ID   INT             NOT NULL,
        DateKey         INT             NOT NULL,
        CustomerKey     INT             NOT NULL,
        ProductKey      INT             NOT NULL,
        InvoiceNo       NVARCHAR(20)    NULL,
        InvoiceDateTime DATETIME        NULL,
        Quantity        INT             NULL,
        UnitPrice       DECIMAL(18,3)   NULL,
        LineAmount      DECIMAL(18,2)   NULL,
        DuplicateSeqNo  INT             NULL,
        Country         NVARCHAR(50)    NULL,
        CONSTRAINT PK_FactSales PRIMARY KEY CLUSTERED (Source_Row_ID),
        CONSTRAINT FK_FactSales_DimDate FOREIGN KEY (DateKey)
            REFERENCES dbo.DimDate (DateKey),
        CONSTRAINT FK_FactSales_DimCustomer FOREIGN KEY (CustomerKey)
            REFERENCES dbo.DimCustomer (CustomerKey),
        CONSTRAINT FK_FactSales_DimProduct FOREIGN KEY (ProductKey)
            REFERENCES dbo.DimProduct (ProductKey)
    );
END;
GO

/* Required nonclustered indexes on the three fact foreign keys. */
IF NOT EXISTS
(
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.FactSales')
      AND name = N'IX_FactSales_DateKey'
)
    CREATE NONCLUSTERED INDEX IX_FactSales_DateKey
        ON dbo.FactSales (DateKey);
GO

IF NOT EXISTS
(
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.FactSales')
      AND name = N'IX_FactSales_CustomerKey'
)
    CREATE NONCLUSTERED INDEX IX_FactSales_CustomerKey
        ON dbo.FactSales (CustomerKey);
GO

IF NOT EXISTS
(
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.FactSales')
      AND name = N'IX_FactSales_ProductKey'
)
    CREATE NONCLUSTERED INDEX IX_FactSales_ProductKey
        ON dbo.FactSales (ProductKey);
GO

/* 5. Audit table: preserve original staged values and exactly one reason code. */
IF OBJECT_ID(N'dbo.Audit_RejectedRows', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Audit_RejectedRows
    (
        Source_Row_ID INT            NOT NULL,
        Invoice       NVARCHAR(200)  NULL,
        StockCode     NVARCHAR(200)  NULL,
        Description   NVARCHAR(200)  NULL,
        Quantity      NVARCHAR(200)  NULL,
        InvoiceDate   NVARCHAR(200)  NULL,
        Price         NVARCHAR(200)  NULL,
        CustomerID    NVARCHAR(200)  NULL,
        Country       NVARCHAR(200)  NULL,
        ReasonCode    VARCHAR(20)    NOT NULL,
        PackageName   NVARCHAR(100)  NOT NULL,
        RunID         INT            NOT NULL,
        LoadedAt      DATETIME2      NOT NULL,
        CONSTRAINT PK_Audit_RejectedRows PRIMARY KEY CLUSTERED (Source_Row_ID),
        CONSTRAINT CK_Audit_RejectedRows_ReasonCode CHECK
        (
            ReasonCode IN
            (
                'CXL',
                'CONVERT_ERROR',
                'QTY_NONPOS',
                'PRICE_NONPOS',
                'NON_MERCH',
                'NO_CATEGORY'
            )
        )
    );
END;
GO

/* 6. ETL_CurrentVersion: exactly one current-version row is maintained by Package 2.
      Seed a placeholder so Package 2 can UPDATE the existing row on the first run.
      Package 2 must UPDATE this row, not INSERT another row. */
IF OBJECT_ID(N'dbo.ETL_CurrentVersion', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ETL_CurrentVersion
    (
        VersionStamp NVARCHAR(50) NOT NULL,
        RunID        INT          NOT NULL,
        SetAt        DATETIME2    NOT NULL
    );
END;
GO

IF NOT EXISTS (SELECT 1 FROM dbo.ETL_CurrentVersion)
BEGIN
    INSERT INTO dbo.ETL_CurrentVersion (VersionStamp, RunID, SetAt)
    VALUES (N'NOT_LOADED', 0, SYSDATETIME());
END;
GO

/* Final object and Unknown-member checks. */
SELECT
    s.name AS SchemaName,
    t.name AS TableName
FROM sys.tables AS t
INNER JOIN sys.schemas AS s ON s.schema_id = t.schema_id
WHERE s.name = N'dbo'
  AND t.name IN
  (
      N'DimDate', N'DimProduct', N'DimCustomer', N'FactSales',
      N'Audit_RejectedRows', N'ETL_CurrentVersion'
  )
ORDER BY t.name;
GO

SELECT CustomerKey, CustomerID, Country
FROM dbo.DimCustomer
WHERE CustomerKey = -1;
GO

SELECT VersionStamp, RunID, SetAt
FROM dbo.ETL_CurrentVersion;
GO
