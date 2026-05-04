import customtkinter as ctk
from login import LoginWindow
from dashboard import TextileERPApp
from worker_dashboard import WorkerApp 


ctk.set_appearance_mode("dark")  
ctk.set_default_color_theme("blue")
def start_main_app(username, role):
  
    main_root = ctk.CTk()
    
    
    worker_roles = [
        'Кладовщик сырья', 
        'Мастер ткацкого цеха', 
        'Кладовщик суровья', 
        'Мастер красильного цеха', 
        'Мастер раскройного цеха', 
        'Мастер швейного цеха'
    ]

    if role in worker_roles:
        app = WorkerApp(main_root, username, role)
    else:
        app = TextileERPApp(main_root, username, role)
        
    main_root.mainloop()

if __name__ == "__main__":
  
    login_root = ctk.CTk()
    login_app = LoginWindow(login_root, on_success_callback=start_main_app)
    login_root.mainloop()