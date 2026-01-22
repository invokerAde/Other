import sqlite3
import random
from datetime import datetime, timedelta

# 数据库文件路径
DB_PATH = "./after_sales.db"

def init_db():
    """初始化SQLite数据库，创建订单表并插入测试数据"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 创建订单表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        order_id TEXT PRIMARY KEY,
        user_name TEXT NOT NULL,
        product_type TEXT NOT NULL,
        product_name TEXT NOT NULL,
        order_time TEXT NOT NULL,
        status TEXT NOT NULL  -- 待发货/已发货/已签收/已退款
    )
    ''')

    # 生成5条测试订单数据
    test_orders = []
    product_types = ["digital", "clothing", "food"]
    product_names = {
        "digital": ["智能手机", "无线耳机", "笔记本电脑"],
        "clothing": ["纯棉T恤", "休闲牛仔裤", "羽绒服"],
        "food": ["零食大礼包", "进口牛奶", "生鲜水果"]
    }
    status_list = ["待发货", "已发货", "已签收", "已退款"]

    for i in range(1, 6):
        order_id = f"ORD202600{i}"  # 测试订单号：ORD2026001~005
        product_type = random.choice(product_types)
        test_orders.append({
            "order_id": order_id,
            "user_name": f"用户{i}",
            "product_type": product_type,
            "product_name": random.choice(product_names[product_type]),
            "order_time": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d %H:%M:%S"),
            "status": random.choice(status_list)
        })

    # 插入数据（避免重复）
    for order in test_orders:
        cursor.execute('''
        INSERT OR IGNORE INTO orders (order_id, user_name, product_type, product_name, order_time, status)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', (order["order_id"], order["user_name"], order["product_type"],
              order["product_name"], order["order_time"], order["status"]))

    conn.commit()
    conn.close()
    print("=== 测试订单数据 ===")
    for order in test_orders:
        print(f"订单号：{order['order_id']} | 商品：{order['product_name']} | 状态：{order['status']}")

def query_order(order_id):
    """根据订单号查询订单信息，返回字典或None"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM orders WHERE order_id = ?', (order_id,))
    result = cursor.fetchone()
    conn.close()

    if result:
        return {
            "order_id": result[0],
            "user_name": result[1],
            "product_type": result[2],
            "product_name": result[3],
            "order_time": result[4],
            "status": result[5]
        }
    return None

# 首次运行自动初始化数据库
if __name__ == "__main__":
    init_db()