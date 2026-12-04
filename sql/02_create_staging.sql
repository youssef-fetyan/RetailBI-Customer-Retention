/*
    RetailBI - 02_create_staging.sql
    Owner: Zain
    Purpose: Create the two raw staging tables and ETL_RunLog.
    Contract: docs/database_contract.md, sections 1 and 8.

    IMPORTANT:
    - Every staging column is NVARCHAR(200) NULL.
    - No keys, constraints, cleaning, or type conversions on staging tables.
    - Package 1 may TRUNCATE these two staging tables before each full load.
    - ETL_RunLog is append-only: each package inserts a Running row and updates
      that same RunID to Succeeded or Failed.
*/
USE [RetailBI];
GO

IF DB_NAME() <> N'RetailBI'
BEGIN
    THROW 50002, 'This script must be run in the RetailBI database.', 1;
END;
GO

IF OBJECT_ID(N'dbo.stg_InvoiceLines', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.stg_InvoiceLines
    (
        Source_Row_ID NVARCHAR(200) NULL,
        Invoice       NVARCHAR(200) NULL,
        StockCode     NVARCHAR(200) NULL,
        Description   NVARCHAR(200) NULL,
        Quantity      NVARCHAR(200) NULL,
        InvoiceDate   NVARCHAR(200) NULL,
        Price         NVARCHAR(200) NULL,
        CustomerID    NVARCHAR(200) NULL,
        Country       NVARCHAR(200) NULL
    );
END;
GO

IF OBJECT_ID(N'dbo.stg_ProductCategory', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.stg_ProductCategory
    (
        StockCode        NVARCHAR(200) NULL,
        Description      NVARCHAR(200) NULL,
        Derived_Category NVARCHAR(200) NULL,
        Matched_Keyword  NVARCHAR(200) NULL
    );
END;
GO

IF OBJECT_ID(N'dbo.ETL_RunLog', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ETL_RunLog
    (
        RunID         INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_ETL_RunLog PRIMARY KEY,
        PackageName   NVARCHAR(100) NULL,
        StartedAt     DATETIME2 NULL,
        EndedAt       DATETIME2 NULL,
        RowsRead      INT NULL,
        RowsInserted  INT NULL,
        RowsRejected  INT NULL,
        Status        NVARCHAR(20) NULL
    );
END;
GO

/* Verify exact staging structure and run-log creation. */
SELECT
    t.name AS TableName,
    c.column_id AS ColumnOrder,
    c.name AS ColumnName,
    TYPE_NAME(c.user_type_id) AS DataType,
    c.max_length AS MaxLengthBytes,
    c.is_nullable AS IsNullable
FROM sys.tables AS t
INNER JOIN sys.columns AS c
    ON c.object_id = t.object_id
WHERE t.name IN
(
    N'stg_InvoiceLines',
    N'stg_ProductCategory',
    N'ETL_RunLog'
)
ORDER BY t.name, c.column_id;
GO
