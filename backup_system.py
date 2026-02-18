"""
Automated Backup System for DELODUR CORPORATION Accounting System
Production-grade backup and recovery solution
"""
import os
import sys
import gzip
import shutil
import logging
from datetime import datetime, timedelta
from pathlib import Path
import subprocess
import json
import schedule
import time
from config import get_config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler('backup.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class BackupManager:
    """Comprehensive backup management system"""
    
    def __init__(self, config=None):
        self.config = config or get_config('production')
        self.backup_path = Path(self.config.BACKUP_PATH)
        self.backup_path.mkdir(exist_ok=True)
        
        # Create subdirectories
        (self.backup_path / 'database').mkdir(exist_ok=True)
        (self.backup_path / 'files').mkdir(exist_ok=True)
        (self.backup_path / 'logs').mkdir(exist_ok=True)
    
    def create_database_backup(self):
        """Create MySQL database backup"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"delodur_db_{timestamp}.sql"
            backup_filepath = self.backup_path / 'database' / backup_filename
            
            # MySQL dump command
            cmd = [
                'mysqldump',
                f'--host={self.config.DB_HOST}',
                f'--port={self.config.DB_PORT}',
                f'--user={self.config.DB_USER}',
                f'--password={self.config.DB_PASSWORD}',
                '--single-transaction',
                '--routines',
                '--triggers',
                '--events',
                '--add-drop-database',
                '--create-options',
                '--disable-keys',
                '--extended-insert',
                '--quick',
                '--lock-tables=false',
                self.config.DB_NAME
            ]
            
            logger.info(f"Creating database backup: {backup_filename}")
            
            with open(backup_filepath, 'w') as backup_file:
                result = subprocess.run(cmd, stdout=backup_file, stderr=subprocess.PIPE, text=True)
            
            if result.returncode != 0:
                raise Exception(f"MySQL dump failed: {result.stderr}")
            
            # Compress the backup
            compressed_filepath = f"{backup_filepath}.gz"
            with open(backup_filepath, 'rb') as f_in:
                with gzip.open(compressed_filepath, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # Remove uncompressed file
            backup_filepath.unlink()
            
            # Create backup metadata
            metadata = {
                'timestamp': timestamp,
                'type': 'database',
                'filename': f"{backup_filename}.gz",
                'size': os.path.getsize(compressed_filepath),
                'database': self.config.DB_NAME,
                'created_at': datetime.now().isoformat()
            }
            
            metadata_file = self.backup_path / 'database' / f"delodur_db_{timestamp}.json"
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Database backup completed: {compressed_filepath}")
            return compressed_filepath
            
        except Exception as e:
            logger.error(f"Database backup failed: {e}")
            raise
    
    def create_files_backup(self):
        """Create backup of application files"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"delodur_files_{timestamp}.tar.gz"
            backup_filepath = self.backup_path / 'files' / backup_filename
            
            logger.info(f"Creating files backup: {backup_filename}")
            
            # Files and directories to backup
            backup_items = [
                'uploads',
                'static',
                'templates',
                '*.py',
                '*.sql',
                '*.txt',
                '*.yml',
                '*.yaml',
                '*.conf',
                'Dockerfile*'
            ]
            
            # Create tar.gz archive
            cmd = ['tar', '-czf', str(backup_filepath)] + backup_items
            result = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
            
            if result.returncode != 0:
                raise Exception(f"Files backup failed: {result.stderr}")
            
            # Create backup metadata
            metadata = {
                'timestamp': timestamp,
                'type': 'files',
                'filename': backup_filename,
                'size': os.path.getsize(backup_filepath),
                'items': backup_items,
                'created_at': datetime.now().isoformat()
            }
            
            metadata_file = self.backup_path / 'files' / f"delodur_files_{timestamp}.json"
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Files backup completed: {backup_filepath}")
            return backup_filepath
            
        except Exception as e:
            logger.error(f"Files backup failed: {e}")
            raise
    
    def create_logs_backup(self):
        """Create backup of log files"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"delodur_logs_{timestamp}.tar.gz"
            backup_filepath = self.backup_path / 'logs' / backup_filename
            
            logger.info(f"Creating logs backup: {backup_filename}")
            
            # Log files to backup
            log_files = [
                'delodur_accounting.log',
                'security.log',
                'backup.log',
                'error.log'
            ]
            
            # Filter existing log files
            existing_logs = [f for f in log_files if os.path.exists(f)]
            
            if not existing_logs:
                logger.info("No log files found to backup")
                return None
            
            # Create tar.gz archive
            cmd = ['tar', '-czf', str(backup_filepath)] + existing_logs
            result = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
            
            if result.returncode != 0:
                raise Exception(f"Logs backup failed: {result.stderr}")
            
            # Create backup metadata
            metadata = {
                'timestamp': timestamp,
                'type': 'logs',
                'filename': backup_filename,
                'size': os.path.getsize(backup_filepath),
                'files': existing_logs,
                'created_at': datetime.now().isoformat()
            }
            
            metadata_file = self.backup_path / 'logs' / f"delodur_logs_{timestamp}.json"
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Logs backup completed: {backup_filepath}")
            return backup_filepath
            
        except Exception as e:
            logger.error(f"Logs backup failed: {e}")
            raise
    
    def create_full_backup(self):
        """Create complete system backup"""
        try:
            logger.info("Starting full system backup")
            
            backups = {}
            
            # Database backup
            try:
                backups['database'] = self.create_database_backup()
            except Exception as e:
                logger.error(f"Database backup failed: {e}")
                backups['database'] = None
            
            # Files backup
            try:
                backups['files'] = self.create_files_backup()
            except Exception as e:
                logger.error(f"Files backup failed: {e}")
                backups['files'] = None
            
            # Logs backup
            try:
                backups['logs'] = self.create_logs_backup()
            except Exception as e:
                logger.error(f"Logs backup failed: {e}")
                backups['logs'] = None
            
            # Create full backup summary
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            summary = {
                'timestamp': timestamp,
                'type': 'full_backup',
                'backups': backups,
                'created_at': datetime.now().isoformat(),
                'success': any(backups.values())
            }
            
            summary_file = self.backup_path / f"full_backup_{timestamp}.json"
            with open(summary_file, 'w') as f:
                json.dump(summary, f, indent=2)
            
            if summary['success']:
                logger.info("Full system backup completed successfully")
            else:
                logger.error("Full system backup failed - no backups created")
            
            return summary
            
        except Exception as e:
            logger.error(f"Full backup failed: {e}")
            raise
    
    def cleanup_old_backups(self):
        """Remove old backups based on retention policy"""
        try:
            cutoff_date = datetime.now() - timedelta(days=self.config.BACKUP_RETENTION_DAYS)
            logger.info(f"Cleaning up backups older than {cutoff_date}")
            
            removed_count = 0
            
            for backup_type in ['database', 'files', 'logs']:
                backup_dir = self.backup_path / backup_type
                
                if not backup_dir.exists():
                    continue
                
                for file_path in backup_dir.iterdir():
                    if file_path.is_file():
                        file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                        
                        if file_time < cutoff_date:
                            logger.info(f"Removing old backup: {file_path}")
                            file_path.unlink()
                            removed_count += 1
            
            logger.info(f"Cleanup completed. Removed {removed_count} old backup files")
            
        except Exception as e:
            logger.error(f"Backup cleanup failed: {e}")
    
    def restore_database(self, backup_file):
        """Restore database from backup"""
        try:
            logger.info(f"Restoring database from: {backup_file}")
            
            # Decompress if needed
            if backup_file.endswith('.gz'):
                with gzip.open(backup_file, 'rt') as f:
                    sql_content = f.read()
            else:
                with open(backup_file, 'r') as f:
                    sql_content = f.read()
            
            # MySQL restore command
            cmd = [
                'mysql',
                f'--host={self.config.DB_HOST}',
                f'--port={self.config.DB_PORT}',
                f'--user={self.config.DB_USER}',
                f'--password={self.config.DB_PASSWORD}',
                self.config.DB_NAME
            ]
            
            result = subprocess.run(cmd, input=sql_content, text=True, stderr=subprocess.PIPE)
            
            if result.returncode != 0:
                raise Exception(f"Database restore failed: {result.stderr}")
            
            logger.info("Database restore completed successfully")
            
        except Exception as e:
            logger.error(f"Database restore failed: {e}")
            raise
    
    def list_backups(self):
        """List all available backups"""
        backups = []
        
        for backup_type in ['database', 'files', 'logs']:
            backup_dir = self.backup_path / backup_type
            
            if not backup_dir.exists():
                continue
            
            for metadata_file in backup_dir.glob('*.json'):
                try:
                    with open(metadata_file, 'r') as f:
                        metadata = json.load(f)
                        metadata['backup_type'] = backup_type
                        backups.append(metadata)
                except Exception as e:
                    logger.error(f"Error reading backup metadata {metadata_file}: {e}")
        
        # Sort by creation date (newest first)
        backups.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return backups
    
    def get_backup_status(self):
        """Get backup system status"""
        try:
            backups = self.list_backups()
            
            status = {
                'backup_enabled': self.config.BACKUP_ENABLED,
                'backup_path': str(self.backup_path),
                'retention_days': self.config.BACKUP_RETENTION_DAYS,
                'total_backups': len(backups),
                'last_backup': backups[0] if backups else None,
                'disk_usage': self._get_disk_usage(),
                'schedule': self.config.BACKUP_SCHEDULE
            }
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting backup status: {e}")
            return {'error': str(e)}
    
    def _get_disk_usage(self):
        """Get disk usage for backup directory"""
        try:
            total_size = 0
            for dirpath, dirnames, filenames in os.walk(self.backup_path):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    total_size += os.path.getsize(filepath)
            
            return {
                'total_size_bytes': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'total_size_gb': round(total_size / (1024 * 1024 * 1024), 2)
            }
        except Exception as e:
            logger.error(f"Error calculating disk usage: {e}")
            return {'error': str(e)}


def scheduled_backup():
    """Function to run scheduled backups"""
    try:
        backup_manager = BackupManager()
        backup_manager.create_full_backup()
        backup_manager.cleanup_old_backups()
    except Exception as e:
        logger.error(f"Scheduled backup failed: {e}")


def main():
    """Main backup scheduler"""
    config = get_config()
    
    if not config.BACKUP_ENABLED:
        logger.info("Backup system is disabled")
        return
    
    backup_manager = BackupManager(config)
    
    # Schedule backups based on configuration
    if config.BACKUP_SCHEDULE == 'daily':
        schedule.every().day.at("02:00").do(scheduled_backup)
        logger.info("Scheduled daily backups at 2:00 AM")
    elif config.BACKUP_SCHEDULE == 'weekly':
        schedule.every().sunday.at("02:00").do(scheduled_backup)
        logger.info("Scheduled weekly backups on Sunday at 2:00 AM")
    elif config.BACKUP_SCHEDULE == 'hourly':
        schedule.every().hour.do(scheduled_backup)
        logger.info("Scheduled hourly backups")
    
    logger.info("Backup scheduler started")
    
    # Run initial backup
    try:
        logger.info("Running initial backup")
        backup_manager.create_full_backup()
    except Exception as e:
        logger.error(f"Initial backup failed: {e}")
    
    # Keep the scheduler running
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute


if __name__ == "__main__":
    if len(sys.argv) > 1:
        command = sys.argv[1]
        backup_manager = BackupManager()
        
        if command == 'backup':
            backup_manager.create_full_backup()
        elif command == 'cleanup':
            backup_manager.cleanup_old_backups()
        elif command == 'list':
            backups = backup_manager.list_backups()
            print(json.dumps(backups, indent=2))
        elif command == 'status':
            status = backup_manager.get_backup_status()
            print(json.dumps(status, indent=2))
        elif command == 'restore' and len(sys.argv) > 2:
            backup_file = sys.argv[2]
            backup_manager.restore_database(backup_file)
        else:
            print("Usage: python backup_system.py [backup|cleanup|list|status|restore <file>]")
    else:
        main()
