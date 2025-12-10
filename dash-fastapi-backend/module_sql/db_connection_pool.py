import time
import queue
import threading
import mysql.connector
from mysql.connector import Error
from typing import Optional, Dict, Any, List
import logging
from dataclasses import dataclass, field

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class PoolConfig:
    """连接池配置类"""
    # 数据库连接必选参数
    host: str
    port: int
    user: str
    password: str
    database: str
    
    # 连接池配置参数
    max_connections: int = 10
    min_idle_connections: int = 2
    max_idle_connections: int = 5
    idle_timeout: int = 300  # 空闲连接超时时间，单位秒
    connect_timeout: int = 10  # 数据库连接超时时间，单位秒
    retry_times: int = 3  # 连接失败重试次数
    blocking: bool = True  # 无可用连接时是否阻塞等待
    wait_timeout: int = 60  # 阻塞等待超时时间，单位秒
    
    # MySQL额外参数
    charset: str = 'utf8mb4'
    autocommit: bool = True
    pool_name: str = field(init=False)
    
    def __post_init__(self):
        self.pool_name = f"db_pool_{self.host}_{self.database}_{id(self)}"


class DBConnectionPool:
    """
    通用数据库连接池类
    核心功能：连接复用、空闲连接管理、并发控制、自动重连
    """
    
    def __init__(self, config: PoolConfig):
        self.config = config
        self._connection_queue: queue.Queue = queue.Queue(maxsize=config.max_connections)
        self._lock = threading.Lock()
        self._closed = False
        self._total_connections = 0
        
        # 初始化最小空闲连接
        self._init_min_idle_connections()
        
        # 启动空闲连接清理线程
        self._cleanup_thread = threading.Thread(target=self._idle_connection_cleanup, daemon=True)
        self._cleanup_thread.start()
        
        logger.info(f"数据库连接池 {self.config.pool_name} 初始化完成，最大连接数: {self.config.max_connections}")

    def _init_min_idle_connections(self):
        """初始化最小空闲连接"""
        for _ in range(self.config.min_idle_connections):
            try:
                conn = self._create_connection()
                if conn:
                    self._connection_queue.put((conn, time.time()))
            except Exception as e:
                logger.error(f"初始化最小空闲连接失败: {str(e)}")

    def _create_connection(self) -> Optional[Any]:
        """创建新数据库连接（钩子方法，可重写扩展其他数据库）"""
        for attempt in range(self.config.retry_times):
            try:
                conn = mysql.connector.connect(
                    host=self.config.host,
                    port=self.config.port,
                    user=self.config.user,
                    password=self.config.password,
                    database=self.config.database,
                    charset=self.config.charset,
                    autocommit=self.config.autocommit,
                    connection_timeout=self.config.connect_timeout
                )
                
                with self._lock:
                    self._total_connections += 1
                
                logger.debug(f"成功创建数据库连接，当前总连接数: {self._total_connections}")
                return conn
            except Error as e:
                logger.error(f"创建数据库连接失败 (尝试 {attempt + 1}/{self.config.retry_times}): {str(e)}")
                if attempt < self.config.retry_times - 1:
                    time.sleep(1)
        
        logger.error(f"达到最大重试次数，无法创建数据库连接")
        return None

    def _validate_connection(self, conn: Any) -> bool:
        """校验连接有效性（钩子方法，可重写自定义校验逻辑）"""
        try:
            if conn.is_connected():
                # 通过执行简单SQL验证连接可用性
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                cursor.close()
                return True
        except Error as e:
            logger.warning(f"连接无效: {str(e)}")
        
        return False

    def get_connection(self) -> Optional[Any]:
        """
        获取数据库连接
        :return: 数据库连接对象，无可用连接时返回None
        """
        if self._closed:
            raise RuntimeError("连接池已关闭，无法获取连接")

        while True:
            try:
                # 尝试从连接池获取空闲连接
                if not self._connection_queue.empty():
                    conn, create_time = self._connection_queue.get(block=False)
                    
                    # 检查连接是否超时
                    if time.time() - create_time > self.config.idle_timeout:
                        logger.info("连接已超时，关闭旧连接")
                        self._close_connection(conn)
                        continue
                    
                    # 校验连接有效性
                    if not self._validate_connection(conn):
                        logger.info("连接无效，创建新连接替换")
                        self._close_connection(conn)
                        new_conn = self._create_connection()
                        if new_conn:
                            return new_conn
                        continue
                    
                    logger.debug("从连接池获取到有效连接")
                    return conn
                
                # 连接池为空，尝试创建新连接
                with self._lock:
                    if self._total_connections < self.config.max_connections:
                        new_conn = self._create_connection()
                        if new_conn:
                            return new_conn
                
                # 达到最大连接数，根据配置决定是否阻塞等待
                if not self.config.blocking:
                    logger.warning("连接池已达最大连接数，且配置为非阻塞模式，返回None")
                    return None
                
                # 阻塞等待可用连接
                try:
                    conn, create_time = self._connection_queue.get(
                        block=True, timeout=self.config.wait_timeout
                    )
                    
                    # 检查连接有效性
                    if time.time() - create_time <= self.config.idle_timeout and self._validate_connection(conn):
                        logger.debug("通过阻塞等待获取到有效连接")
                        return conn
                    else:
                        self._close_connection(conn)
                except queue.Empty:
                    logger.warning("等待连接超时，无可用连接")
                    return None
                    
            except Exception as e:
                logger.error(f"获取连接时发生错误: {str(e)}")
                return None

    def release_connection(self, conn: Any):
        """
        归还连接到连接池
        :param conn: 要归还的数据库连接对象
        """
        if self._closed:
            self._close_connection(conn)
            return
            
        try:
            if self._validate_connection(conn):
                # 检查空闲连接数是否超过最大值
                if self._connection_queue.qsize() < self.config.max_idle_connections:
                    self._connection_queue.put((conn, time.time()))
                    logger.debug("连接已归还到连接池")
                else:
                    logger.info("空闲连接数已达最大值，直接关闭连接")
                    self._close_connection(conn)
            else:
                logger.warning("归还的连接无效，直接关闭")
                self._close_connection(conn)
        except Exception as e:
            logger.error(f"归还连接时发生错误: {str(e)}")
            try:
                self._close_connection(conn)
            except:
                pass

    def _close_connection(self, conn: Any):
        """关闭单个数据库连接"""
        try:
            if conn.is_connected():
                conn.close()
                logger.debug("数据库连接已关闭")
        except Error as e:
            logger.error(f"关闭连接时发生错误: {str(e)}")
        finally:
            with self._lock:
                self._total_connections -= 1

    def _idle_connection_cleanup(self):
        """定期清理超时的空闲连接"""
        while not self._closed:
            time.sleep(60)  # 每分钟检查一次
            
            try:
                # 临时存储仍有效的连接
                valid_connections = []
                
                # 遍历所有空闲连接
                while not self._connection_queue.empty():
                    conn, create_time = self._connection_queue.get(block=False)
                    
                    # 检查连接是否超时
                    if time.time() - create_time > self.config.idle_timeout:
                        logger.info("清理超时空闲连接")
                        self._close_connection(conn)
                    else:
                        valid_connections.append((conn, create_time))
                
                # 将有效的连接放回队列
                for item in valid_connections:
                    self._connection_queue.put(item)
                    
                # 确保最小空闲连接数
                while self._connection_queue.qsize() < self.config.min_idle_connections:
                    if self._total_connections < self.config.max_connections:
                        conn = self._create_connection()
                        if conn:
                            self._connection_queue.put((conn, time.time()))
                    else:
                        break
                        
            except Exception as e:
                logger.error(f"清理空闲连接时发生错误: {str(e)}")

    def get_pool_status(self) -> Dict[str, Any]:
        """
        获取连接池状态
        :return: 包含连接池状态信息的字典
        """
        with self._lock:
            return {
                'pool_name': self.config.pool_name,
                'total_connections': self._total_connections,
                'idle_connections': self._connection_queue.qsize(),
                'max_connections': self.config.max_connections,
                'min_idle_connections': self.config.min_idle_connections,
                'max_idle_connections': self.config.max_idle_connections,
                'closed': self._closed
            }

    def close(self):
        """关闭连接池，释放所有连接"""
        if self._closed:
            return
            
        self._closed = True
        logger.info(f"正在关闭连接池 {self.config.pool_name}")
        
        # 关闭所有空闲连接
        while not self._connection_queue.empty():
            conn, _ = self._connection_queue.get(block=False)
            self._close_connection(conn)
            
        logger.info(f"连接池 {self.config.pool_name} 已关闭，所有连接已释放")

    def __del__(self):
        """析构函数，确保连接池被关闭"""
        self.close()


# 全局连接池实例
_global_pool: Optional[DBConnectionPool] = None
_global_pool_lock = threading.Lock()


def init_global_pool(config: PoolConfig):
    """初始化全局连接池"""
    global _global_pool
    with _global_pool_lock:
        if _global_pool is None or _global_pool._closed:
            _global_pool = DBConnectionPool(config)
    return _global_pool


def get_global_connection() -> Optional[Any]:
    """从全局连接池获取连接"""
    if _global_pool is None or _global_pool._closed:
        raise RuntimeError("全局连接池未初始化，请先调用init_global_pool")
    return _global_pool.get_connection()


def release_global_connection(conn: Any):
    """归还连接到全局连接池"""
    if _global_pool is not None and not _global_pool._closed:
        _global_pool.release_connection(conn)


def close_global_pool():
    """关闭全局连接池"""
    global _global_pool
    if _global_pool is not None:
        _global_pool.close()
        _global_pool = None


def get_pool_status() -> Dict[str, Any]:
    """获取全局连接池状态信息"""
    if _global_pool is None or _global_pool._closed:
        return {
            "status": "uninitialized",
            "pool_name": None,
            "max_connections": 0,
            "available_connections": 0,
            "total_connections": 0,
            "closed": True
        }
    
    return {
        "status": "running",
        "pool_name": _global_pool.config.pool_name,
        "max_connections": _global_pool.config.max_connections,
        "available_connections": _global_pool._connection_queue.qsize(),
        "total_connections": _global_pool._total_connections,
        "closed": _global_pool._closed
    }