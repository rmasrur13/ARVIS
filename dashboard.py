import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import database 

class TextileERPApp:
    def __init__(self, root, username, role):
        self.root = root
        self.username = username
        self.role = role
        
        self.root.title(f"Единая панель управления: {username}")
        self.root.geometry("1400x750")
        self.root.configure(bg="#f0f4f8")

        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TFrame", background="#f0f4f8")
        style.configure("Card.TFrame", background="white")
        style.configure("Treeview.Heading", font=("Arial", 9, "bold"), background="#e2e8f0")
        style.configure("Treeview", rowheight=30, font=("Arial", 9))

        self.db_customers = database.fetch_customers()
        self.db_products = database.fetch_products()
        self.batch_info = {} 

        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):
        top_bar = tk.Frame(self.root, bg="#1e293b", height=40)
        top_bar.pack(fill=tk.X)
        tk.Label(top_bar, text=f"👤 {self.username} ({self.role})", fg="white", bg="#1e293b", font=("Arial", 9, "bold")).pack(side=tk.RIGHT, padx=20, pady=10)

        main_container = tk.Frame(self.root, bg="#f0f4f8")
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left_panel = tk.Frame(main_container, bg="#f0f4f8", width=280)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        right_panel = ttk.Frame(main_container, style="TFrame")
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

       
        create_card = ttk.Frame(left_panel, style="Card.TFrame")
        create_card.pack(fill=tk.X, pady=(0, 10))
        tk.Label(create_card, text="📦 Новая заявка", font=("Arial", 11, "bold"), bg="white").pack(anchor="w", padx=10, pady=10)
        tk.Label(create_card, text="Заказчик:", bg="white", font=("Arial", 8)).pack(anchor="w", padx=10)
        self.combo_customer = ttk.Combobox(create_card, values=[c['name'] for c in self.db_customers], state="readonly")
        self.combo_customer.pack(fill=tk.X, padx=10, pady=(0, 5))
        tk.Label(create_card, text="Название товара:", bg="white", font=("Arial", 8)).pack(anchor="w", padx=10)
        self.combo_product = ttk.Combobox(create_card, values=[p['name'] for p in self.db_products], state="readonly")
        self.combo_product.pack(fill=tk.X, padx=10, pady=(0, 5))
        tk.Label(create_card, text="Количество (план):", bg="white", font=("Arial", 8)).pack(anchor="w", padx=10)
        self.entry_qty = ttk.Entry(create_card)
        self.entry_qty.pack(fill=tk.X, padx=10, pady=(0, 10))
        tk.Button(create_card, text="ЗАПУСТИТЬ В ПРОИЗВОДСТВО", bg="#10b981", fg="white", font=("Arial", 9, "bold"), command=self.on_create_order).pack(fill=tk.X, padx=10, pady=(0, 10), ipady=3)

       
        control_card = ttk.Frame(left_panel, style="Card.TFrame")
        control_card.pack(fill=tk.X, pady=(0, 10))
        tk.Label(control_card, text="🎛 Управление партией", font=("Arial", 11, "bold"), bg="white").pack(anchor="w", padx=10, pady=10)
        self.combo_batch = ttk.Combobox(control_card, state="readonly")
        self.combo_batch.pack(fill=tk.X, padx=10, pady=(0, 10))
        tk.Button(control_card, text="ОТПРАВИТЬ ДАЛЬШЕ ➔", bg="#3b82f6", fg="white", font=("Arial", 9, "bold"), command=self.on_move_batch).pack(fill=tk.X, padx=10, pady=(0, 5), ipady=3)
        tk.Button(control_card, text="🗑 УДАЛИТЬ ПАРТИЮ", bg="#ef4444", fg="white", font=("Arial", 9, "bold"), command=self.on_delete_batch).pack(fill=tk.X, padx=10, pady=(0, 10), ipady=3)

    
        history_card = ttk.Frame(left_panel, style="Card.TFrame")
        history_card.pack(fill=tk.X)
        tk.Label(history_card, text="🗄 База данных", font=("Arial", 11, "bold"), bg="white").pack(anchor="w", padx=10, pady=10)
        
       
        tk.Button(history_card, text="🧵 ОСТАТКИ СЫРЬЯ", bg="#8b5cf6", fg="white", font=("Arial", 9, "bold"), command=self.open_materials_window).pack(fill=tk.X, padx=10, pady=(0, 5), ipady=3)
        
        tk.Button(history_card, text="📋 ПОЛНЫЙ СПИСОК ЗАЯВОК", bg="#64748b", fg="white", font=("Arial", 9, "bold"), command=self.open_history_window).pack(fill=tk.X, padx=10, pady=(0, 10), ipady=3)

       
        prod_card = ttk.Frame(right_panel, style="Card.TFrame")
        prod_card.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        header_prod = tk.Frame(prod_card, bg="white")
        header_prod.pack(fill=tk.X, padx=15, pady=5)
        tk.Label(header_prod, text="📊 Конвейер (7 этапов)", font=("Arial", 12, "bold"), bg="white").pack(side=tk.LEFT)
        self.filter_var = tk.StringVar(value="Все этапы")
        self.combo_filter = ttk.Combobox(header_prod, textvariable=self.filter_var, state="readonly", width=25)
        self.combo_filter['values'] = [
            "Все этапы", "1 - Склад сырья", "2 - Ткацкий цех", 
            "3 - Склад суровья", "4 - Красильный цех", 
            "5 - Раскройный цех", "6 - Швейный цех"
        ]
        self.combo_filter.pack(side=tk.LEFT, padx=15)
        self.combo_filter.bind("<<ComboboxSelected>>", lambda e: self.refresh_data())

        cols = ("id", "product", "qty", "st1", "st2", "st3", "st4", "st5", "st6", "st7")
        self.tree_prod = ttk.Treeview(prod_card, columns=cols, show="headings")
        headers = ["№", "Изделие", "В работе", "Сырье", "Ткацкий", "Суровье", "Красильня", "Раскрой", "Пошив", "Склад ГП"]
        widths = [30, 140, 70, 70, 70, 70, 75, 75, 75, 80]
        for col, head, w in zip(cols, headers, widths):
            self.tree_prod.heading(col, text=head)
            self.tree_prod.column(col, width=w, anchor="center")
        self.tree_prod.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # СКЛАД ГП
        wh_card = ttk.Frame(right_panel, style="Card.TFrame")
        wh_card.pack(fill=tk.BOTH, expand=True)
        header_wh = tk.Frame(wh_card, bg="#f1f5f9")
        header_wh.pack(fill=tk.X)
        tk.Label(header_wh, text="📦 Остатки на складе ГП", font=("Arial", 11, "bold"), bg="#f1f5f9", fg="#0f172a").pack(side=tk.LEFT, padx=15, pady=5)
        wh_cols = ("sku", "name", "stock")
        self.tree_wh = ttk.Treeview(wh_card, columns=wh_cols, show="headings")
        self.tree_wh.heading("sku", text="Артикул")
        self.tree_wh.heading("name", text="Наименование изделия")
        self.tree_wh.heading("stock", text="Всего на складе")
        self.tree_wh.column("sku", width=150, anchor="center")
        self.tree_wh.column("name", width=500, anchor="w")
        self.tree_wh.column("stock", width=150, anchor="center")
        self.tree_wh.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def refresh_data(self):
        filter_val = self.filter_var.get()
        target_stage = int(filter_val.split(" ")[0]) if filter_val != "Все этапы" else 0

        for row in self.tree_prod.get_children(): self.tree_prod.delete(row)
        data = database.fetch_monitoring_data()
        batch_ids = []
        self.batch_info.clear()

        for row in data:
            st_num = row['stage_num']
            if row['current_qty'] <= 0 and st_num < 7: continue 
            if target_stage != 0 and st_num != target_stage: continue

            b_id = str(row['batch_id'])
            batch_ids.append(b_id)
            self.batch_info[b_id] = {'stage_num': st_num, 'stage_name': row['stage_name']}

            def format_stage(idx):
                defects = row.get(f'defect_stage_{idx}', 0)
                if st_num == idx: return "⏳ В работе"
                elif st_num > idx: return f"✅ ({defects})" if defects > 0 else "✅"
                return "-"

            vals = [
                b_id, row['product_name'], f"{row['current_qty']} шт",
                format_stage(1), format_stage(2), format_stage(3), 
                format_stage(4), format_stage(5), format_stage(6),
                "📦 НА СКЛАДЕ" if st_num == 7 else "-"
            ]
            self.tree_prod.insert("", tk.END, values=vals)

        self.combo_batch['values'] = batch_ids
        if batch_ids: self.combo_batch.set(batch_ids[0])
        else: self.combo_batch.set("")

        for row in self.tree_wh.get_children(): self.tree_wh.delete(row)
        stock = database.fetch_warehouse_stock()
        for s in stock: self.tree_wh.insert("", tk.END, values=(s['sku'], s['product_name'], f"{s['total_qty']} шт"))

    def on_create_order(self):
        if self.role not in ['Директор', 'Менеджер по заказам']: return
        c_name, p_name, qty = self.combo_customer.get(), self.combo_product.get(), self.entry_qty.get()
        if not c_name or not p_name or not qty.isdigit(): return
        if database.create_full_order(c_name, p_name, int(qty)):
            self.entry_qty.delete(0, tk.END)
            self.filter_var.set("Все этапы")
            self.refresh_data()

    def on_move_batch(self):
        b_id = self.combo_batch.get()
        if not b_id: return
        cur_st_num, cur_st_name = self.batch_info[b_id]['stage_num'], self.batch_info[b_id]['stage_name']
        if cur_st_num >= 7: return
        defect_str = simpledialog.askstring("Сдача этапа", f"Цех: {cur_st_name}\nБрак/Потери (шт):", parent=self.root)
        if defect_str is not None and defect_str.isdigit():
            database.move_batch_forward(int(b_id), cur_st_num, int(defect_str))
            self.refresh_data()

    def on_delete_batch(self):
        if self.role not in ['Директор', 'Менеджер по заказам']: return
        b_id = self.combo_batch.get()
        if not b_id: return
        confirm = messagebox.askyesno("Внимание!", f"Удалить партию №{b_id} из базы данных?")
        if confirm:
            if database.delete_batch(int(b_id)):
                self.refresh_data()

    def open_history_window(self):
        history_win = tk.Toplevel(self.root)
        history_win.title("Полный список всех заявок (История)")
        history_win.geometry("900x500")
        history_win.configure(bg="#f8fafc")
        cols = ("id", "customer", "product", "plan", "fact", "stage")
        tree = ttk.Treeview(history_win, columns=cols, show="headings")
        headers = ["№ Партии", "Заказчик", "Изделие", "План (шт)", "Факт (шт)", "Текущий статус"]
        widths = [80, 200, 250, 80, 80, 150]
        for col, head, w in zip(cols, headers, widths):
            tree.heading(col, text=head)
            tree.column(col, width=w, anchor="center")
        tree.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        data = database.fetch_all_orders_history()
        for row in data:
            tree.insert("", tk.END, values=(row['batch_id'], row['customer_name'], row['product_name'], f"{row['initial_qty']} шт", f"{row['current_qty']} шт", row['stage_name']))

    def open_materials_window(self):
        mat_win = tk.Toplevel(self.root)
        mat_win.title("Склад сырья: Текущие остатки")
        mat_win.geometry("600x400")
        mat_win.configure(bg="#f8fafc")

        tk.Label(mat_win, text="Текущие остатки материалов от поставщиков", font=("Arial", 12, "bold"), bg="#f8fafc").pack(pady=10)

        cols = ("id", "name", "qty")
        tree = ttk.Treeview(mat_win, columns=cols, show="headings")
        headers = ["ID сырья", "Наименование сырья", "Остаток на складе"]
        widths = [80, 300, 150]

        for col, head, w in zip(cols, headers, widths):
            tree.heading(col, text=head)
            tree.column(col, width=w, anchor="center")

        tree.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))

        data = database.fetch_raw_materials_stock()
        for row in data:
            tree.insert("", tk.END, values=(
                row['id'], 
                row['name'], 
                f"{row['stock_quantity']} {row['unit']}"
            ))