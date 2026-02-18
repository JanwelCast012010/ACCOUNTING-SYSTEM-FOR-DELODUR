"""
Production Monitoring and Health Check System
DELODUR CORPORATION Accounting System
"""
import psutil
import time
import json
import logging
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request
from models_production import get_session, get_mysql_engine, User, Transaction, Account
from sqlalchemy import text

# Create monitoring blueprint
monitoring_bp = Blueprint('monitoring', __name__)

# Setup monitoring logger
monitor_logger = logging.getLogger('monitoring')
monitor_handler = logging.FileHandler('monitoring.log')
monitor_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s: %(message)s'))
monitor_logger.addHandler(monitor_handler)
monitor_logger.setLevel(logging.INFO)


class SystemMonitor:
    """System monitoring and health checks"""
    
    @staticmethod
    def get_system_stats():
        """Get system resource statistics"""
        try:
            # CPU Usage
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            
            # Memory Usage
            memory = psutil.virtual_memory()
            memory_stats = {
                'total': memory.total,
                'available': memory.available,
                'percent': memory.percent,
                'used': memory.used,
                'free': memory.free
            }
            
            # Disk Usage
            disk = psutil.disk_usage('/')
            disk_stats = {
                'total': disk.total,
                'used': disk.used,
                'free': disk.free,
                'percent': (disk.used / disk.total) * 100
            }
            
            # Network Stats
            network = psutil.net_io_counters()
            network_stats = {
                'bytes_sent': network.bytes_sent,
                'bytes_recv': network.bytes_recv,
                'packets_sent': network.packets_sent,
                'packets_recv': network.packets_recv
            }
            
            return {
                'timestamp': datetime.now().isoformat(),
                'cpu': {
                    'percent': cpu_percent,
                    'count': cpu_count
                },
                'memory': memory_stats,
                'disk': disk_stats,
                'network': network_stats,
                'uptime': time.time() - psutil.boot_time()
            }
        except Exception as e:
            monitor_logger.error(f"Error getting system stats: {e}")
            return {'error': str(e)}
    
    @staticmethod
    def check_database_health():
        """Check database connectivity and performance"""
        try:
            engine = get_mysql_engine()
            session = get_session(engine)
            
            start_time = time.time()
            
            # Test basic connectivity
            result = session.execute(text("SELECT 1")).fetchone()
            
            # Get database stats
            db_stats = session.execute(text("""
                SELECT 
                    COUNT(*) as total_tables,
                    SUM(table_rows) as total_rows,
                    SUM(data_length + index_length) as total_size
                FROM information_schema.tables 
                WHERE table_schema = DATABASE()
            """)).fetchone()
            
            # Get recent activity
            recent_transactions = session.query(Transaction).filter(
                Transaction.created_at >= datetime.now() - timedelta(hours=24)
            ).count()
            
            total_accounts = session.query(Account).count()
            total_users = session.query(User).count()
            
            response_time = time.time() - start_time
            
            session.close()
            
            return {
                'status': 'healthy',
                'response_time_ms': round(response_time * 1000, 2),
                'database_stats': {
                    'total_tables': db_stats[0] if db_stats else 0,
                    'total_rows': db_stats[1] if db_stats else 0,
                    'total_size_bytes': db_stats[2] if db_stats else 0
                },
                'application_stats': {
                    'total_accounts': total_accounts,
                    'total_users': total_users,
                    'recent_transactions_24h': recent_transactions
                }
            }
        except Exception as e:
            monitor_logger.error(f"Database health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e)
            }
    
    @staticmethod
    def check_application_health():
        """Check application-specific health metrics"""
        try:
            # Check critical files
            critical_files = [
                'app_production.py',
                'models_production.py',
                'templates/index.html',
                'static/js/app.js'
            ]
            
            missing_files = []
            for file_path in critical_files:
                if not os.path.exists(file_path):
                    missing_files.append(file_path)
            
            # Check log file sizes
            log_files = {
                'application': 'delodur_accounting.log',
                'security': 'security.log',
                'backup': 'backup.log'
            }
            
            log_stats = {}
            for log_type, log_file in log_files.items():
                if os.path.exists(log_file):
                    stat = os.stat(log_file)
                    log_stats[log_type] = {
                        'size_bytes': stat.st_size,
                        'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
                    }
                else:
                    log_stats[log_type] = {'status': 'missing'}
            
            return {
                'status': 'healthy' if not missing_files else 'warning',
                'missing_files': missing_files,
                'log_files': log_stats,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            monitor_logger.error(f"Application health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e)
            }


# Health Check Endpoints
@monitoring_bp.route('/api/health')
def health_check():
    """Basic health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'DELODUR CORPORATION Accounting System'
    })


@monitoring_bp.route('/api/health/detailed')
def detailed_health_check():
    """Detailed health check with all system metrics"""
    try:
        monitor = SystemMonitor()
        
        # Get all health metrics
        system_stats = monitor.get_system_stats()
        database_health = monitor.check_database_health()
        application_health = monitor.check_application_health()
        
        # Determine overall health status
        overall_status = 'healthy'
        if database_health.get('status') == 'unhealthy':
            overall_status = 'unhealthy'
        elif (application_health.get('status') == 'warning' or 
              system_stats.get('error') or
              system_stats.get('memory', {}).get('percent', 0) > 90 or
              system_stats.get('disk', {}).get('percent', 0) > 90):
            overall_status = 'warning'
        
        return jsonify({
            'overall_status': overall_status,
            'timestamp': datetime.now().isoformat(),
            'system': system_stats,
            'database': database_health,
            'application': application_health
        })
    except Exception as e:
        monitor_logger.error(f"Detailed health check failed: {e}")
        return jsonify({
            'overall_status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500


@monitoring_bp.route('/api/metrics')
def get_metrics():
    """Get system metrics in Prometheus format"""
    try:
        monitor = SystemMonitor()
        system_stats = monitor.get_system_stats()
        database_health = monitor.check_database_health()
        
        # Generate Prometheus-style metrics
        metrics = []
        
        # System metrics
        if 'cpu' in system_stats:
            metrics.append(f"delodur_cpu_usage_percent {system_stats['cpu']['percent']}")
        
        if 'memory' in system_stats:
            metrics.append(f"delodur_memory_usage_percent {system_stats['memory']['percent']}")
            metrics.append(f"delodur_memory_total_bytes {system_stats['memory']['total']}")
            metrics.append(f"delodur_memory_used_bytes {system_stats['memory']['used']}")
        
        if 'disk' in system_stats:
            metrics.append(f"delodur_disk_usage_percent {system_stats['disk']['percent']}")
            metrics.append(f"delodur_disk_total_bytes {system_stats['disk']['total']}")
            metrics.append(f"delodur_disk_used_bytes {system_stats['disk']['used']}")
        
        # Database metrics
        if database_health.get('status') == 'healthy':
            metrics.append("delodur_database_status 1")
            if 'response_time_ms' in database_health:
                metrics.append(f"delodur_database_response_time_ms {database_health['response_time_ms']}")
            
            if 'application_stats' in database_health:
                stats = database_health['application_stats']
                metrics.append(f"delodur_total_accounts {stats.get('total_accounts', 0)}")
                metrics.append(f"delodur_total_users {stats.get('total_users', 0)}")
                metrics.append(f"delodur_recent_transactions_24h {stats.get('recent_transactions_24h', 0)}")
        else:
            metrics.append("delodur_database_status 0")
        
        return '\n'.join(metrics), 200, {'Content-Type': 'text/plain'}
    except Exception as e:
        monitor_logger.error(f"Metrics endpoint failed: {e}")
        return f"# Error generating metrics: {e}", 500, {'Content-Type': 'text/plain'}


@monitoring_bp.route('/api/logs')
def get_logs():
    """Get recent log entries"""
    try:
        log_type = request.args.get('type', 'application')
        lines = int(request.args.get('lines', 100))
        
        log_files = {
            'application': 'delodur_accounting.log',
            'security': 'security.log',
            'backup': 'backup.log',
            'monitoring': 'monitoring.log'
        }
        
        log_file = log_files.get(log_type)
        if not log_file or not os.path.exists(log_file):
            return jsonify({'error': f'Log file not found: {log_type}'}), 404
        
        # Read last N lines
        with open(log_file, 'r') as f:
            log_lines = f.readlines()
        
        recent_lines = log_lines[-lines:] if len(log_lines) > lines else log_lines
        
        return jsonify({
            'log_type': log_type,
            'lines_requested': lines,
            'lines_returned': len(recent_lines),
            'logs': [line.strip() for line in recent_lines]
        })
    except Exception as e:
        monitor_logger.error(f"Error reading logs: {e}")
        return jsonify({'error': str(e)}), 500


# Performance monitoring decorator
def monitor_performance(func):
    """Decorator to monitor function performance"""
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            
            # Log slow operations (> 5 seconds)
            if execution_time > 5:
                monitor_logger.warning(f"Slow operation detected: {func.__name__} took {execution_time:.2f}s")
            
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            monitor_logger.error(f"Operation failed: {func.__name__} after {execution_time:.2f}s - {e}")
            raise
    return wrapper


if __name__ == "__main__":
    # Test monitoring functions
    monitor = SystemMonitor()
    
    print("System Stats:")
    print(json.dumps(monitor.get_system_stats(), indent=2))
    
    print("\nDatabase Health:")
    print(json.dumps(monitor.check_database_health(), indent=2))
    
    print("\nApplication Health:")
    print(json.dumps(monitor.check_application_health(), indent=2))
