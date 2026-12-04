/*
    RetailBI - 01_create_database.sql
    Owner: Zain
    Purpose: Create the RetailBI database if it does not already exist.

    Run in SSMS while connected to the intended SQL Server instance.
    Safe to re-run: this script never drops or overwrites an existing database.
*/
USE [master];
GO

IF DB_ID(N'RetailBI') IS NULL
BEGIN
    CREATE DATABASE [RetailBI];
END;
GO

SELECT
    name AS DatabaseName,
    state_desc AS DatabaseState,
    compatibility_level AS CompatibilityLevel
FROM sys.databases
WHERE name = N'RetailBI';
GO
