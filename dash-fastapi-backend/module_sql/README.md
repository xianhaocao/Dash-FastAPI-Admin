# 通用数据库连接池模块

一个基于Python 3.8+开发的轻量级数据库连接池模块，专注于MySQL数据库连接管理，提供连接复用、并发控制、自动重连等核心功能。

## 特性

### 核心功能
1.  **连接复用**：避免频繁创建和销毁数据库连接，提升性能
2.  **空闲连接管理**：自动清理超时空闲连接，保持连接有效性
3.  **并发控制**：支持最大连接数限制，防止数据库过载
4.  **自动重连**：连接失败时自动重试，提升系统可用性
5.  **连接超时控制**：配置化的连接超时和等待超时
6.  **线程安全**：支持多线程并发访问

### 设计优势
1.  **模块化设计**：低耦合，易于集成和扩展
2.  **钩子方法**：支持自定义连接创建和校验逻辑
3.  **资源自动释放**：连接超时自动关闭，进程退出时自动清理
4.  **完善的异常处理**：全面的错误捕获和日志记录
5.  **配置化初始化**：支持字典参数和环境变量配置

## 安装依赖

```bash
pip install mysql-connector-python
```

## 快速开始

### 基本使用示例

```python
from module_sql.db_connection_pool import PoolConfig, DBConnectionPool
from module_sql.mysql_tool import MySQLTool

# 1. 创建连接池配置
config = PoolConfig(
    host='localhost',
    port=3306,
    user='root',
    password='your_password',
    database='test_db',
    max_connections=10,
    min_idle_connections=2,
    idle_timeout=300
)

# 2. 初始化连接池
pool = DBConnectionPool(config)

# 3. 创建MySQL工具实例
db_tool = MySQLTool(pool)

# 4. 执行数据库操作
try:
    # 查询单条记录
    result = db_tool.query_one("SELECT * FROM users WHERE id = %s", (1,), dictionary=True)
    print(f"查询结果: {result}")
    
    # 查询多条记录
    results = db_tool.query_all("SELECT * FROM users LIMIT 10", dictionary=True)
    print(f"多条查询结果: {results}")
    
    # 插入数据
    insert_sql = "INSERT INTO users (name, email) VALUES (%s, %s)"
    affected_rows = db_tool.execute(insert_sql, ("test_user", "test@example.com"))
    print(f"插入成功，受影响行数: {affected_rows}")
    
    # 分页查询
    page_result = db_tool.query_page(
        "SELECT * FROM users ORDER BY id DESC",
        page=1,
        page_size=20,
        dictionary=True
    )
    print(f"分页结果: {page_result}")
    
except Exception as e:
    print(f"数据库操作失败: {str(e)}")
finally:
    # 关闭连接池
    pool.close()
```

### 使用全局连接池

```python
from module_sql.db_connection_pool import PoolConfig, init_global_pool, get_global_connection, release_global_connection

# 初始化全局连接池
config = PoolConfig(
    host='localhost',
    port=3306,
    user='root',
    password='your_password',
    database='test_db'
)
init_global_pool(config)

# 在任意地方获取和使用连接
conn = get_global_connection()
try:
    cursor = conn.cursor()
    cursor.execute("SELECT 1")
    result = cursor.fetchone()
    print(result)
finally:
    release_global_connection(conn)
```

### 使用环境变量配置

```python
import os
from module_sql.mysql_tool import init_mysql_tool_from_env

# 从环境变量加载配置
env_dict = {
    'DB_HOST': os.getenv('DB_HOST', 'localhost'),
    'DB_PORT': os.getenv('DB_PORT', '3306'),
    'DB_USER': os.getenv('DB_USER', 'root'),
    'DB_PASSWORD': os.getenv('DB_PASSWORD', ''),
    'DB_DATABASE': os.getenv('DB_DATABASE', 'test_db'),
    'DB_MAX_CONNECTIONS': os.getenv('DB_MAX_CONNECTIONS', '10'),
}

db_tool = init_mysql_tool_from_env(env_dict)
```

## 配置参数说明

### 必选参数
| 参数名 | 类型 | 说明 |
|--------|------|------|
| host | str | 数据库地址 |
| port | int | 数据库端口 |
| user | str | 数据库用户名 |
| password | str | 数据库密码 |
| database | str | 数据库名称 |

### 连接池参数
| 参数名 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| max_connections | int | 10 | 最大连接数 |
| min_idle_connections | int | 2 | 最小空闲连接数 |
| max_idle_connections | int | 5 | 最大空闲连接数 |
| idle_timeout | int | 300 | 空闲连接超时时间（秒） |
| connect_timeout | int | 10 | 数据库连接超时时间（秒） |
| retry_times | int | 3 | 连接失败自动重试次数 |
| blocking | bool | True | 无可用连接时是否阻塞等待 |
| wait_timeout | int | 60 | 阻塞等待超时时间（秒） |

## 高级功能

### 自定义连接校验逻辑

```python
from module_sql.db_connection_pool import DBConnectionPool, PoolConfig

class CustomDBConnectionPool(DBConnectionPool):
    def _validate_connection(self, conn):
        """自定义连接校验逻辑"""
        try:
            if conn.is_connected():
                # 执行自定义校验SQL
                cursor = conn.cursor()
                cursor.execute("SELECT VERSION()")
                cursor.fetchone()
                cursor.close()
                return True
        except Exception as e:
            logger.warning(f"自定义校验失败: {str(e)}")
        return False
```

### 事务操作

```python
try:
    # 定义事务操作
    operations = [
        ("UPDATE account SET balance = balance - 100 WHERE id = %s", (1,)),
        ("UPDATE account SET balance = balance + 100 WHERE id = %s", (2,))
    ]
    
    # 执行事务
    results = db_tool.transaction(operations)
    print(f"事务执行成功，受影响行数: {results}")
    
except Exception as e:
    print(f"事务执行失败: {str(e)}")
```

### 批量插入

```python
# 准备批量插入数据
users = [
    ("user1", "user1@example.com"),
    ("user2", "user2@example.com"),
    ("user3", "user3@example.com")
]

# 执行批量插入
affected_rows = db_tool.insert_batch(
    "INSERT INTO users (name, email) VALUES (%s, %s)",
    users
)
print(f"批量插入成功，共插入 {affected_rows} 条记录")
```

## 连接池状态监控

```python
# 获取连接池状态
status = pool.get_pool_status()
print(f"连接池状态: {status}")
```

返回示例：
```python
{
    'pool_name': 'db_pool_localhost_test_db_140703350155920',
    'total_connections': 5,
    'idle_connections': 3,
    'max_connections': 10,
    'min_idle_connections': 2,
    'max_idle_connections': 5,
    'closed': False
}
```

## 异常处理

模块提供了完善的异常处理机制，所有数据库操作异常都会被捕获并记录详细日志，同时会自动处理连接回收：

```python
try:
    result = db_tool.query_one("SELECT * FROM non_existent_table")
except Exception as e:
    # 处理异常
    print(f"发生错误: {str(e)}")
```

## 最佳实践

1.  **使用上下文管理器**：优先使用`get_cursor`上下文管理器，确保连接自动释放
2.  **合理配置连接池参数**：根据系统并发量调整`max_connections`参数
3.  **监控连接池状态**：定期检查连接池状态，及时发现连接泄漏问题
4.  **避免长事务**：尽量缩短事务执行时间，减少连接占用时间
5.  **捕获并处理异常**：所有数据库操作都应该包含异常处理逻辑

## 扩展支持

模块预留了扩展接口，可以通过继承`DBConnectionPool`类来支持其他数据库：

```python
class PostgreSQLConnectionPool(DBConnectionPool):
    def _create_connection(self):
        """PostgreSQL连接创建逻辑"""
        import psycopg2
        try:
            conn = psycopg2.connect(
                host=self.config.host,
                port=self.config.port,
                user=self.config.user,
                password=self.config.password,
                dbname=self.config.database
            )
            return conn
        except Exception as e:
            logger.error(f"创建PostgreSQL连接失败: {str(e)}")
            return None
```

## 注意事项

1.  确保Python版本 >= 3.8
2.  数据库服务需要正常运行并可访问
3.  合理配置防火墙和安全组规则，允许应用服务器访问数据库
4.  定期清理无效连接和超时连接
5.  避免在多进程环境中共享连接池实例，建议每个进程创建独立的连接池