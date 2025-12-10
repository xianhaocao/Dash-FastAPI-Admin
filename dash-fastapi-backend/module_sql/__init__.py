"""
通用数据库连接池模块

核心功能：
1.  数据库连接池管理
2.  MySQL数据库操作工具
3.  支持多线程并发访问
4.  自动连接复用和资源管理
"""

from .db_connection_pool import (
    PoolConfig,
    DBConnectionPool,
    init_global_pool,
    get_global_connection,
    release_global_connection,
    close_global_pool,
    get_pool_status
)

from .mysql_tool import (
    MySQLTool,
    init_mysql_tool_from_env,
    init_global_mysql_tool,
    get_global_mysql_tool
)

from .integrate import (
    init_pool_from_project_config,
    init_mysql_tool_from_project_config,
    init_global_pool_from_project,
    init_global_mysql_tool_from_project,
    get_pool_instance,
    get_mysql_tool_instance
)

__version__ = "1.0.0"
__author__ = "Dash-FastAPI-Admin"

__all__ = [
    # db_connection_pool
    "PoolConfig",
    "DBConnectionPool",
    "init_global_pool",
    "get_global_connection",
    "release_global_connection",
    "close_global_pool",
    "get_pool_status",
    
    # mysql_tool
    "MySQLTool",
    "init_mysql_tool_from_env",
    "init_global_mysql_tool",
    "get_global_mysql_tool",
    
    # integrate
    "init_pool_from_project_config",
    "init_mysql_tool_from_project_config",
    "init_global_pool_from_project",
    "init_global_mysql_tool_from_project",
    "get_pool_instance",
    "get_mysql_tool_instance"
]