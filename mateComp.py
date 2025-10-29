# componentes_gui.py
# Programa con interfaz Tkinter para construir un grafo (manual/aleatorio),
# mostrar su matriz de adyacencia, visualizar el grafo y recorrer paso a paso
# la identificación de componentes conexas (DFS iterativa con pila).

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import random
import copy

# ---------- Algoritmos y utilidades ----------

def crear_matriz_vacia(n):
    return [[0]*n for _ in range(n)]

def matriz_desde_grafo(G, n):
    mat = crear_matriz_vacia(n)
    for u, v in G.edges():
        mat[u][v] = 1
        mat[v][u] = 1
    return mat

def grafo_desde_matriz(mat):
    n = len(mat)
    G = nx.Graph()
    G.add_nodes_from(range(n))
    for i in range(n):
        for j in range(i+1, n):
            if mat[i][j]:
                G.add_edge(i, j)
    return G

def generar_acciones_desde_matriz(mat):
    """
    Genera una lista de acciones que describen paso a paso
    una DFS iterativa (usando pila) sobre la matriz de adyacencia.
    Las acciones son tuplas con distintos tipos:
      ("start_component", start_node, comp_index)
      ("stack_state", stack_list_copy)
      ("pop", node)
      ("visit", node, vecinos_list)
      ("push", node_pushed)
      ("already_visited", node)
      ("end_component", comp_nodes_list)
    Se usa numeración 0-based internamente, y se convierten a 1-based para mostrar.
    """
    n = len(mat)
    visited = [False]*n
    acciones = []
    componentes = []

    for inicio in range(n):
        if not visited[inicio]:
            comp_nodes = []
            comp_index = len(componentes) + 1
            stack = [inicio]
            acciones.append(("start_component", inicio, comp_index))
            acciones.append(("stack_state", list(stack)))
            while stack:
                acciones.append(("stack_state", list(stack)))
                nodo = stack.pop()
                acciones.append(("pop", nodo))
                if visited[nodo]:
                    acciones.append(("already_visited", nodo))
                    continue
                # visitamos
                visited[nodo] = True
                comp_nodes.append(nodo)
                vecinos = [i for i in range(n) if mat[nodo][i]==1]
                acciones.append(("visit", nodo, list(vecinos)))
                # push vecinos no visitados (en orden inverso para simular comportamiento típico)
                for v in reversed(vecinos):
                    if not visited[v] and v not in stack:
                        stack.append(v)
                        acciones.append(("push", v))
            componentes.append([x for x in comp_nodes])
            acciones.append(("end_component", [x for x in comp_nodes]))
    return acciones, componentes

# ---------- Interfaz gráfica ----------

class ComponentesApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Componentes conexas - Interfaz")
        self.geometry("1050x680")
        self.resizable(False, False)

        # Estado
        self.n = None
        self.adj_mat = None
        self.G = None
        self.pos = None
        self.acciones = []
        self.action_index = 0
        self.visited_state = []
        self.stack_state = []

        # UI
        self._crear_widgets()

    def _crear_widgets(self):
        # Panel izquierdo: controles y texto
        left = ttk.Frame(self, width=360, padding=(8,8))
        left.pack(side="left", fill="y")

        btn_frame = ttk.Frame(left)
        btn_frame.pack(fill="x", pady=(0,8))

        ttk.Label(btn_frame, text="1) Especifica n (6..12):").pack(anchor="w")
        h = ttk.Frame(btn_frame)
        h.pack(fill="x", pady=4)
        self.spin_n = tk.Spinbox(h, from_=6, to=12, width=5)
        self.spin_n.pack(side="left")
        ttk.Button(h, text="Confirmar n", command=self.confirmar_n).pack(side="left", padx=6)

        ttk.Separator(left).pack(fill="x", pady=6)

        ttk.Label(left, text="2) Construir grafo:").pack(anchor="w")
        bframe = ttk.Frame(left)
        bframe.pack(fill="x", pady=4)
        ttk.Button(bframe, text="Generar aleatorio", command=self.generar_aleatorio).pack(fill="x")
        ttk.Button(bframe, text="Construir manual (agregar aristas)", command=self.construir_manual).pack(fill="x", pady=4)

        ttk.Separator(left).pack(fill="x", pady=6)

        ttk.Label(left, text="3) Mostrar / Exportar:").pack(anchor="w")
        ttk.Button(left, text="Mostrar matriz & grafo", command=self.mostrar_matriz_y_grafo).pack(fill="x", pady=4)
        ttk.Button(left, text="Preparar paso a paso", command=self.preparar_paso_a_paso).pack(fill="x")

        ttk.Separator(left).pack(fill="x", pady=6)

        ttk.Label(left, text="4) Paso a paso (control):").pack(anchor="w")
        nav = ttk.Frame(left)
        nav.pack(fill="x", pady=4)
        ttk.Button(nav, text="<< Inicio", command=self.ir_inicio).pack(side="left", padx=2)
        ttk.Button(nav, text="< Anterior", command=self.anterior_paso).pack(side="left", padx=2)
        ttk.Button(nav, text="Siguiente >", command=self.siguiente_paso).pack(side="left", padx=2)
        ttk.Button(nav, text="Fin >>", command=self.ir_fin).pack(side="left", padx=2)

        ttk.Separator(left).pack(fill="x", pady=6)

        ttk.Label(left, text="Log / Estado:").pack(anchor="w")
        self.txt_log = tk.Text(left, width=46, height=20, wrap="word")
        self.txt_log.pack(pady=4)

        # Panel derecho: gráfico
        right = ttk.Frame(self, padding=(6,6))
        right.pack(side="left", fill="both", expand=True)

        # Matriz adyacencia (arriba)
        ttk.Label(right, text="Matriz de adyacencia:").pack(anchor="w")
        self.txt_matrix = tk.Text(right, height=6, width=80)
        self.txt_matrix.pack(pady=(0,8))

        # Canvas con matplotlib
        self.fig, self.ax = plt.subplots(figsize=(6.5,5))
        plt.tight_layout()
        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        self.canvas.get_tk_widget().pack()

        # Pie de página con resumen final
        self.lbl_resumen = ttk.Label(right, text="Resumen: aún no hay componentes calculados.")
        self.lbl_resumen.pack(pady=6)

    # ---------- acciones UI ----------
    def confirmar_n(self):
        try:
            n = int(self.spin_n.get())
            if not (6 <= n <= 12):
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Ingresa un entero entre 6 y 12.")
            return
        self.n = n
        self.adj_mat = crear_matriz_vacia(self.n)
        self.G = nx.Graph()
        self.G.add_nodes_from(range(self.n))
        self.pos = nx.spring_layout(self.G, seed=42)
        self.txt_log.insert("end", f"n confirmado = {self.n}\n")
        self.actualizar_grafico([])

    def generar_aleatorio(self):
        if self.n is None:
            messagebox.showwarning("Atención", "Primero confirma n.")
            return
        p = simpledialog.askfloat("Probabilidad", "Probabilidad de arista (0..1)", minvalue=0.0, maxvalue=1.0, initialvalue=0.4)
        if p is None:
            return
        self.adj_mat = crear_matriz_vacia(self.n)
        for i in range(self.n):
            for j in range(i+1, self.n):
                if random.random() < p:
                    self.adj_mat[i][j] = 1
                    self.adj_mat[j][i] = 1
        self.G = grafo_desde_matriz(self.adj_mat)
        self.pos = nx.spring_layout(self.G, seed=42)
        self.txt_log.insert("end", f"Grafo aleatorio generado (p={p}).\n")
        self.mostrar_matriz_en_texto()

    def construir_manual(self):
        if self.n is None:
            messagebox.showwarning("Atención", "Primero confirma n.")
            return
        # Preguntar cuántas aristas
        max_aristas = self.n*(self.n-1)//2
        m = simpledialog.askinteger("Aristas", f"¿Cuántas aristas vas a ingresar? (0..{max_aristas})", minvalue=0, maxvalue=max_aristas)
        if m is None:
            return
        self.adj_mat = crear_matriz_vacia(self.n)
        cnt = 0
        while cnt < m:
            entrada = simpledialog.askstring("Arista", f"Arista {cnt+1} (formato: u v) - nodos 1..{self.n}")
            if entrada is None:
                return
            try:
                u_str, v_str = entrada.split()
                u = int(u_str)-1; v = int(v_str)-1
                if u<0 or v<0 or u>=self.n or v>=self.n or u==v:
                    messagebox.showerror("Error", "Nodos fuera de rango o bucle inválido.")
                    continue
                if self.adj_mat[u][v] == 1:
                    messagebox.showwarning("Aviso", "Arista ya ingresada.")
                    continue
                self.adj_mat[u][v] = 1
                self.adj_mat[v][u] = 1
                cnt += 1
            except Exception:
                messagebox.showerror("Error", "Formato inválido. Usa 'u v'.")
        self.G = grafo_desde_matriz(self.adj_mat)
        self.pos = nx.spring_layout(self.G, seed=42)
        self.txt_log.insert("end", f"Grafo manual creado con {m} aristas.\n")
        self.mostrar_matriz_en_texto()

    def mostrar_matriz_y_grafo(self):
        if self.adj_mat is None:
            messagebox.showwarning("Atención", "Primero construye el grafo.")
            return
        self.mostrar_matriz_en_texto()
        self.G = grafo_desde_matriz(self.adj_mat)
        self.pos = nx.spring_layout(self.G, seed=42)
        self.actualizar_grafico([])

    def mostrar_matriz_en_texto(self):
        mat = self.adj_mat
        if mat is None:
            return
        self.txt_matrix.delete("1.0", "end")
        n = len(mat)
        header = "    " + " ".join(f"{j+1:>2}" for j in range(n)) + "\n"
        self.txt_matrix.insert("end", header)
        self.txt_matrix.insert("end", "   " + "---"*n + "\n")
        for i in range(n):
            fila = " ".join(f"{val:>2}" for val in mat[i])
            self.txt_matrix.insert("end", f"{i+1:>2} | {fila}\n")

    def preparar_paso_a_paso(self):
        if self.adj_mat is None:
            messagebox.showwarning("Atención", "Primero construye el grafo.")
            return
        self.acciones, componentes = generar_acciones_desde_matriz(self.adj_mat)
        self.action_index = 0
        self.current_componentes = componentes
        self.visited_state = [False]*self.n
        self.stack_state = []
        self.txt_log.delete("1.0", "end")
        self.txt_log.insert("end", "Paso a paso preparado. Usa 'Siguiente' para avanzar.\n")
        self.lbl_resumen.config(text="Resumen: paso a paso listo (0 acciones mostradas).")

    def actualizar_grafico(self, highlighted_nodes):
        """Dibuja el grafo, coloreando nodos presentes en highlighted_nodes (lista de 0-based)."""
        self.ax.clear()
        if self.G is None:
            self.G = nx.Graph()
            self.G.add_nodes_from(range(self.n if self.n else 0))
        # Colores: por defecto gris, si visitado -> green, if in stack -> yellow, current -> orange
        color_map = []
        for i in range(self.n if self.n else 0):
            if i in highlighted_nodes.get("current", []):
                color_map.append("orange")
            elif i in highlighted_nodes.get("in_stack", []):
                color_map.append("yellow")
            elif i in highlighted_nodes.get("visited", []):
                color_map.append("lightgreen")
            else:
                color_map.append("lightgray")
        nx.draw_networkx_edges(self.G, self.pos, ax=self.ax)
        nx.draw_networkx_nodes(self.G, self.pos, node_color=color_map, node_size=600, ax=self.ax)
        nx.draw_networkx_labels(self.G, self.pos, labels={i: str(i+1) for i in self.G.nodes()}, ax=self.ax)
        self.ax.set_title("Grafo (nodos numerados 1..n)")
        self.ax.axis("off")
        self.canvas.draw()

    # ---------- navegación de acciones ----------
    def mostrar_accion(self, accion):
        t = accion[0]
        if t == "start_component":
            inicio, comp_index = accion[1], accion[2]
            self.txt_log.insert("end", f"\n--- Iniciando búsqueda de componente #{comp_index} desde nodo {inicio+1} ---\n")
        elif t == "stack_state":
            stack = accion[1]
            self.stack_state = list(stack)
            self.txt_log.insert("end", f"Pila: {[x+1 for x in stack]}\n")
        elif t == "pop":
            nodo = accion[1]
            self.txt_log.insert("end", f"Pop -> nodo {nodo+1}\n")
        elif t == "already_visited":
            nodo = accion[1]
            self.txt_log.insert("end", f" Nodo {nodo+1} ya visitado; se omite.\n")
        elif t == "visit":
            nodo = accion[1]; vecinos = accion[2]
            self.visited_state[nodo] = True
            self.txt_log.insert("end", f" Visito nodo {nodo+1}. Vecinos: {[v+1 for v in vecinos]}\n")
        elif t == "push":
            v = accion[1]
            self.stack_state.append(v)
            self.txt_log.insert("end", f"  Push -> {v+1}\n")
        elif t == "end_component":
            comp_nodes = accion[1]
            self.txt_log.insert("end", f"Fin de componente. Nodos: {[x+1 for x in comp_nodes]}\n")
        else:
            self.txt_log.insert("end", f"Acción desconocida: {accion}\n")

        # actualizar grafico: marcar visited, in_stack, current (top of stack if any)
        highlighted = {
            "visited": [i for i, v in enumerate(self.visited_state) if v],
            "in_stack": list(self.stack_state),
            "current": [self.stack_state[-1]] if len(self.stack_state)>0 else []
        }
        # evitar duplicates
        highlighted["in_stack"] = [x for x in highlighted["in_stack"] if x not in highlighted["visited"]]
        self.actualizar_grafico(highlighted)
        # actualizar resumen
        visited_count = sum(1 for v in self.visited_state if v)
        self.lbl_resumen.config(text=f"Visitados: {visited_count}/{self.n}  | Acción index: {self.action_index}/{len(self.acciones)}")

    def siguiente_paso(self):
        if not hasattr(self, "acciones") or not self.acciones:
            messagebox.showinfo("Info", "No hay acciones preparadas. Haz 'Preparar paso a paso' primero.")
            return
        if self.action_index >= len(self.acciones):
            messagebox.showinfo("Info", "Ya llegaste al final de las acciones.")
            return
        accion = self.acciones[self.action_index]
        self.mostrar_accion(accion)
        self.action_index += 1
        # si acabó, mostrar resumen final y componentes
        if self.action_index >= len(self.acciones):
            comps = [[x+1 for x in comp] for comp in self.current_componentes]
            texto = f"\n== FIN: {len(comps)} componentes encontradas ==\n"
            for i,c in enumerate(comps, start=1):
                texto += f" Componente {i}: {c}\n"
            self.txt_log.insert("end", texto)
            self.lbl_resumen.config(text=f"Finalizado. {len(comps)} componentes: {comps}")

    def anterior_paso(self):
        if not hasattr(self, "acciones") or not self.acciones:
            return
        if self.action_index <= 0:
            return
        # Re-create state from scratch up to action_index-1
        self.action_index = max(0, self.action_index-1)
        # reset states
        self.visited_state = [False]*self.n
        self.stack_state = []
        self.txt_log.delete("1.0", "end")
        # reapply acciones hasta action_index (exclusive)
        for i in range(self.action_index):
            accion = self.acciones[i]
            self._aplicar_accion_sin_log(accion)
        # now show from that point (we'll display the action at current index as the 'current view')
        # to keep UI consistent, display a small message
        self.txt_log.insert("end", f"(Estado reconstruido hasta acción #{self.action_index})\n")

        # redraw with current states
        highlighted = {
            "visited": [i for i, v in enumerate(self.visited_state) if v],
            "in_stack": list(self.stack_state),
            "current": [self.stack_state[-1]] if len(self.stack_state)>0 else []
        }
        highlighted["in_stack"] = [x for x in highlighted["in_stack"] if x not in highlighted["visited"]]
        self.actualizar_grafico(highlighted)
        self.lbl_resumen.config(text=f"Visitados: {sum(1 for v in self.visited_state if v)}/{self.n}  | Acción index: {self.action_index}/{len(self.acciones)}")

    def _aplicar_accion_sin_log(self, accion):
        """Aplica acción internamente sin escribir en el log (útil para reconstruir estado)."""
        t = accion[0]
        if t == "stack_state":
            self.stack_state = list(accion[1])
        elif t == "pop":
            if self.stack_state:
                # pop top (but to be consistent, we remove the actual node)
                node = accion[1]
                if node in self.stack_state:
                    self.stack_state.remove(node)
        elif t == "visit":
            nodo = accion[1]
            self.visited_state[nodo] = True
        elif t == "push":
            v = accion[1]
            if v not in self.stack_state:
                self.stack_state.append(v)
        elif t == "start_component":
            pass
        elif t == "end_component":
            pass
        elif t == "already_visited":
            pass

    def ir_inicio(self):
        if not hasattr(self, "acciones") or not self.acciones:
            return
        self.action_index = 0
        self.visited_state = [False]*self.n
        self.stack_state = []
        self.txt_log.delete("1.0", "end")
        self.actualizar_grafico({"visited": [], "in_stack": [], "current": []})
        self.lbl_resumen.config(text="Reiniciado al inicio.")

    def ir_fin(self):
        if not hasattr(self, "acciones") or not self.acciones:
            return
        # aplicar todas las acciones
        self.visited_state = [False]*self.n
        self.stack_state = []
        self.txt_log.delete("1.0", "end")
        for accion in self.acciones:
            self.mostrar_accion(accion)
            # No increment action_index here (we'll set it after loop)
        self.action_index = len(self.acciones)
        comps = [[x+1 for x in comp] for comp in self.current_componentes]
        self.lbl_resumen.config(text=f"Finalizado. {len(comps)} componentes: {comps}")

# ---------- Ejecutar app ----------

if __name__ == "__main__":
    app = ComponentesApp()
    app.mainloop()
