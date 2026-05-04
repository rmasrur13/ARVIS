import psycopg2
from psycopg2.extras import RealDictCursor
from tkinter import messagebox


DB_CONFIG = {
    "dbname": "textile_db",
    "user": "postgres",
    "password": "0013", 
    "host": "localhost",
    "port": "5432"
}

def get_connection():
    try:
        return psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        messagebox.showerror("Ошибка БД", f"Не удалось подключиться: {e}")
        return None

def verify_user(login, password):
    conn = get_connection()
    if not conn: return None
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM users WHERE username = %s AND password = %s", (login, password))
            return cur.fetchone()
    except Exception as e:
        messagebox.showerror("Ошибка БД", f"Ошибка при входе:\n{e}")
        return None
    finally:
        conn.close()

def fetch_customers():
    conn = get_connection()
    if not conn: return []
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT id, name FROM customers ORDER BY name;")
        data = cur.fetchall()
    conn.close()
    return data

def fetch_products():
    conn = get_connection()
    if not conn: return []
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT id, name, sku FROM products ORDER BY name;")
        data = cur.fetchall()
    conn.close()
    return data

def fetch_monitoring_data():
    conn = get_connection()
    if not conn: return []
    query = """
        SELECT 
            pb.id as batch_id, p.name as product_name, pb.quantity as current_qty, 
            pb.defect_stage_1, pb.defect_stage_2, pb.defect_stage_3, 
            pb.defect_stage_4, pb.defect_stage_5, pb.defect_stage_6,
            ps.sequence_number as stage_num, ps.name as stage_name
        FROM production_batches pb
        JOIN order_items oi ON pb.order_item_id = oi.id
        JOIN products p ON oi.product_id = p.id
        JOIN production_stages ps ON pb.current_stage_id = ps.id
        ORDER BY pb.id;
    """
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(query)
        data = cur.fetchall()
    conn.close()
    return data

def fetch_stage_batches(stage_num):
    conn = get_connection()
    if not conn: return []
    query = """
        SELECT pb.id as batch_id, p.name as product_name, pb.quantity as current_qty
        FROM production_batches pb
        JOIN order_items oi ON pb.order_item_id = oi.id
        JOIN products p ON oi.product_id = p.id
        WHERE pb.current_stage_id = %s AND pb.quantity > 0
        ORDER BY pb.id;
    """
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(query, (stage_num,))
        data = cur.fetchall()
    conn.close()
    return data

def fetch_warehouse_stock():
    conn = get_connection()
    if not conn: return []
    query = """
        SELECT p.sku, p.name as product_name, SUM(pb.quantity) as total_qty
        FROM production_batches pb
        JOIN order_items oi ON pb.order_item_id = oi.id
        JOIN products p ON oi.product_id = p.id
        WHERE pb.current_stage_id = 7 AND pb.quantity > 0
        GROUP BY p.sku, p.name
        ORDER BY p.name;
    """
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(query)
        data = cur.fetchall()
    conn.close()
    return data

def create_full_order(customer_name, product_name, qty):
    conn = get_connection()
    if not conn: return False
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM customers WHERE name = %s", (customer_name,))
            cust_id = cur.fetchone()[0]
            cur.execute("SELECT id FROM products WHERE name = %s", (product_name,))
            prod_id = cur.fetchone()[0]
            cur.execute("INSERT INTO orders (customer_id) VALUES (%s) RETURNING id", (cust_id,))
            order_id = cur.fetchone()[0]
            cur.execute("INSERT INTO order_items (order_id, product_id, quantity) VALUES (%s, %s, %s) RETURNING id", (order_id, prod_id, qty))
            order_item_id = cur.fetchone()[0]
            cur.execute("INSERT INTO production_batches (order_item_id, quantity, current_stage_id) VALUES (%s, %s, 1)", (order_item_id, qty))
        conn.commit()
        return True
    except Exception as e:
        messagebox.showerror("Ошибка БД", f"Ошибка: {e}")
        return False
    finally:
        conn.close()

def move_batch_forward(batch_id, current_stage_num, defect_qty):
    conn = get_connection()
    if not conn: return
    try:
        defect_col = f"defect_stage_{current_stage_num}"
        with conn.cursor() as cur:
            query = f"""
                UPDATE production_batches 
                SET current_stage_id = current_stage_id + 1,
                    quantity = quantity - %s,
                    {defect_col} = {defect_col} + %s
                WHERE id = %s AND current_stage_id < 7
            """
            cur.execute(query, (defect_qty, defect_qty, batch_id))
        conn.commit()
    except Exception as e:
        messagebox.showerror("Ошибка", f"Ошибка: {e}")
    finally:
        conn.close()

def delete_batch(batch_id):
    """Полностью удаляет партию, позицию и сам заказ из базы данных"""
    conn = get_connection()
    if not conn: return False
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT order_item_id FROM production_batches WHERE id = %s", (batch_id,))
            res = cur.fetchone()
            if not res: return False
            oi_id = res['order_item_id']
            cur.execute("SELECT order_id FROM order_items WHERE id = %s", (oi_id,))
            o_id = cur.fetchone()['order_id']
            cur.execute("DELETE FROM production_batches WHERE id = %s", (batch_id,))
            cur.execute("DELETE FROM order_items WHERE id = %s", (oi_id,))
            cur.execute("DELETE FROM orders WHERE id = %s", (o_id,))
        conn.commit()
        return True
    except Exception as e:
        messagebox.showerror("Ошибка", f"Не удалось удалить: {e}")
        return False
    finally:
        conn.close()

def fetch_all_orders_history():
    """Скачивает историю вообще всех заявок со всеми деталями"""
    conn = get_connection()
    if not conn: return []
    query = """
        SELECT 
            pb.id as batch_id,
            c.name as customer_name,
            p.name as product_name,
            oi.quantity as initial_qty,
            pb.quantity as current_qty,
            ps.name as stage_name
        FROM production_batches pb
        JOIN order_items oi ON pb.order_item_id = oi.id
        JOIN orders o ON oi.order_id = o.id
        JOIN customers c ON o.customer_id = c.id
        JOIN products p ON oi.product_id = p.id
        JOIN production_stages ps ON pb.current_stage_id = ps.id
        ORDER BY pb.id DESC;
    """
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(query)
        data = cur.fetchall()
    conn.close()
    return data

def send_batch_to_next(batch_id, current_stage_num, defect_qty):
    """Рабочий закончил работу и отправляет партию дальше (статус SENT)"""
    conn = get_connection()
    if not conn: return
    try:
        defect_col = f"defect_stage_{current_stage_num}"
        with conn.cursor() as cur:
            query = f"""
                UPDATE production_batches 
                SET current_stage_id = current_stage_id + 1,
                    quantity = quantity - %s,
                    {defect_col} = {defect_col} + %s,
                    status = 'SENT'
                WHERE id = %s AND current_stage_id < 7
            """
            cur.execute(query, (defect_qty, defect_qty, batch_id))
        conn.commit()
    except Exception as e:
        messagebox.showerror("Ошибка", f"Ошибка при отправке: {e}")
    finally:
        conn.close()

def accept_batch_at_stage(batch_id):
    """Рабочий нажал кнопку 'Принять', партия переходит в работу (статус ACCEPTED)"""
    conn = get_connection()
    if not conn: return
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE production_batches SET status = 'ACCEPTED' WHERE id = %s", (batch_id,))
        conn.commit()
    except Exception as e:
        messagebox.showerror("Ошибка", f"Ошибка при приемке: {e}")
    finally:
        conn.close()