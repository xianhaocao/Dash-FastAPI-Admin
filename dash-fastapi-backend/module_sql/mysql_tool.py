import contextlib
from typing import Optional, List, Dict, Any, Tuple
import logging
from mysql.connector import Error
from .db_connection_pool import PoolConfig, DBConnectionPool, init_global_pool, get_global_connection, release_global_connection

logger = logging.getLogger(__name__)


class MySQLTool:
    """
    MySQL数据库工具类，基于连接池实现
    提供常用的数据库操作接口
    """
    
    def __init__(self, pool: Optional[DBConnectionPool] = None):
        """
        初始化MySQL工具
        :param pool: 连接池实例，若为None则使用全局连接池
        """
        self.pool = pool

    def _get_connection(self):
        """获取数据库连接"""
        if self.pool:
            return self.pool.get_connection()
        else:
            return get_global_connection()

    def _release_connection(self, conn):
        """归还数据库连接"""
        if self.pool:
            self.pool.release_connection(conn)
        else:
            release_global_connection(conn)

    @contextlib.contextmanager
    def get_cursor(self, dictionary: bool = False):
        """
        获取数据库游标上下文管理器
        :param dictionary: 是否返回字典格式的结果
        :return: 游标上下文
        """
        conn = None
        cursor = None
        try:
            conn = self._get_connection()
            if not conn:
                raise RuntimeError("无法获取数据库连接")
                
            cursor = conn.cursor(dictionary=dictionary)
            yield cursor
            conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"数据库操作失败: {str(e)}")
            raise
        finally:
            if cursor:
                try:
                    cursor.close()
                except Exception as e:
                    logger.error(f"关闭游标失败: {str(e)}")
            if conn:
                self._release_connection(conn)

    def execute(self, sql: str, params: Optional[Tuple[Any, ...]] = None) -> int:
        """
        执行SQL语句（INSERT/UPDATE/DELETE）
        :param sql: SQL语句
        :param params: SQL参数
        :return: 受影响的行数
        """
        with self.get_cursor() as cursor:
            cursor.execute(sql, params or ())
            logger.debug(f"执行SQL成功，受影响行数: {cursor.rowcount}")
            return cursor.rowcount

    def query_one(self, sql: str, params: Optional[Tuple[Any, ...]] = None, dictionary: bool = False) -> Optional[Any]:
        """
        查询单条记录
        :param sql: SQL查询语句
        :param params: SQL参数
        :param dictionary: 是否返回字典格式
        :return: 查询结果，无结果时返回None
        """
        with self.get_cursor(dictionary=dictionary) as cursor:
            cursor.execute(sql, params or ())
            result = cursor.fetchone()
            logger.debug(f"查询单条记录成功，结果: {result}")
            return result

    def query_all(self, sql: str, params: Optional[Tuple[Any, ...]] = None, dictionary: bool = False) -> List[Any]:
        """
        查询多条记录
        :param sql: SQL查询语句
        :param params: SQL参数
        :param dictionary: 是否返回字典格式
        :return: 查询结果列表
        """
        with self.get_cursor(dictionary=dictionary) as cursor:
            cursor.execute(sql, params or ())
            results = cursor.fetchall()
            logger.debug(f"查询多条记录成功，共 {len(results)} 条结果")
            return results

    def query_page(self, sql: str, params: Optional[Tuple[Any, ...]] = None, 
                  page: int = 1, page_size: int = 10, dictionary: bool = False) -> Dict[str, Any]:
        """
        分页查询
        :param sql: SQL查询语句
        :param params: SQL参数
        :param page: 页码
        :param page_size: 每页大小
        :param dictionary: 是否返回字典格式
        :return: 包含分页信息和结果的字典
        """
        # 计算总记录数
        count_sql = f"SELECT COUNT(*) FROM ({sql}) AS count_table"
        total = self.query_one(count_sql, params)[0]
        
        # 计算分页偏移
        offset = (page - 1) * page_size
        page_sql = f"{sql} LIMIT %s OFFSET %s"
        
        # 查询当前页数据
        page_params = (params or ()) + (page_size, offset)
        data = self.query_all(page_sql, page_params, dictionary)
        
        return {
            'total': total,
            'page': page,
            'page_size': page_size,
            'pages': (total + page_size - 1) // page_size,
            'data': data
        }

    def insert_batch(self, sql: str, params_list: List[Tuple[Any, ...]]) -> int:
        """
        批量插入
        :param sql: INSERT语句
        :param params_list: 参数列表
        :return: 受影响的总行数
        """
        with self.get_cursor() as cursor:
            cursor.executemany(sql, params_list)
            logger.debug(f"批量插入成功，共插入 {cursor.rowcount} 条记录")
            return cursor.rowcount

    def insert_get_last_id(self, sql: str, params: Optional[Tuple[Any, ...]] = None) -> int:
        """
        插入数据并返回自增ID
        :param sql: INSERT语句
        :param params: SQL参数
        :return: 自增ID
        """
        with self.get_cursor() as cursor:
            cursor.execute(sql, params or ())
            last_id = cursor.lastrowid
            logger.debug(f"插入成功，自增ID: {last_id}")
            return last_id

    def transaction(self, operations: List[Tuple[str, Optional[Tuple[Any, ...]]]]) -> List[int]:
        """
        执行事务操作
        :param operations: 事务操作列表，每个元素为(SQL语句, 参数)
        :return: 每个操作受影响的行数
        """
        conn = None
        cursor = None
        results = []
        
        try:
            conn = self._get_connection()
            if not conn:
                raise RuntimeError("无法获取数据库连接")
                
            # 关闭自动提交
            conn.autocommit = False
            cursor = conn.cursor()
            
            for sql, params in operations:
                cursor.execute(sql, params or ())
                results.append(cursor.rowcount)
                
            conn.commit()
            logger.debug("事务执行成功")
            return results
            
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"事务执行失败，已回滚: {str(e)}")
            raise
        finally:
            if cursor:
                try:
                    cursor.close()
                except Exception as e:
                    logger.error(f"关闭游标失败: {str(e)}")
            if conn:
                try:
                    # 恢复自动提交设置
                    conn.autocommit = True
                except Exception as e:
                    logger.error(f"恢复自动提交失败: {str(e)}")
                self._release_connection(conn)

    def get_pool_status(self) -> Optional[Dict[str, Any]]:
        """
        获取连接池状态
        """
        if self.pool:
            return self.pool.get_pool_status()
        return None


# 便捷函数

def init_mysql_tool_from_env(env_dict: Dict[str, str]) -> MySQLTool:
    """
    通过环境变量初始化MySQL工具
    :param env_dict: 环境变量字典
    :return: MySQLTool实例
    """
    config = PoolConfig(
        host=env_dict.get('DB_HOST', 'localhost'),
        port=int(env_dict.get('DB_PORT', 3306)),
        user=env_dict.get('DB_USER', 'root'),
        password=env_dict.get('DB_PASSWORD', ''),
        database=env_dict.get('DB_DATABASE', ''),
        max_connections=int(env_dict.get('DB_MAX_CONNECTIONS', 10)),
        min_idle_connections=int(env_dict.get('DB_MIN_IDLE_CONNECTIONS', 2)),
        max_idle_connections=int(env_dict.get('DB_MAX_IDLE_CONNECTIONS', 5)),
        idle_timeout=int(env_dict.get('DB_IDLE_TIMEOUT', 300)),
        connect_timeout=int(env_dict.get('DB_CONNECT_TIMEOUT', 10)),
        retry_times=int(env_dict.get('DB_RETRY_TIMES', 3)),
        blocking=env_dict.get('DB_BLOCKING', 'true').lower() == 'true',
        wait_timeout=int(env_dict.get('DB_WAIT_TIMEOUT', 60))
    )
    
    pool = DBConnectionPool(config)
    return MySQLTool(pool)


# 全局MySQL工具实例
_global_mysql_tool: Optional[MySQLTool] = None


def init_global_mysql_tool(config: PoolConfig):
    """初始化全局MySQL工具"""
    global _global_mysql_tool
    init_global_pool(config)
    _global_mysql_tool = MySQLTool()
    return _global_mysql_tool


def get_global_mysql_tool() -> MySQLTool:
    """获取全局MySQL工具实例"""
    global _global_mysql_tool
    if _global_mysql_tool is None:
        raise RuntimeError("全局MySQL工具未初始化，请先调用init_global_mysql_tool")
    return _global_mysql_tool