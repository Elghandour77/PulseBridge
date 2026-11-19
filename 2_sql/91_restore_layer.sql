-- Restore one layer backup as its own database: pulsebridge_simple_bronze, _silver or _gold.
-- sqlcmd variables: $(layer) = Bronze | Silver | Gold, $(backup_dir) = the folder that holds the .bak file.
-- Needs SQL Server 2022 or newer (the backups were made on SQL Server 2022 Express).
USE master;
GO
SET NOCOUNT ON;
DECLARE @layer NVARCHAR(10) = N'$(layer)';
IF @layer NOT IN (N'Bronze', N'Silver', N'Gold') THROW 50051, 'layer must be Bronze, Silver or Gold', 1;
DECLARE @bak NVARCHAR(400) = N'$(backup_dir)\PulseBridge_Simple_' + @layer + N'.bak';
DECLARE @db SYSNAME = N'pulsebridge_simple_' + LOWER(@layer);
DECLARE @data NVARCHAR(400) = CAST(SERVERPROPERTY('InstanceDefaultDataPath') AS NVARCHAR(400)) + @db + N'.mdf';
DECLARE @log NVARCHAR(400) = CAST(SERVERPROPERTY('InstanceDefaultLogPath') AS NVARCHAR(400)) + @db + N'_log.ldf';
DECLARE @files TABLE (LogicalName NVARCHAR(128), PhysicalName NVARCHAR(260), Type CHAR(1), FileGroupName NVARCHAR(128), Size NUMERIC(20,0),
    MaxSize NUMERIC(20,0), FileId BIGINT, CreateLSN NUMERIC(25,0), DropLSN NUMERIC(25,0), UniqueId UNIQUEIDENTIFIER, ReadOnlyLSN NUMERIC(25,0),
    ReadWriteLSN NUMERIC(25,0), BackupSizeInBytes BIGINT, SourceBlockSize INT, FileGroupId INT, LogGroupGUID UNIQUEIDENTIFIER,
    DifferentialBaseLSN NUMERIC(25,0), DifferentialBaseGUID UNIQUEIDENTIFIER, IsReadOnly BIT, IsPresent BIT, TDEThumbprint VARBINARY(32), SnapshotURL NVARCHAR(360));
INSERT @files EXEC (N'RESTORE FILELISTONLY FROM DISK = ''' + @bak + N'''');
DECLARE @data_name NVARCHAR(128) = (SELECT LogicalName FROM @files WHERE Type = 'D'), @log_name NVARCHAR(128) = (SELECT LogicalName FROM @files WHERE Type = 'L');
IF DB_ID(@db) IS NOT NULL EXEC (N'ALTER DATABASE [' + @db + N'] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;');
RESTORE DATABASE @db FROM DISK = @bak WITH REPLACE, CHECKSUM, RECOVERY, MOVE @data_name TO @data, MOVE @log_name TO @log;
EXEC (N'ALTER DATABASE [' + @db + N'] SET MULTI_USER; ALTER DATABASE [' + @db + N'] SET AUTO_CLOSE OFF;');
DECLARE @sql NVARCHAR(MAX) = N'SELECT ''' + @db + N''' AS restored_database, s.name AS layer, COUNT(DISTINCT t.object_id) AS tables, SUM(p.rows) AS total_rows
    FROM [' + @db + N'].sys.tables t JOIN [' + @db + N'].sys.schemas s ON s.schema_id = t.schema_id
    JOIN [' + @db + N'].sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
    WHERE s.name IN (''bronze'', ''silver'', ''gold'') GROUP BY s.name ORDER BY s.name;';
EXEC (@sql);
GO
