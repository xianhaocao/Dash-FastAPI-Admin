"""
与现有项目集成的工具类
将数据库连接池模块与项目配置系统集成
"""

from config.env import DataBaseConfig
from .db_connection_pool import PoolConfig, DBConnectionPool, init_global_pool
from .mysql_tool import MySQLTool, init_global_mysql_tool


def init_pool_from_project_config() -> DBConnectionPool:
    """
    从项目配置初始化连接池
    :return: 连接池实例
    """
    if DataBaseConfig.db_type != 'mysql':
        raise ValueError(f"当前数据库类型 {DataBaseConfig.db_type} 不支持，仅支持MySQL")
    
    config = PoolConfig(
        host=DataBaseConfig.db_host,
        port=DataBaseConfig.db_port,
        user=DataBaseConfig.db_username,
        password=DataBaseConfig.db_password,
        database=DataBaseConfig.db_database,
        max_connections=DataBaseConfig.db_pool_size,
        min_idle_connections=DataBaseConfig.db_pool_size // 5,
        max_idle_connections=DataBaseConfig.db_pool_size // 2,
        idle_timeout=DataBaseConfig.db_pool_recycle,
        connect_timeout=DataBaseConfig.db_pool_timeout,
        retry_times=3,
        blocking=True,
        wait_timeout=DataBaseConfig.db_pool_timeout
    )
    
    pool = DBConnectionPool(config)
    return pool


def init_mysql_tool_from_project_config() -> MySQLTool:
    """
    从项目配置初始化MySQL工具
    :return: MySQLTool实例
    """
    pool = init_pool_from_project_config()
    return MySQLTool(pool)


def init_global_pool_from_project():
    """
    初始化全局连接池（使用项目配置）
    """
    if DataBaseConfig.db_type != 'mysql':
        raise ValueError(f"当前数据库类型 {DataBaseConfig.db_type} 不支持，仅支持MySQL")
    
    config = PoolConfig(
        host=DataBaseConfig.db_host,
        port=DataBaseConfig.db_port,
        user=DataBaseConfig.db_username,
        password=DataBaseConfig.db_password,
        database=DataBaseConfig.db_database,
        max_connections=DataBaseConfig.db_pool_size,
        min_idle_connections=DataBaseConfig.db_pool_size // 5,
        max_idle_connections=DataBaseConfig.db_pool_size // 2,
        idle_timeout=DataBaseConfig.db_pool_recycle,
        connect_timeout=DataBaseConfig.db_pool_timeout,
        retry_times=3,
        blocking=True,
        wait_timeout=DataBaseConfig.db_pool_timeout
    )
    
    return init_global_pool(config)


def init_global_mysql_tool_from_project():
    """
    初始化全局MySQL工具（使用项目配置）
    """
    if DataBaseConfig.db_type != 'mysql':
        raise ValueError(f"当前数据库类型 {DataBaseConfig.db_type} 不支持，仅支持MySQL")
    
    config = PoolConfig(
        host=DataBaseConfig.db_host,
        port=DataBaseConfig.db_port,
        user=DataBaseConfig.db_username,
        password=DataBaseConfig.db_password,
        database=DataBaseConfig.db_database,
        max_connections=DataBaseConfig.db_pool_size,
        min_idle_connections=DataBaseConfig.db_pool_size // 5,
        max_idle_connections=DataBaseConfig.db_pool_size // 2,
        idle_timeout=DataBaseConfig.db_pool_recycle,
        connect_timeout=DataBaseConfig.db_pool_timeout,
        retry_times=3,
        blocking=True,
        wait_timeout=DataBaseConfig.db_pool_timeout
    )
    
    return init_global_mysql_tool(config)


# 全局实例
_pool_instance: None | DBConnectionPool = None
_mysql_tool_instance: None | MySQLTool = None


def get_pool_instance() -> DBConnectionPool:
    """
    获取全局连接池实例
    """
    global _pool_instance
    if _pool_instance is None:
        _pool_instance = init_pool_from_project_config()
    return _pool_instance


def get_mysql_tool_instance() -> MySQLTool:
    """
    获取全局MySQL工具实例
    """
    global _mysql_tool_instance
    if _mysql_tool_instance is None:
        _mysql_tool_instance = init_mysql_tool_from_project_config()
    return _mysql_tool_instance