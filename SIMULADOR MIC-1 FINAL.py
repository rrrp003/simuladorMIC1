import tkinter as tk
from tkinter import ttk, font, filedialog, messagebox

# =====================================================================
# 1. COMPONENTES DE HARDWARE DA MICROARQUITETURA
# =====================================================================

class ULA:
    def __init__(self):
        self.n = False  
        self.z = False  

    def executar(self, a, b, controle, lshift=False):
        if controle == "ADD": res_alu = a + b
        elif controle == "AND": res_alu = a & b
        elif controle == "INV_A": res_alu = ~a
        elif controle == "INV_B": res_alu = ~b
        elif controle == "PASS_A": res_alu = a
        elif controle == "PASS_B": res_alu = b
        else: res_alu = 0
        
        res_alu = res_alu & 0xFFFF
        self.z = (res_alu == 0)
        self.n = (res_alu & 0x8000) != 0
        
        if lshift: res_final = (res_alu << 1) & 0xFFFF
        else: res_final = res_alu
            
        return res_final

class CacheL1:
    def __init__(self, ram):
        self.ram = ram
        self.linhas = [{'tag': None, 'dado': 0} for _ in range(16)]
        self.hits = 0
        self.misses = 0

    def read(self, endereco):
        idx = endereco % 16
        tag = endereco // 16
        if self.linhas[idx]['tag'] == tag:
            self.hits += 1
            return self.linhas[idx]['dado']
        self.misses += 1
        dado = self.ram[endereco]
        self.linhas[idx] = {'tag': tag, 'dado': dado}
        return dado

    def write(self, endereco, valor):
        idx = endereco % 16
        tag = endereco // 16
        self.linhas[idx] = {'tag': tag, 'dado': valor}
        self.ram[endereco] = valor

    def reset(self):
        self.linhas = [{'tag': None, 'dado': 0} for _ in range(16)]
        self.hits = 0; self.misses = 0

# =====================================================================
# 2. A PLACA-MÃE (DATAPATH E CONTROLE)
# =====================================================================

class MIC1Simulator:
    def __init__(self):
        self.tamanhoDaMemoria = 4096
        self.memoria = [0] * self.tamanhoDaMemoria
        self.ula = ULA()
        self.cache = CacheL1(self.memoria)

        self.pc = 0; self.ac = 0; self.sp = self.tamanhoDaMemoria - 1 
        self.mar = 0; self.mbr = 0; self.ir = 0 
        self.mpc = 0; self.tir = 0; self.a = 0     
        
        self.amask = 0x0FFF; self.smask = 0x00FF
        self.rodando = False 

        # Estatísticas
        self.ciclos_clock = 0
        self.instrucoes_executadas = 0

    def rd(self):
        self.mar = self.mar & self.amask
        self.mbr = self.cache.read(self.mar)

    def wr(self):
        self.mar = self.mar & self.amask
        self.cache.write(self.mar, self.mbr)

    def run_micro_step(self):
        self.ciclos_clock += 1
        mpc = self.mpc
        
        if mpc == 0:
            self.mar = self.ula.executar(0, self.pc, "PASS_B")
            self.rd(); return 1
        elif mpc == 1:
            self.pc = self.ula.executar(self.pc, 1, "ADD")
            self.rd(); return 2
        elif mpc == 2:
            self.ir = self.ula.executar(0, self.mbr, "PASS_B")
            if self.ir == 0xFFFF: 
                self.rodando = False; return 2
            if self.ula.n: return 28
            return 3
        elif mpc == 3:
            soma = self.ula.executar(self.ir, self.ir, "ADD")
            self.tir = self.ula.executar(soma, 0, "PASS_A", lshift=True)
            if self.ula.n: return 19
            return 4
        elif mpc == 4:
            self.tir = self.ula.executar(self.tir, 0, "PASS_A", lshift=True)
            if self.ula.n: return 11
            return 5
        elif mpc == 5:
            self.ula.executar(self.tir, 0, "PASS_A") 
            if self.ula.n: return 9
            return 6
        elif mpc == 6:
            self.mar = self.ula.executar(0, self.ir, "PASS_B")
            self.rd(); return 7
        elif mpc == 7:
            self.rd(); return 8
        elif mpc == 8:
            self.ac = self.ula.executar(0, self.mbr, "PASS_B")
            return 0
        elif mpc == 9:
            self.mar = self.ula.executar(0, self.ir, "PASS_B")
            self.mbr = self.ula.executar(0, self.ac, "PASS_B")
            self.wr(); return 10
        elif mpc == 10:
            self.wr(); return 0
        elif mpc == 11:
            self.ula.executar(self.tir, 0, "PASS_A")
            if self.ula.n: return 15
            return 12
        elif mpc == 12:
            self.mar = self.ula.executar(0, self.ir, "PASS_B")
            self.rd(); return 13
        elif mpc == 13:
            self.rd(); return 14
        elif mpc == 14:
            self.ac = self.ula.executar(self.mbr, self.ac, "ADD")
            return 0
        elif mpc == 15:
            self.mar = self.ula.executar(0, self.ir, "PASS_B")
            self.rd(); return 16
        elif mpc == 16:
            self.ac = self.ula.executar(self.ac, 1, "ADD")
            self.rd(); return 17
        elif mpc == 17:
            self.a = self.ula.executar(0, self.mbr, "INV_B")
            return 18
        elif mpc == 18:
            self.ac = self.ula.executar(self.ac, self.a, "ADD")
            return 0
        elif mpc == 19:
            self.tir = self.ula.executar(self.tir, 0, "PASS_A", lshift=True)
            if self.ula.n: return 25
            return 20
        elif mpc == 20:
            self.ula.executar(self.tir, 0, "PASS_A")
            if self.ula.n: return 23
            return 21
        elif mpc == 21: 
            self.ula.executar(self.ac, 0, "PASS_A")
            if self.ula.n: return 0
            return 22
        elif mpc == 22:
            self.pc = self.ula.executar(self.ir, self.amask, "AND")
            return 0
        elif mpc == 23: 
            self.ula.executar(self.ac, 0, "PASS_A")
            if self.ula.z: return 22
            return 24
        elif mpc == 24: return 0
        elif mpc == 25:
            self.ula.executar(self.tir, 0, "PASS_A")
            if self.ula.n: return 27
            return 26
        elif mpc == 26: 
            self.pc = self.ula.executar(self.ir, self.amask, "AND")
            return 0
        elif mpc == 27: 
            self.ac = self.ula.executar(self.ir, self.amask, "AND")
            return 0
        elif mpc == 28:
            soma = self.ula.executar(self.ir, self.ir, "ADD")
            self.tir = self.ula.executar(soma, 0, "PASS_A", lshift=True)
            if self.ula.n: return 40
            return 29
        elif mpc == 29:
            self.tir = self.ula.executar(self.tir, 0, "PASS_A", lshift=True)
            if self.ula.n: return 35
            return 30
        elif mpc == 30:
            self.ula.executar(self.tir, 0, "PASS_A")
            if self.ula.n: return 33
            return 31
        elif mpc == 31: 
            self.a = self.ula.executar(self.ir, self.sp, "ADD")
            return 32
        elif mpc == 32: 
            self.mar = self.ula.executar(self.a, 0, "PASS_A")
            self.rd(); return 7
        elif mpc == 33: 
            self.a = self.ula.executar(self.ir, self.sp, "ADD")
            return 34
        elif mpc == 34: 
            self.mar = self.ula.executar(self.a, 0, "PASS_A")
            self.mbr = self.ula.executar(self.ac, 0, "PASS_A")
            self.wr(); return 10
        elif mpc == 35:
            self.ula.executar(self.tir, 0, "PASS_A")
            if self.ula.n: return 38
            return 36
        elif mpc == 36: 
            self.a = self.ula.executar(self.ir, self.sp, "ADD")
            return 37
        elif mpc == 37: 
            self.mar = self.ula.executar(self.a, 0, "PASS_A")
            self.rd(); return 13
        elif mpc == 38: 
            self.a = self.ula.executar(self.ir, self.sp, "ADD")
            return 39
        elif mpc == 39:
            self.mar = self.ula.executar(self.a, 0, "PASS_A")
            self.rd(); return 16
        elif mpc == 40:
            self.tir = self.ula.executar(self.tir, 0, "PASS_A", lshift=True)
            if self.ula.n: return 46
            return 41
        elif mpc == 41:
            self.ula.executar(self.tir, 0, "PASS_A")
            if self.ula.n: return 44
            return 42
        elif mpc == 42: 
            self.ula.executar(self.ac, 0, "PASS_A")
            if self.ula.n: return 22 
            return 43
        elif mpc == 43: return 0
        elif mpc == 44: 
            self.ula.executar(self.ac, 0, "PASS_A")
            if self.ula.z: return 0
            return 45
        elif mpc == 45: 
            self.pc = self.ula.executar(self.ir, self.amask, "AND")
            return 0
        elif mpc == 46:
            self.tir = self.ula.executar(self.tir, 0, "PASS_A", lshift=True)
            if self.ula.n: return 50
            return 47
        elif mpc == 47: 
            self.sp = self.ula.executar(self.sp, 0xFFFF, "ADD") 
            return 48
        elif mpc == 48:
            self.mar = self.ula.executar(self.sp, 0, "PASS_A")
            self.mbr = self.ula.executar(self.pc, 0, "PASS_A")
            self.wr(); return 49
        elif mpc == 49: 
            self.pc = self.ula.executar(self.ir, self.amask, "AND")
            self.wr(); return 0
        elif mpc == 50:
            self.tir = self.ula.executar(self.tir, 0, "PASS_A", lshift=True)
            if self.ula.n: return 65
            return 51
        elif mpc == 51:
            self.tir = self.ula.executar(self.tir, 0, "PASS_A", lshift=True)
            if self.ula.n: return 59
            return 52
        elif mpc == 52:
            self.ula.executar(self.tir, 0, "PASS_A")
            if self.ula.n: return 56
            return 53
        elif mpc == 53: 
            self.mar = self.ula.executar(self.ac, 0, "PASS_A")
            self.rd(); return 54
        elif mpc == 54:
            self.sp = self.ula.executar(self.sp, 0xFFFF, "ADD")
            self.rd(); return 55
        elif mpc == 55:
            self.mar = self.ula.executar(self.sp, 0, "PASS_A")
            self.wr(); return 10
        elif mpc == 56: 
            self.mar = self.ula.executar(self.sp, 0, "PASS_A")
            self.sp = self.ula.executar(self.sp, 1, "ADD")
            self.rd(); return 57
        elif mpc == 57:
            self.rd(); return 58
        elif mpc == 58:
            self.mar = self.ula.executar(self.ac, 0, "PASS_A")
            self.wr(); return 10
        elif mpc == 59:
            self.ula.executar(self.tir, 0, "PASS_A")
            if self.ula.n: return 62
            return 60
        elif mpc == 60: 
            self.sp = self.ula.executar(self.sp, 0xFFFF, "ADD")
            return 61
        elif mpc == 61: 
            self.mar = self.ula.executar(self.sp, 0, "PASS_A")
            self.mbr = self.ula.executar(self.ac, 0, "PASS_A")
            self.wr(); return 10
        elif mpc == 62: 
            self.mar = self.ula.executar(self.sp, 0, "PASS_A")
            self.sp = self.ula.executar(self.sp, 1, "ADD")
            self.rd(); return 63
        elif mpc == 63:
            self.rd(); return 64
        elif mpc == 64:
            self.ac = self.ula.executar(self.mbr, 0, "PASS_A")
            return 0
        elif mpc == 65:
            self.tir = self.ula.executar(self.tir, 0, "PASS_A", lshift=True)
            if self.ula.n: return 73
            return 66
        elif mpc == 66:
            self.ula.executar(self.tir, 0, "PASS_A")
            if self.ula.n: return 70
            return 67
        elif mpc == 67: 
            self.mar = self.ula.executar(self.sp, 0, "PASS_A")
            self.sp = self.ula.executar(self.sp, 1, "ADD")
            self.rd(); return 68
        elif mpc == 68:
            self.rd(); return 69
        elif mpc == 69:
            self.pc = self.ula.executar(self.mbr, 0, "PASS_A")
            return 0
        elif mpc == 70: 
            self.a = self.ula.executar(self.ac, 0, "PASS_A")
            return 71
        elif mpc == 71:
            self.ac = self.ula.executar(self.sp, 0, "PASS_A")
            return 72
        elif mpc == 72:
            self.sp = self.ula.executar(self.a, 0, "PASS_A")
            return 0
        elif mpc == 73:
            self.ula.executar(self.tir, 0, "PASS_A")
            if self.ula.n: return 76
            return 74
        elif mpc == 74: 
            self.a = self.ula.executar(self.ir, self.smask, "AND")
            return 75
        elif mpc == 75: 
            self.sp = self.ula.executar(self.sp, self.a, "ADD")
            return 0
        elif mpc == 76: 
            self.a = self.ula.executar(self.ir, self.smask, "AND")
            return 77
        elif mpc == 77:
            self.a = self.ula.executar(self.a, 0, "INV_A")
            return 78
        elif mpc == 78: 
            self.a = self.ula.executar(self.a, 1, "ADD")
            return 75

        raise NotImplementedError(f"Estado MPC {mpc} não mapeado.")

    def run_step(self):
        if not self.rodando: return False
        rodou_algo = False
        while self.rodando:
            self.mpc = self.run_micro_step()
            rodou_algo = True
            if self.mpc == 0: 
                self.instrucoes_executadas += 1
                break
        return rodou_algo

    def load_program(self, programa):
        self.memoria = [0] * self.tamanhoDaMemoria
        self.cache.ram = self.memoria
        for addr, valor in enumerate(programa):
            self.memoria[addr] = valor & 0xFFFF
        self.reset()
        
    def reset(self):
        self.pc = 0; self.ac = 0; self.sp = self.tamanhoDaMemoria - 1
        self.mar = 0; self.mbr = 0; self.ir = 0; self.mpc = 0
        self.tir = 0; self.a = 0
        self.cache.reset()
        self.ula.n = False; self.ula.z = False
        self.ciclos_clock = 0
        self.instrucoes_executadas = 0
        self.rodando = True

# =====================================================================
# 3. FRONTEND (INTERFACE MODERNIZADA)
# =====================================================================

class Mic1ViewerRunner:
    def __init__(self, root):
        self.root = root
        self.root.title("Simulador MIC-1 - Dashboard")
        self.root.geometry("1150x760") 
        self.root.configure(bg="#e9ecef")
        
        # Tema nativo mais limpo
        style = ttk.Style()
        if "clam" in style.theme_names():
            style.theme_use("clam")
            
        self.backend = MIC1Simulator()
        self.is_running = False
        self.code_font = font.Font(family="Consolas", size=11)

        # TOPO
        top_frame = tk.Frame(root, bg="#343a40", pady=15)
        top_frame.pack(fill=tk.X)
        btn_load = tk.Button(top_frame, text="📂 Carregar Arquivo", font=("Segoe UI", 11, "bold"), 
                             bg="#4dabf7", fg="white", activebackground="#3bc9db", 
                             relief=tk.FLAT, padx=15, pady=5, command=self.load_file)
        btn_load.pack(side=tk.LEFT, padx=20)
        
        self.header_lbl = tk.Label(top_frame, text="MIC-1 Microprogramado", font=("Segoe UI", 16, "bold"), bg="#343a40", fg="white")
        self.header_lbl.pack(side=tk.RIGHT, padx=20)

        # CENTRO
        self.main_pane = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
        self.main_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Esquerda (Código)
        self.left_frame = ttk.Frame(self.main_pane)
        self.main_pane.add(self.left_frame, weight=1)
        self.code_view = tk.Text(self.left_frame, font=self.code_font, bg="#f8f9fa", fg="#212529", 
                                 wrap="none", cursor="arrow", relief=tk.FLAT, padx=10, pady=10)
        self.code_view.pack(fill=tk.BOTH, expand=True)

        # Direita (Registradores e Stats organizados)
        self.right_frame = ttk.Frame(self.main_pane)
        self.main_pane.add(self.right_frame, weight=1)
        self.setup_dashboard()

        # RODAPÉ
        self.bottom_frame = tk.Frame(root, bg="#dee2e6", pady=10)
        self.bottom_frame.pack(side=tk.BOTTOM, fill=tk.X)
        self.setup_controls()

    def setup_dashboard(self):
        self.reg_labels = {}
        
        # Grupo 1: Macroarquitetura
        lf_macro = ttk.LabelFrame(self.right_frame, text=" Macroarquitetura (Visível) ")
        lf_macro.pack(fill=tk.X, padx=10, pady=5, ipadx=5, ipady=5)
        self.create_reg_grid(lf_macro, ["PC", "AC", "SP", "MAR", "MBR", "IR"])

        # Grupo 2: Microarquitetura
        lf_micro = ttk.LabelFrame(self.right_frame, text=" Microarquitetura (Invisível) ")
        lf_micro.pack(fill=tk.X, padx=10, pady=5, ipadx=5, ipady=5)
        self.create_reg_grid(lf_micro, ["MPC", "TIR", "A", "Flags"])

        # Grupo 3: Estatísticas
        lf_stats = ttk.LabelFrame(self.right_frame, text=" Desempenho ")
        lf_stats.pack(fill=tk.X, padx=10, pady=5, ipadx=5, ipady=5)
        self.create_reg_grid(lf_stats, ["Ciclos de Clock", "Instruções Exec.", "Cache Hits", "Cache Misses"])

    def create_reg_grid(self, parent, campos):
        for i, campo in enumerate(campos):
            tk.Label(parent, text=f"{campo}:", font=("Segoe UI", 10, "bold"), fg="#495057").grid(row=i//2, column=(i%2)*2, sticky="e", padx=(10, 5), pady=5)
            val = tk.Label(parent, text="---", font=("Consolas", 11), bg="white", fg="#0b7285", width=14, relief=tk.SOLID, borderwidth=1)
            val.grid(row=i//2, column=(i%2)*2 + 1, sticky="w", padx=(0, 15), pady=5)
            self.reg_labels[campo] = val

    def montar_e_carregar(self, texto):
        opcodes = {
            'LODD': 0x0, 'STOD': 0x1, 'ADDD': 0x2, 'SUBD': 0x3,
            'JPOS': 0x4, 'JZER': 0x5, 'JUMP': 0x6, 'LOCO': 0x7,
            'LODL': 0x8, 'STOL': 0x9, 'ADDL': 0xA, 'SUBL': 0xB,
            'JNEG': 0xC, 'JNZE': 0xD, 'CALL': 0xE
        }
        opcodes_f = {
            'PSHI': 0xF000, 'POPI': 0xF200, 'PUSH': 0xF400, 'POP': 0xF600,
            'RETN': 0xF800, 'SWAP': 0xFA00, 'INSP': 0xFC00, 'DESP': 0xFE00
        }
        
        labels = {}; linhas_limpas = []; pc_temp = 0
        for linha in texto.split('\n'):
            if '/' in linha: linha = linha.split('/')[0]
            linha = linha.strip()
            if not linha: continue
            
            if ':' in linha:
                partes_label = linha.split(':', 1)
                labels[partes_label[0].strip()] = pc_temp
                linha = partes_label[1].strip()
                if not linha: continue
            
            linhas_limpas.append(linha)
            pc_temp += 1

        programa_binario = []
        try:
            for linha in linhas_limpas:
                partes = linha.split()
                instr = partes[0].upper()
                
                if instr == 'HALT':
                    programa_binario.append(0xFFFF)
                elif instr in opcodes:
                    operando = 0
                    if len(partes) > 1:
                        arg = partes[1]
                        if arg in labels: operando = labels[arg]
                        else:
                            try: operando = int(arg, 0) & 0x0FFF
                            except: pass 
                    programa_binario.append((opcodes[instr] << 12) | operando)
                elif instr in opcodes_f:
                    operando = 0
                    if instr in ['INSP', 'DESP'] and len(partes) > 1:
                        try: operando = int(partes[1], 0) & 0x00FF
                        except: pass
                    programa_binario.append(opcodes_f[instr] | operando)
                else:
                    try: programa_binario.append(int(instr, 0) & 0xFFFF)
                    except ValueError: raise ValueError(f"Comando desconhecido: '{instr}'")
            
            self.backend.load_program(programa_binario)
            self.atualizar_interface()
            self.console_label.config(text="Status: Programa carregado com sucesso.", fg="#2b8a3e")
        except Exception as e:
            messagebox.showerror("Erro de Montagem", str(e))

    def load_file(self):
        path = filedialog.askopenfilename(filetypes=[("Texto", "*.txt")])
        if path:
            with open(path, "r", encoding="utf-8") as f: content = f.read()
            self.code_view.delete("1.0", tk.END)
            self.code_view.insert("1.0", content)
            self.montar_e_carregar(content)

    def atualizar_interface(self):
        b = self.backend
        
        # Macro
        self.reg_labels["PC"].config(text=f"0x{b.pc:04X}")
        self.reg_labels["AC"].config(text=f"0x{b.ac:04X} ({b.ac})")
        self.reg_labels["SP"].config(text=f"0x{b.sp:04X}")
        self.reg_labels["MAR"].config(text=f"0x{b.mar:04X}")
        self.reg_labels["MBR"].config(text=f"0x{b.mbr:04X}")
        self.reg_labels["IR"].config(text=f"0x{b.ir:04X}")
        
        # Micro
        self.reg_labels["MPC"].config(text=f"{b.mpc}")
        self.reg_labels["TIR"].config(text=f"0x{b.tir:04X}")
        self.reg_labels["A"].config(text=f"0x{b.a:04X}")
        self.reg_labels["Flags"].config(text=f"Z={b.ula.z} N={b.ula.n}")
        
        # Stats
        self.reg_labels["Ciclos de Clock"].config(text=str(b.ciclos_clock))
        self.reg_labels["Instruções Exec."].config(text=str(b.instrucoes_executadas))
        self.reg_labels["Cache Hits"].config(text=str(b.cache.hits))
        self.reg_labels["Cache Misses"].config(text=str(b.cache.misses))

    def action_step(self):
        if not self.backend.rodando: 
            self.console_label.config(text="Status: Processador Parado (HALT).", fg="#c92a2a")
            return
        self.backend.run_step()
        self.atualizar_interface()

    def action_play(self):
        self.is_running = True
        self.console_label.config(text="Status: Em Execução...", fg="#0b7285")
        self.run_loop()

    def run_loop(self):
        if self.is_running:
            if self.backend.run_step():
                self.atualizar_interface()
                delay = self.speed_slider.get()
                self.root.after(int(delay), self.run_loop)
            else:
                self.is_running = False
                self.atualizar_interface()
                self.console_label.config(text="Status: Fim de Execução (HALT).", fg="#c92a2a")

    def action_pause(self): 
        self.is_running = False
        self.console_label.config(text="Status: Pausado.", fg="#e67700")

    def action_reset(self):
        self.is_running = False
        content = self.code_view.get("1.0", tk.END)
        self.montar_e_carregar(content)

    def setup_controls(self):
        c_frame = tk.Frame(self.bottom_frame, bg="#dee2e6")
        c_frame.pack(pady=5)
        
        btn_opts = {'font': ('Segoe UI', 10, 'bold'), 'relief': tk.FLAT, 'padx': 15, 'pady': 5}
        tk.Button(c_frame, text="⏹ Reset", bg="#ffc9c9", activebackground="#ffa8a8", command=self.action_reset, **btn_opts).pack(side=tk.LEFT, padx=5)
        tk.Button(c_frame, text="⏭ Passo", bg="#d8f5a2", activebackground="#c0eb75", command=self.action_step, **btn_opts).pack(side=tk.LEFT, padx=5)
        tk.Button(c_frame, text="▶ Executar", bg="#b2f2bb", activebackground="#8ce99a", command=self.action_play, **btn_opts).pack(side=tk.LEFT, padx=5)
        tk.Button(c_frame, text="⏸ Pausar", bg="#ffe8cc", activebackground="#ffd8a8", command=self.action_pause, **btn_opts).pack(side=tk.LEFT, padx=5)
        
        # O Slider de Velocidade
        tk.Label(c_frame, text="Delay (ms):", font=("Segoe UI", 10), bg="#dee2e6").pack(side=tk.LEFT, padx=(20, 5))
        self.speed_slider = tk.Scale(c_frame, from_=1000, to=10, orient=tk.HORIZONTAL, bg="#dee2e6", highlightthickness=0, length=120)
        self.speed_slider.set(200)
        self.speed_slider.pack(side=tk.LEFT)

        self.console_label = tk.Label(self.bottom_frame, text="Status: Aguardando código...", bg="#dee2e6", fg="#495057", font=("Consolas", 10, "bold"))
        self.console_label.pack(pady=5)

if __name__ == "__main__":
    root = tk.Tk()
    app = Mic1ViewerRunner(root)
    root.mainloop()