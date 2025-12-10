#!/usr/bin/env python3
"""
数据库连接池使用示例
"""

import logging
from db_connection_pool import PoolConfig, DBConnectionPool
from mysql_tool import MySQLTool

# 配置日志
logging.basicConfig(level=logging.INFO)


def main():
    # 1. 配置连接池参数
    config = PoolConfig(
        host='localhost',
        port=3306,
        user='root',
        password='your_password',
        database='test_db',
        max_connections=10,
        min_idle_connections=2,
        max_idle_connections=5,
        idle_timeout=300,
        connect_timeout=10,
        retry_times=3,
        blocking=True,
        wait_timeout=60
    )

    # 2. 初始化连接池
    pool = DBConnectionPool(config)
    
    try:
        # 查看连接池初始状态
        status = pool.get_pool_status()
        print("初始连接池状态:", status)

        # 3. 创建MySQL工具实例
        db_tool = MySQLTool(pool)

        # 4. 创建测试表（如果不存在）
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) NOT NULL,
            email VARCHAR(100) NOT NULL UNIQUE,
            age INT DEFAULT 0,
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
        db_tool.execute(create_table_sql)
        print("测试表创建成功")

        # 5. 插入测试数据
        insert_sql = "INSERT INTO users (name, email, age) VALUES (%s, %s, %s)"
        
        # 单条插入
        affected_rows = db_tool.execute(insert_sql, ("Alice", "alice@example.com", 25))
        print(f"单条插入成功，受影响行数: {affected_rows}")

        # 批量插入
        batch_data = [
            ("Bob", "bob@example.com", 30),
            ("Charlie", "charlie@example.com", 35),
            ("David", "david@example.com", 40)
        ]
        batch_affected = db_tool.insert_batch(insert_sql, batch_data)
        print(f"批量插入成功，受影响行数: {batch_affected}")

        # 插入并获取自增ID
        last_id = db_tool.insert_get_last_id(insert_sql, ("Eve", "eve@example.com", 28))
        print(f"插入成功，自增ID: {last_id}")

        # 6. 查询数据
        # 查询单条记录
        user = db_tool.query_one("SELECT * FROM users WHERE id = %s", (last_id,), dictionary=True)
        print(f"查询单条记录: {user}")

        # 查询多条记录
        users = db_tool.query_all("SELECT * FROM users LIMIT 10", dictionary=True)
        print(f"查询多条记录(共{len(users)}条):")
        for u in users:
            print(f"  - {u['id']}: {u['name']} <{u['email']}>")

        # 分页查询
        page_result = db_tool.query_page(
            "SELECT * FROM users ORDER BY id DESC",
            page=1,
            page_size=2,
            dictionary=True
        )
        print(f"\n分页查询结果:")
        print(f"  总记录数: {page_result['total']}")
        print(f"  当前页码: {page_result['page']}")
        print(f"  每页大小: {page_result['page_size']}")
        print(f"  总页数: {page_result['pages']}")
        print(f"  当前页数据:")
        for u in page_result['data']:
            print(f"    - {u['id']}: {u['name']}")

        # 7. 更新数据
        update_sql = "UPDATE users SET age = age + 1 WHERE id = %s"
        update_affected = db_tool.execute(update_sql, (last_id,))
        print(f"\n更新数据成功，受影响行数: {update_affected}")

        # 8. 事务操作示例
        try:
            operations = [
                ("UPDATE users SET age = age + 5 WHERE id = %s", (1,)),
                ("UPDATE users SET age = age + 5 WHERE id = %s", (2,))
            ]
            transaction_results = db_tool.transaction(operations)
            print(f"\n事务执行成功，受影响行数: {transaction_results}")
        except Exception as e:
            print(f"\n事务执行失败: {str(e)}")

        # 9. 查看连接池当前状态
        current_status = pool.get_pool_status()
        print("\n当前连接池状态:", current_status)

    except Exception as e:
        print(f"\n操作发生错误: {str(e)}")
    finally:
        # 10. 关闭连接池
        pool.close()
        print("\n连接池已关闭")


def multi_thread_example(pool: DBConnectionPool):
    """多线程使用示例"""
    import threading
    
    def thread_task(thread_id):
        db_tool = MySQLTool(pool)
        try:
            # 执行查询
            result = db_tool.query_one("SELECT COUNT(*) FROM users")
            print(f"线程 {thread_id}: 当前用户总数: {result[0]}")
            
            # 执行插入
            insert_sql = "INSERT INTO users (name, email, age) VALUES (%s, %s, %s)"
            affected = db_tool.execute(insert_sql, (f"ThreadUser{thread_id}", f"thread{thread_id}@example.com", 20 + thread_id))
            print(f"线程 {thread_id}: 插入成功，受影响行数: {affected}")
            
        except Exception as e:
            print(f"线程 {thread_id}: 发生错误: {str(e)}")

    # 创建多个线程测试并发
    threads = []
    for i in range(5):
        t = threading.Thread(target=thread_task, args=(i,))
        threads.append(t)
        t.start()
    
    # 等待所有线程完成
    for t in threads:
        t.join()


if __name__ == "__main__":
    # 基本使用示例
    main()
    
    # 多线程使用示例
    # config = PoolConfig(
    #     host='localhost',
    #     port=3306,
    #     user='root',
    #     password='your_password',
    #     database='test_db'
    # )
    # pool = DBConnectionPool(config)
    # multi_thread_example(pool)
    # pool.close()