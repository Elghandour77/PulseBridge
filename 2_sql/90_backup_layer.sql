-- Backup of the database at the end of one layer: PulseBridge_Simple_Bronze.bak, _Silver.bak, _Gold.bak.
-- sqlcmd variables: $(layer) = Bronze | Silver | Gold, $(backup_dir) = a folder the SQL Server service can write to.
USE master;
GO
SET NOCOUNT ON;
DECLARE @layer NVARCHAR(10) = N'$(layer)';
IF @layer NOT IN (N'Bronze', N'Silver', N'Gold') THROW 50050, 'layer must be Bronze, Silver or Gold', 1;
DECLARE @file NVARCHAR(400) = N'$(backup_dir)\PulseBridge_Simple_' + @layer + N'.bak';
DECLARE @name NVARCHAR(128) = N'PulseBridge Simple ' + @layer;
EXEC (N'USE pulsebridge_simple; CHECKPOINT; DBCC SHRINKFILE (2, 16) WITH NO_INFOMSGS;');   -- keep the restored copy small
BACKUP DATABASE pulsebridge_simple TO DISK = @file WITH COPY_ONLY, INIT, FORMAT, CHECKSUM, NAME = @name, STATS = 50;
RESTORE VERIFYONLY FROM DISK = @file WITH CHECKSUM;
SELECT @file AS backup_file, CAST(backup_size / 1048576.0 AS DECIMAL(8,1)) AS size_mb, backup_finish_date
FROM msdb.dbo.backupset WHERE database_name = 'pulsebridge_simple' AND name = @name AND backup_finish_date >= DATEADD(MINUTE, -5, GETDATE());
GO
