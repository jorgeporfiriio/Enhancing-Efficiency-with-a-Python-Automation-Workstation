import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
import os
import importlib.util
import subprocess
import threading
import json
import datetime
import glob
from pathlib import Path
import logging


ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class AutomationManager:
    def __init__(self):
        self.automations_folder = r"C:\Users\s.jorge.neto\Documents"
        self.config_file = "automation_config.json"  #olhar essa merda aqui para extrair em excel 
        self.logs_folder = "logs"
        self.setup_directories()
        self.load_config()
        
    def setup_directories(self):
        """Cria as pastas necessárias se não existirem"""
        os.makedirs(self.automations_folder, exist_ok=True)
        os.makedirs(self.logs_folder, exist_ok=True)
        
    def load_config(self):
        """Carrega a configuração do arquivo JSON"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        else:
            self.config = {}
            
    def save_config(self):
        """Salva a configuração no arquivo JSON"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=4)
            
    def get_automation_files(self):
        """Retorna lista de arquivos .py na pasta de automações"""
        return glob.glob(os.path.join(self.automations_folder, "*.py"))
    
    def get_automation_info(self, file_path):
        """Obtém informações sobre uma automação"""
        file_name = os.path.basename(file_path)
        automation_name = os.path.splitext(file_name)[0]
        
   
        info = {
            'name': automation_name,
            'file_path': file_path,
            'last_execution': self.config.get(automation_name, {}).get('last_execution', 'Nunca'),
            'execution_time': self.config.get(automation_name, {}).get('execution_time', 'N/A'),
            'status': self.config.get(automation_name, {}).get('status', 'unknown'),
            'triggers': self.config.get(automation_name, {}).get('triggers', [])
        }
        return info
    
    def execute_automation(self, file_path, automation_name):
        """Executa uma automação em thread separada"""
        def run_automation():
            start_time = datetime.datetime.now()
            log_file = os.path.join(self.logs_folder, f"{automation_name}_{start_time.strftime('%Y%m%d_%H%M%S')}.log")
            
         
            logging.basicConfig(
                filename=log_file,
                level=logging.INFO,
                format='%(asctime)s - %(levelname)s - %(message)s'
            )
            
            try:
               
                result = subprocess.run(['python', file_path], 
                                      capture_output=True, 
                                      text=True, 
                                      timeout=3600)  
                
                end_time = datetime.datetime.now()
                execution_time = str(end_time - start_time).split('.')[0]
                
                
                if result.returncode == 0:
                    status = 'success'
                    logging.info(f"Automação executada com sucesso em {execution_time}")
                else:
                    status = 'error'
                    logging.error(f"Erro na execução: {result.stderr}")
                
                
                if automation_name not in self.config:
                    self.config[automation_name] = {}
                
                self.config[automation_name].update({
                    'last_execution': end_time.strftime('%Y-%m-%d %H:%M:%S'),
                    'execution_time': execution_time,
                    'status': status,
                    'log_file': log_file
                })
                self.save_config()
                
            except subprocess.TimeoutExpired:
                status = 'error'
                logging.error("Automação expirou (timeout)")
            except Exception as e:
                status = 'error'
                logging.error(f"Erro inesperado: {str(e)}")
            
            
            self.app.update_automation_list()
            
        
        thread = threading.Thread(target=run_automation)
        thread.daemon = True
        thread.start()

class SettingsWindow(ctk.CTkToplevel):
    def __init__(self, parent, automation_name, config_manager):
        super().__init__(parent)
        self.automation_name = automation_name
        self.config_manager = config_manager
        
        self.title(f"Configurações - {automation_name}")
        self.geometry("500x400")
        self.resizable(True, True)
        
        self.setup_ui()
        self.load_settings()
        
    def setup_ui(self):
        """Configura a interface do settings"""
        
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        
        triggers_label = ctk.CTkLabel(main_frame, text="Gatilhos de Execução", font=("Arial", 14, "bold"))
        triggers_label.pack(pady=(10, 5))
        
        
        self.triggers_frame = ctk.CTkScrollableFrame(main_frame, height=150)
        self.triggers_frame.pack(fill="x", padx=5, pady=5)
        
        
        add_trigger_btn = ctk.CTkButton(main_frame, text="+ Adicionar Gatilho", command=self.add_trigger)
        add_trigger_btn.pack(pady=5)
        
       
        settings_label = ctk.CTkLabel(main_frame, text="Configurações Adicionais", font=("Arial", 14, "bold"))
        settings_label.pack(pady=(20, 5))
        
     
        timeout_frame = ctk.CTkFrame(main_frame)
        timeout_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(timeout_frame, text="Timeout (minutos):").pack(side="left", padx=5)
        self.timeout_var = ctk.StringVar(value="60")
        timeout_entry = ctk.CTkEntry(timeout_frame, textvariable=self.timeout_var, width=80)
        timeout_entry.pack(side="left", padx=5)
        
        
        button_frame = ctk.CTkFrame(main_frame)
        button_frame.pack(fill="x", pady=20)
        
        save_btn = ctk.CTkButton(button_frame, text="Salvar", command=self.save_settings)
        save_btn.pack(side="right", padx=5)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Cancelar", command=self.destroy, fg_color="gray")
        cancel_btn.pack(side="right", padx=5)
    
    def add_trigger(self):
        """Adiciona um novo gatilho à lista"""
        trigger_frame = ctk.CTkFrame(self.triggers_frame)
        trigger_frame.pack(fill="x", pady=2)
        
        
        trigger_type = ctk.CTkComboBox(trigger_frame, 
                                     values=["Horário Fixo", "Intervalo", "Dia da Semana", "Ao Iniciar"],
                                     width=120)
        trigger_type.pack(side="left", padx=2)
        
        
        config_entry = ctk.CTkEntry(trigger_frame, placeholder_text="Ex: 14:30, 60, segunda")
        config_entry.pack(side="left", padx=2, fill="x", expand=True)
        
        
        remove_btn = ctk.CTkButton(trigger_frame, text="×", width=30, command=lambda: trigger_frame.destroy())
        remove_btn.pack(side="left", padx=2)
    
    def load_settings(self):
        """Carrega as configurações existentes"""
        automation_config = self.config_manager.config.get(self.automation_name, {})
        triggers = automation_config.get('triggers', [])
        
        
        for trigger in triggers:
            self.add_existing_trigger(trigger)
    
    def add_existing_trigger(self, trigger):
        """Adiciona um gatilho existente à interface"""
        trigger_frame = ctk.CTkFrame(self.triggers_frame)
        trigger_frame.pack(fill="x", pady=2)
        
        trigger_type = ctk.CTkComboBox(trigger_frame, 
                                     values=["Horário Fixo", "Intervalo", "Dia da Semana", "Ao Iniciar"],
                                     width=120)
        trigger_type.set(trigger.get('type', 'Horário Fixo'))
        trigger_type.pack(side="left", padx=2)
        
        config_entry = ctk.CTkEntry(trigger_frame, placeholder_text="Ex: 14:30, 60, segunda")
        config_entry.insert(0, trigger.get('config', ''))
        config_entry.pack(side="left", padx=2, fill="x", expand=True)
        
        remove_btn = ctk.CTkButton(trigger_frame, text="×", width=30, command=lambda: trigger_frame.destroy())
        remove_btn.pack(side="left", padx=2)
    
    def save_settings(self):
        """Salva as configurações"""
        triggers = []
        
        
        for widget in self.triggers_frame.winfo_children():
            if isinstance(widget, ctk.CTkFrame):
                children = widget.winfo_children()
                if len(children) >= 2:
                    trigger_type = children[0].get()
                    config = children[1].get()
                    triggers.append({'type': trigger_type, 'config': config})
        
        
        if self.automation_name not in self.config_manager.config:
            self.config_manager.config[self.automation_name] = {}
        
        self.config_manager.config[self.automation_name]['triggers'] = triggers
        self.config_manager.config[self.automation_name]['timeout'] = self.timeout_var.get()
        self.config_manager.save_config()
        
        messagebox.showinfo("Sucesso", "Configurações salvas com sucesso!")
        self.destroy()

class LogsWindow(ctk.CTkToplevel):
    def __init__(self, parent, automation_name, config_manager):
        super().__init__(parent)
        self.automation_name = automation_name
        self.config_manager = config_manager
        
        self.title(f"Logs - {automation_name}")
        self.geometry("700x500")
        self.resizable(True, True)
        
        self.setup_ui()
        self.load_logs()
        
    def setup_ui(self):
        """Configura a interface de logs"""
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        
        controls_frame = ctk.CTkFrame(main_frame)
        controls_frame.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(controls_frame, text="Selecionar Log:").pack(side="left", padx=5)
        
        self.log_files = self.get_log_files()
        self.log_var = ctk.StringVar()
        self.log_combo = ctk.CTkComboBox(controls_frame, 
                                       values=self.log_files,
                                       variable=self.log_var,
                                       command=self.load_selected_log)
        self.log_combo.pack(side="left", padx=5, fill="x", expand=True)
        
        
        self.log_text = ctk.CTkTextbox(main_frame, wrap="word")
        self.log_text.pack(fill="both", expand=True)
        
       
        button_frame = ctk.CTkFrame(main_frame)
        button_frame.pack(fill="x", pady=10)
        
        export_btn = ctk.CTkButton(button_frame, text="Exportar Log", command=self.export_log)
        export_btn.pack(side="right", padx=5)
        
        close_btn = ctk.CTkButton(button_frame, text="Fechar", command=self.destroy, fg_color="gray")
        close_btn.pack(side="right", padx=5)
    
    def get_log_files(self):
        """Obtém lista de arquivos de log"""
        logs = []
        automation_config = self.config_manager.config.get(self.automation_name, {})
        
        
        if 'log_file' in automation_config and os.path.exists(automation_config['log_file']):
            logs.append(f"Última execução: {os.path.basename(automation_config['log_file'])}")
        
     
        log_pattern = os.path.join(self.config_manager.logs_folder, f"{self.automation_name}_*.log")
        for log_file in glob.glob(log_pattern):
            logs.append(os.path.basename(log_file))
        
        return logs if logs else ["Nenhum log disponível"]
    
    def load_logs(self):
        """Carrega os logs"""
        if self.log_files[0] != "Nenhum log disponível":
            self.log_combo.set(self.log_files[0])
            self.load_selected_log()
    
    def load_selected_log(self, choice=None):
        """Carrega o log selecionado"""
        if not choice or choice == "Nenhum log disponível":
            return
            
       
        if choice.startswith("Última execução: "):
            filename = choice.split(": ")[1]
        else:
            filename = choice
            
        log_path = os.path.join(self.config_manager.logs_folder, filename)
        
        try:
            with open(log_path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.log_text.delete("1.0", "end")
            self.log_text.insert("1.0", content)
        except Exception as e:
            self.log_text.delete("1.0", "end")
            self.log_text.insert("1.0", f"Erro ao carregar log: {str(e)}")
    
    def export_log(self):
        """Exporta o log atual"""
       
        messagebox.showinfo("Exportar", "Funcionalidade de exportação em desenvolvimento")

class AutomationWorkspace(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Gestão de Automações")
        self.geometry("1200x700")
        self.minsize(1000, 600)
        
        self.config_manager = AutomationManager()
        self.config_manager.app = self
        
        self.setup_ui()
        self.update_automation_list()
        
    def setup_ui(self):
        """Configura a interface principal"""
    
        header_frame = ctk.CTkFrame(self, height=60)
        header_frame.pack(fill="x", padx=10, pady=10)
        header_frame.pack_propagate(False)
        
        title_label = ctk.CTkLabel(header_frame, text="Workspace de Automações", 
                                 font=("Arial", 20, "bold"))
        title_label.pack(side="left", padx=20, pady=10)
        
       
        download_logs_btn = ctk.CTkButton(header_frame, text="📥 Baixar Todos os Logs", 
                                        command=self.download_all_logs)
        download_logs_btn.pack(side="right", padx=20, pady=10)
        
      
        refresh_btn = ctk.CTkButton(header_frame, text="🔄 Atualizar", 
                                  command=self.update_automation_list)
        refresh_btn.pack(side="right", padx=5, pady=10)
        
       
        table_frame = ctk.CTkFrame(self)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
      
        header_columns = ["", "Nome do Processo", "Última Execução", "Tempo de Execução", "Ações"]
        for i, column in enumerate(header_columns):
            label = ctk.CTkLabel(table_frame, text=column, font=("Arial", 12, "bold"))
            label.grid(row=0, column=i, padx=5, pady=10, sticky="ew")
        
   
        for i in range(5):
            table_frame.grid_columnconfigure(i, weight=1)
        

        self.rows_frame = ctk.CTkScrollableFrame(table_frame, height=400)
        self.rows_frame.grid(row=1, column=0, columnspan=5, sticky="nsew", padx=5, pady=5)
        table_frame.grid_rowconfigure(1, weight=1)
        
    def update_automation_list(self):
        """Atualiza a lista de automações"""
        
        for widget in self.rows_frame.winfo_children():
            widget.destroy()
        
       
        automation_files = self.config_manager.get_automation_files()
        
        if not automation_files:
           
            empty_label = ctk.CTkLabel(self.rows_frame, 
                                     text="Nenhuma automação encontrada. Adicione arquivos .py na pasta 'automations'",
                                     font=("Arial", 14))
            empty_label.pack(pady=50)
            return
        
       
        for i, file_path in enumerate(automation_files):
            self.add_automation_row(i, file_path)
    
    def add_automation_row(self, row_index, file_path):
        """Adiciona uma linha de automação à tabela"""
        info = self.config_manager.get_automation_info(file_path)
        
    
        row_frame = ctk.CTkFrame(self.rows_frame)
        row_frame.pack(fill="x", pady=2)
        
     
        status_icon = "🔴"  
        if info['status'] == 'success':
            status_icon = "🟢"
        elif info['status'] == 'error':
            status_icon = "🔴"
        elif info['status'] == 'running':
            status_icon = "🟡"
        
        status_label = ctk.CTkLabel(row_frame, text=status_icon, font=("Arial", 14))
        status_label.grid(row=0, column=0, padx=10, pady=10)
        
        
        name_label = ctk.CTkLabel(row_frame, text=info['name'], font=("Arial", 12))
        name_label.grid(row=0, column=1, padx=5, pady=10, sticky="w")
        
       
        last_exec_label = ctk.CTkLabel(row_frame, text=info['last_execution'], font=("Arial", 12))
        last_exec_label.grid(row=0, column=2, padx=5, pady=10)
        
      
        time_label = ctk.CTkLabel(row_frame, text=info['execution_time'], font=("Arial", 12))
        time_label.grid(row=0, column=3, padx=5, pady=10)
        
      
        button_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
        button_frame.grid(row=0, column=4, padx=5, pady=5)
        
      
        play_btn = ctk.CTkButton(button_frame, text="▶ Executar", width=80,
                               command=lambda: self.execute_automation(file_path, info['name']))
        play_btn.pack(side="left", padx=2)
        
      
        settings_btn = ctk.CTkButton(button_frame, text="⚙ Config", width=80,
                                   command=lambda: self.open_settings(info['name']))
        settings_btn.pack(side="left", padx=2)
        
    
        logs_btn = ctk.CTkButton(button_frame, text="📋 Logs", width=80,
                               command=lambda: self.open_logs(info['name']))
        logs_btn.pack(side="left", padx=2)
        
        
        for i in range(5):
            row_frame.grid_columnconfigure(i, weight=1)
    
    def execute_automation(self, file_path, automation_name):
        """Executa uma automação"""
       
        if automation_name not in self.config_manager.config:
            self.config_manager.config[automation_name] = {}
        self.config_manager.config[automation_name]['status'] = 'running'
        self.config_manager.save_config()
        
        self.update_automation_list()
        self.config_manager.execute_automation(file_path, automation_name)
        
    def open_settings(self, automation_name):
        """Abre janela de configurações"""
        SettingsWindow(self, automation_name, self.config_manager)
    
    def open_logs(self, automation_name):
        """Abre janela de logs"""
        LogsWindow(self, automation_name, self.config_manager)
    
    def download_all_logs(self):
        """Baixa todos os logs das automações"""
       
        messagebox.showinfo("Download", "Funcionalidade de download em desenvolvimento")

if __name__ == "__main__":
    app = AutomationWorkspace()
    app.mainloop()