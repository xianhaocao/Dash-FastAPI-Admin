#!/usr/bin/env python3
"""
在现有Dash-FastAPI-Admin项目中使用数据库连接池的示例
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def example_1_basic_usage():
    """基础使用示例"""
    print("=== 示例1: 基础使用 ===")
    
    from module_sql import get_mysql_tool_instance
    
    # 获取全局MySQL工具实例（自动使用项目配置）
    db_tool = get_mysql_tool_instance()
    
    try:
        # 执行查询
        result = db_tool.query_one("SELECT 1 as test")
        print(f"查询结果: {result}")
        
        # 获取连接池状态
        status = db_tool.get_pool_status()
        print(f"连接池状态: {status}")
        
    except Exception as e:
        print(f"操作失败: {str(e)}")


def example_2_crud_operations():
    """CRUD操作示例"""
    print("\n=== 示例2: CRUD操作 ===")
    
    from module_sql import get_mysql_tool_instance
    db_tool = get_mysql_tool_instance()
    
    try:
        # 创建测试表
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS test_crud (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) NOT NULL,
            value INT DEFAULT 0,
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
        db_tool.execute(create_table_sql)
        print("测试表创建成功")
        
        # 插入数据
        insert_id = db_tool.insert_get_last_id(
            "INSERT INTO test_crud (name, value) VALUES (%s, %s)",
            ("test_item", 100)
        )
        print(f"插入数据成功，ID: {insert_id}")
        
        # 查询数据
        item = db_tool.query_one(
            "SELECT * FROM test_crud WHERE id = %s",
            (insert_id,),
            dictionary=True
        )
        print(f"查询结果: {item}")
        
        # 更新数据
        affected_rows = db_tool.execute(
            "UPDATE test_crud SET value = value + 50 WHERE id = %s",
            (insert_id,)
        )
        print(f"更新成功，受影响行数: {affected_rows}")
        
        # 删除数据
        affected_rows = db_tool.execute(
            "DELETE FROM test_crud WHERE id = %s",
            (insert_id,)
        )
        print(f"删除成功，受影响行数: {affected_rows}")
        
    except Exception as e:
        print(f"CRUD操作失败: {str(e)}")


def example_3_in_controller():
    """在控制器中使用示例"""
    print("\n=== 示例3: 在API控制器中使用 ===")
    
    from fastapi import APIRouter, HTTPException
    from module_sql import get_mysql_tool_instance
    
    router = APIRouter(prefix="/test", tags=["测试"])
    db_tool = get_mysql_tool_instance()
    
    @router.get("/users/count")
    async def get_user_count():
        """获取用户总数"""
        try:
            result = db_tool.query_one("SELECT COUNT(*) FROM sys_user")
            return {"code": 200, "msg": "success", "data": {"count": result[0]}}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")
    
    print("API控制器示例创建成功，可以在路由中使用上述代码")
    print("访问 GET /test/users/count 即可获取用户总数")


def example_4_transaction():
    """事务操作示例"""
    print("\n=== 示例4: 事务操作 ===")
    
    from module_sql import get_mysql_tool_instance
    db_tool = get_mysql_tool_instance()
    
    try:
        # 插入两条测试数据
        operations = [
            ("INSERT INTO test_crud (name, value) VALUES (%s, %s)", ("tx_item1", 100)),
            ("INSERT INTO test_crud (name, value) VALUES (%s, %s)", ("tx_item2", 200))
        ]
        
        # 执行事务
        results = db_tool.transaction(operations)
        print(f"事务执行成功，受影响行数: {results}")
        
    except Exception as e:
        print(f"事务执行失败（已自动回滚）: {str(e)}")


def example_5_multi_thread():
    """多线程使用示例"""
    print("\n=== 示例5: 多线程并发访问 ===")
    
    import threading
    from module_sql import get_mysql_tool_instance
    
    def thread_task(thread_id):
        db_tool = get_mysql_tool_instance()
        try:
            # 每个线程独立执行查询
            result = db_tool.query_one("SELECT CONNECTION_ID()")
            print(f"线程 {thread_id}: 数据库连接ID: {result[0]}")
        except Exception as e:
            print(f"线程 {thread_id}: 执行失败: {str(e)}")
    
    # 创建10个线程并发访问
    threads = []
    for i in range(10):
        t = threading.Thread(target=thread_task, args=(i,))
        threads.append(t)
        t.start()
    
    # 等待所有线程完成
    for t in threads:
        t.join()


if __name__ == "__main__":
    try:
        example_1_basic_usage()
        example_2_crud_operations()
        example_3_in_controller()
        example_4_transaction()
        example_5_multi_thread()
        
        print("\n=== 所有示例执行完成 ===")
        
    except Exception as e:
        print(f"\n示例执行出错: {str(e)}")
        print("请确保数据库服务已启动，并且配置文件中的数据库连接信息正确")