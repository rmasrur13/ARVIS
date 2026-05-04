import customtkinter as ctk
from tkinter import messagebox
import database

ctk.set_appearance_mode("dark")  
ctk.set_default_color_theme("blue")  

class LoginWindow:
    def __init__(self, root, on_success_callback):
        self.root = root
        self.on_success_callback = on_success_callback
        self.root.title("Авторизация ERP")
        self.root.geometry("400x350")
        self.root.resizable(False, False)
        self.frame = ctk.CTkFrame(master=self.root, width=320, height=280, corner_radius=15)
        self.frame.place(relx=0.5, rely=0.5, anchor=ctk.CENTER)
        self.label = ctk.CTkLabel(
            master=self.frame, text="Вход в систему", 
            font=ctk.CTkFont(family="Arial", size=20, weight="bold")
        )
        self.label.place(relx=0.5, y=40, anchor=ctk.CENTER)

        self.entry_login = ctk.CTkEntry(
            master=self.frame, width=220, placeholder_text="Логин"
        )
        self.entry_login.place(relx=0.5, y=100, anchor=ctk.CENTER)

        self.entry_pass = ctk.CTkEntry(
            master=self.frame, width=220, placeholder_text="Пароль", show="*"
        )
        self.entry_pass.place(relx=0.5, y=150, anchor=ctk.CENTER)

        self.btn_login = ctk.CTkButton(
            master=self.frame, text="ВОЙТИ", width=220, 
            corner_radius=8, command=self.check_login
        )
        self.btn_login.place(relx=0.5, y=210, anchor=ctk.CENTER)

    def check_login(self):
        login = self.entry_login.get()
        password = self.entry_pass.get()

        user = database.verify_user(login, password)
        if user:
            self.root.destroy()
            self.on_success_callback(user['username'], user['role'])
        else:
            messagebox.showerror("Ошибка", "Неверный логин или пароль!")

if __name__ == "__main__":
    app = ctk.CTk()
    login_window = LoginWindow(app, lambda u, r: print(f"Вход успешен: {u}, {r}"))
    app.mainloop()


