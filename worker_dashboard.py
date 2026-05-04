import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import database 

class WorkerApp:
    def __init__(self, root, username, role):
        self.root = root
        self.username = username
        self.role = role
        
        self.stage_map = {
            'Кладовщик сырья': 1,
            'Мастер ткацкого цеха': 2,
            'Кладовщик суровья': 3,
            'Мастер красильного цеха': 4,
            'Мастер раскройного цеха': 5,
            'Мастер швейного цеха': 6
        }
        self.current_stage_id = self.stage_map.get(role, 1)
        self.root.title(f"Рабочее место: {role}")
        self.root.geometry("1100x800") 
        self.root.configure(bg="#f8fafc")
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview.Heading", font=("Arial", 11, "bold"), padding=8)
        style.configure("Treeview", rowheight=40, font=("Arial", 12))
        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):
        colors = {1: "#475569", 2: "#d97706", 3: "#0f766e", 4: "#2563eb", 5: "#db2777", 6: "#7c3aed"}
        bg_color = colors.get(self.current_stage_id, "#475569")
        header = tk.Frame(self.root, bg=bg_color, height=70) 
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        tk.Label(
            header, text=f"🏭 {self.role.upper()}", 
            fg="white", bg=bg_color, font=("Arial", 18, "bold")
        ).pack(side=tk.LEFT, padx=25)
        if self.current_stage_id == 1:
            btn_receive = tk.Button(
                header, text="📥 ПРИНЯТЬ ОТ ПОСТАВЩИКА", 
                bg="#10b981", fg="white", font=("Arial", 10, "bold"), 
                relief="flat", cursor="hand2", command=self.open_receive_dialog
            )
            btn_receive.pack(side=tk.LEFT, padx=30, pady=15, ipady=5)
        tk.Label(
            header, text=f"👤 {self.username}", 
            fg="white", bg=bg_color, font=("Arial", 11)
        ).pack(side=tk.RIGHT, padx=25)
        main_frame = tk.Frame(self.root, bg="#f8fafc", padx=20, pady=15)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tk.Label(main_frame, text="📋 Очередь заданий (Передача в производство)", font=("Arial", 12, "bold"), bg="#f8fafc").pack(anchor="w")
        tree_frame = tk.Frame(main_frame, bg="#f8fafc")
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 15))
        cols = ("id", "product", "qty", "status")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings")
        self.tree.heading("id", text="№ Партии")
        self.tree.heading("product", text="Изделие")
        self.tree.heading("qty", text="Кол-во")
        self.tree.heading("status", text="Статус")
        self.tree.column("id", width=80, anchor="center")
        self.tree.column("product", width=400)
        self.tree.column("qty", width=120, anchor="center")
        self.tree.column("status", width=150, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.btn_ready = tk.Button(
            main_frame, text="⚙️ ПРИНЯТЬ / ПЕРЕДАТЬ ПАРТИЮ ДАЛЬШЕ", 
            bg="#3b82f6", fg="white", font=("Arial", 14, "bold"), 
            relief="flat", cursor="hand2", command=self.on_ready_click, pady=12
        )
        self.btn_ready.pack(fill=tk.X, pady=(0, 20))

        if self.current_stage_id == 1:
            tk.Label(main_frame, text="🧵 Текущие остатки сырья на балансе", font=("Arial", 12, "bold"), bg="#f8fafc", fg="#475569").pack(anchor="w")            
            mat_frame = tk.Frame(main_frame, bg="#f8fafc")
            mat_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
            m_cols = ("name", "stock")
            self.tree_mat = ttk.Treeview(mat_frame, columns=m_cols, show="headings")
            self.tree_mat.heading("name", text="Наименование сырья / материала")
            self.tree_mat.heading("stock", text="В наличии на складе")
            self.tree_mat.column("name", width=600)
            self.tree_mat.column("stock", width=200, anchor="center")
            self.tree_mat.pack(fill=tk.BOTH, expand=True)

    def refresh_data(self):

        for row in self.tree.get_children(): self.tree.delete(row)
        tasks = database.fetch_stage_batches(self.current_stage_id)
        for t in tasks: 
            status_text = "📥 Ожидает приема" if t.get('status') == 'SENT' else "⚙️ В работе"
            self.tree.insert("", tk.END, values=(t['batch_id'], t['product_name'], f"{t['current_qty']} шт.", status_text))
        if self.current_stage_id == 1:
            for row in self.tree_mat.get_children(): self.tree_mat.delete(row)
            materials = database.fetch_raw_materials_stock()
            for m in materials:
                self.tree_mat.insert("", tk.END, values=(m['name'], f"{m['stock_quantity']} {m['unit']}"))

    def on_ready_click(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите партию!")
            return
        
        item_values = self.tree.item(selected[0])['values']
        batch_id = item_values[0]
        current_status = item_values[3]
        if "Ожидает приема" in current_status:
            database.accept_batch_at_stage(int(batch_id))
            self.refresh_data()
        else:
            waste = simpledialog.askinteger("Отчет", "Брак/Потери:", parent=self.root, minvalue=0)
            if waste is not None:
                database.send_batch_to_next(int(batch_id), self.current_stage_id, waste)
                self.refresh_data()

    def open_receive_dialog(self):
        win = tk.Toplevel(self.root)
        win.title("Приемка сырья")
        win.geometry("400x350")
        tk.Label(win, text="Поступление сырья", font=("Arial", 12, "bold")).pack(pady=10)
        tk.Label(win, text="Название:").pack(padx=20, anchor="w")
        combo_name = ttk.Combobox(win, values=database.fetch_material_names())
        combo_name.pack(fill=tk.X, padx=20, pady=5)
        tk.Label(win, text="Количество:").pack(padx=20, anchor="w")
        entry_qty = ttk.Entry(win)
        entry_qty.pack(fill=tk.X, padx=20, pady=5)
        tk.Label(win, text="Ед. изм:").pack(padx=20, anchor="w")
        combo_unit = ttk.Combobox(win, values=["кг", "м", "шт", "рулон"])
        combo_unit.set("кг")
        combo_unit.pack(fill=tk.X, padx=20, pady=5)
        
        def save():
            try:
                qty = float(entry_qty.get().replace(',', '.'))
                name = combo_name.get()
                if name.strip() and database.add_incoming_material(name, qty, combo_unit.get()):
                    self.refresh_data() 
                    win.destroy()
            except:
                messagebox.showerror("Ошибка", "Введите корректное число")
                
        tk.Button(win, text="СОХРАНИТЬ", bg="#16a34a", fg="white", command=save).pack(pady=20, fill=tk.X, padx=20)