import tkinter as tk
from tkinter import messagebox, filedialog
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from sympy import symbols, sympify, lambdify, integrate, latex, pi, E, exp, sin, cos, tan, log, sqrt, oo
from sympy.core.sympify import SympifyError
import numpy as np
from fpdf import FPDF
from fpdf.enums import XPos, YPos


x = symbols('x')
MATH_DICT = {
    'pi': pi, 'π': pi, 'e': E, 'E': E, 'exp': exp,
    'sin': sin, 'cos': cos, 'tan': tan, 'ln': log, 'log': log,
    'sqrt': sqrt, 'oo': oo, '∞': oo, 'x': x
}


history = []
func_entry, lower_limit_entry, upper_limit_entry = None, None, None
result_label, history_label, status_var = None, None, None
ax, canvas = None, None
current_entry = None


class Style:
    PRIMARY = "#00b4d8"
    BG = "#1e1e2f"
    TEXT = "#f1f1f1"
    ACCENT = "#caf0f8"
    FONT = "Segoe UI"
    ENTRY = {
        "font": (FONT, 12), "bg": "#2e2e3e", "fg": TEXT, "relief": "flat",
        "insertbackground": TEXT, "highlightthickness": 1,
        "highlightbackground": "#444", "highlightcolor": PRIMARY
    }
    BUTTON = {
        "font": (FONT, 11), "bg": PRIMARY, "fg": "#000",
        "activebackground": ACCENT, "activeforeground": "#000",
        "relief": "flat", "padx": 10, "pady": 5
    }


def reset_plot():
    ax.clear()
    ax.set_facecolor(Style.BG)
    ax.grid(True, linestyle="--", alpha=0.2, color=Style.TEXT)
    ax.axhline(0, color="gray", linewidth=0.8)
    ax.axvline(0, color="gray", linewidth=0.8)
   
    ax.spines['bottom'].set_color(Style.TEXT)
    ax.spines['left'].set_color(Style.TEXT)
    ax.spines['top'].set_color(Style.BG)
    ax.spines['right'].set_color(Style.BG)
    ax.tick_params(axis='both', colors=Style.TEXT)
   
    ax.set_title("Gráfica de la Función", color=Style.TEXT)
    ax.set_xlabel("x", color=Style.TEXT)
    ax.set_ylabel("f(x)", color=Style.TEXT)
    canvas.draw()


def plot_function(func, a, b):
    reset_plot()
    f_lambdified = lambdify(x, func, modules=["numpy"])
   
    a_f, b_f = float(a), float(b)
    margin = max(1.0, abs(b_f - a_f) * 0.2)
    x_vals = np.linspace(a_f - margin, b_f + margin, 1000)
   
    try:
        y_vals = f_lambdified(x_vals)
        y_vals[y_vals > 50] = np.nan
        y_vals[y_vals < -50] = np.nan
    except (ValueError, TypeError, NameError):
        raise ValueError("Error al evaluar la función para graficar.")


    ax.plot(x_vals, y_vals, label=f"f(x) = ${latex(func)}$", color=Style.ACCENT)
   
    x_fill = np.linspace(a_f, b_f, 400)
    y_fill = f_lambdified(x_fill)
    ax.fill_between(x_fill, y_fill, color=Style.PRIMARY, alpha=0.4, label="Área de la integral")


    ax.legend(facecolor=Style.BG, labelcolor=Style.TEXT, edgecolor=Style.PRIMARY)
    canvas.draw()


def update_history_label():
    if not history:
        history_label.config(text="Historial: (vacío)")
        return
       
    text = "Historial (reciente):\n" + "\n".join([
        f"{i+1}) ∫({f}) dx de {a} a {b} ≈ {r:.4f}"
        for i, (f, a, b, r) in enumerate(reversed(history))
    ])
    history_label.config(text=text)


def calculate_integral():
    try:
        func_str = func_entry.get().strip().replace("^", "**")
        a_str = lower_limit_entry.get().strip()
        b_str = upper_limit_entry.get().strip()


        if not all((func_str, a_str, b_str)):
            raise ValueError("Todos los campos son obligatorios.")


        func = sympify(func_str, locals=MATH_DICT)
        a = sympify(a_str, locals=MATH_DICT)
        b = sympify(b_str, locals=MATH_DICT)


        result_def = integrate(func, (x, a, b)).evalf()
        result_indef = integrate(func, x)


        output = (f"Definida: ∫ de {a} a {b} dx ≈ {result_def:.6f}\n\n"
                  f"Indefinida: ∫f(x)dx = ${latex(result_indef)} + C$")
        result_label.config(text=output)


        history.append((func_str, a, b, result_def))
        if len(history) > 5:
            history.pop(0)


        update_history_label()
        plot_function(func, a, b)
        status_var.set("Cálculo exitoso.")


    except (SympifyError, TypeError, ValueError) as e:
        messagebox.showerror("Error de Entrada", f"Expresión o límites no válidos:\n{e}")
        status_var.set("Error en la entrada.")
    except Exception as e:
        messagebox.showerror("Error de Cálculo", f"No se pudo procesar la integral:\n{e}")
        status_var.set("Error en el cálculo.")


def clear_all_fields():
    for entry in (func_entry, lower_limit_entry, upper_limit_entry):
        entry.delete(0, tk.END)
    result_label.config(text="")
    reset_plot()
    status_var.set("Campos limpiados. Listo.")
    func_entry.focus_set()


def insert_text(value):
    target = current_entry or func_entry
    target.insert(tk.INSERT, value)
    target.focus_set()


def delete_last_char():
    target = current_entry or func_entry
    current_text = target.get()
    if current_text:
        target.delete(len(current_text) - 1, tk.END)
    target.focus_set()


def on_entry_focus(entry, name):
    global current_entry
    current_entry = entry
    entry.config(highlightcolor="#00ff00", highlightthickness=2)
    status_var.set(f"Editando: {name}")


def on_entry_focus_out(entry):
    entry.config(highlightcolor=Style.PRIMARY, highlightthickness=1)


def create_calculator_buttons(parent):
    buttons = [
        ['7', '8', '9', '+', '-'], ['4', '5', '6', '*', '/'],
        ['1', '2', '3', '(', ')'], ['0', '.', 'x', '^', 'sqrt('],
        ['sin(', 'cos(', 'tan(', 'ln(', 'exp('], ['pi', 'e', 'oo', 'DEL', 'AC']
    ]
    for i, row in enumerate(buttons):
        for j, val in enumerate(row):
            if val == 'DEL':
                cmd = delete_last_char
            elif val == 'AC':
                cmd = clear_all_fields
            else:
                cmd = lambda v=val: insert_text(v)
           
            btn = tk.Button(parent, text=val, command=cmd, **Style.BUTTON)
            btn.grid(row=i, column=j, padx=2, pady=2, sticky="ew")
           
def show_history_popup():
    if not history:
        messagebox.showinfo("Historial", "No hay operaciones registradas.")
        return
       
    msg = "Historial de Resultados:\n\n" + "\n\n".join([
        f"{i+1}) ∫({f}) dx de {a} a {b}\n   Resultado ≈ {r:.6f}"
        for i, (f, a, b, r) in enumerate(history)
    ])
    messagebox.showinfo("Historial Completo", msg)


def export_pdf():
    if not history:
        messagebox.showwarning("Exportar Historial", "No hay historial para exportar.")
        return


    filename = filedialog.asksaveasfilename(
        defaultextension=".pdf",
        filetypes=[("Archivos PDF", "*.pdf"), ("Todos los archivos", "*.*")],
        title="Guardar Historial como PDF"
    )
    if not filename: return


    try:
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(0, 10, "Historial de Integrales Calculadas", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
        pdf.ln(10)


        for i, (f, a, b, r) in enumerate(reversed(history)):
            pdf.set_font("Arial", 'B', 12)
            pdf.multi_cell(0, 8, f"{i+1}) Integral de f(x) = {f} desde a = {a} hasta b = {b}")
            pdf.set_font("Arial", '', 12)
            pdf.multi_cell(0, 8, f"   Resultado: {r:.6f}")
            pdf.ln(5)
           
        pdf.output(filename)
        status_var.set(f"PDF exportado: {filename.split('/')[-1]}")
        messagebox.showinfo("Éxito", "El historial se ha exportado a PDF correctamente.")
    except Exception as e:
        messagebox.showerror("Error al Exportar", f"No se pudo guardar el archivo PDF:\n{e}")


def export_graph():
    if not ax.get_lines():
        messagebox.showwarning("Exportar Gráfica", "No hay ninguna gráfica para exportar. Por favor, calcule una integral primero.")
        return


    filename = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[
            ("Imagen PNG", "*.png"),
            ("Imagen JPEG", "*.jpg"),
            ("Imagen Vectorial SVG", "*.svg"),
            ("Todos los archivos", "*.*")
        ],
        title="Guardar Gráfica como..."
    )
    if not filename: return


    try:
        canvas.figure.savefig(
            filename,
            dpi=300,
            bbox_inches='tight',
            pad_inches=0.1,
            facecolor=ax.get_facecolor()
        )
        status_var.set(f"Gráfica guardada en {filename.split('/')[-1]}")
        messagebox.showinfo("Éxito", "La gráfica ha sido guardada correctamente.")
    except Exception as e:
        messagebox.showerror("Error al Guardar", f"No se pudo guardar la gráfica:\n{e}")
        status_var.set("Error al guardar la gráfica.")


def show_help():
    help_text = (
        "Calculadora de Integrales Definidas\n\n"
        "1. Ingrese una función en f(x) usando 'x' como variable.\n"
        "   Ejemplos: x**2, sin(x)/x, exp(-x**2)\n\n"
        "2. Ingrese los límites de integración 'a' y 'b'.\n"
        "   Puede usar constantes como 'pi' y 'e'.\n\n"
        "3. Haga clic en 'Calcular' para ver el resultado y la gráfica.\n\n"
        "Use los botones en pantalla para una entrada rápida. "
        "Haga clic en un campo para activarlo."
    )
    messagebox.showinfo("Ayuda", help_text)


def create_gui():
    global func_entry, lower_limit_entry, upper_limit_entry, result_label
    global ax, canvas, status_var, history_label, current_entry
   
    root = tk.Tk()
    root.title("Calculadora de Integrales Definidas")
    root.configure(bg=Style.BG)
    root.geometry("1100x700")


    menubar = tk.Menu(root)
    file_menu = tk.Menu(menubar, tearoff=0)
    file_menu.add_command(label="Exportar Historial a PDF...", command=export_pdf)
    file_menu.add_command(label="Exportar Gráfica como Imagen...", command=export_graph)
    file_menu.add_separator()
    file_menu.add_command(label="Salir", command=root.quit)
    help_menu = tk.Menu(menubar, tearoff=0)
    help_menu.add_command(label="Ayuda", command=show_help)
    help_menu.add_command(label="Ver Historial", command=show_history_popup)
    menubar.add_cascade(label="Archivo", menu=file_menu)
    menubar.add_cascade(label="Ayuda", menu=help_menu)
    root.config(menu=menubar)
   
    main_frame = tk.Frame(root, bg=Style.BG)
    main_frame.pack(fill="both", expand=True, padx=10, pady=10)
    main_frame.grid_columnconfigure(1, weight=1)
    main_frame.grid_rowconfigure(0, weight=1)


    left_frame = tk.Frame(main_frame, bg=Style.BG)
    left_frame.grid(row=0, column=0, sticky="ns", padx=(0, 10))


    tk.Label(left_frame, text="f(x):", bg=Style.BG, fg=Style.TEXT, font=(Style.FONT, 12)).grid(row=0, column=0, sticky="e", padx=5)
    func_entry = tk.Entry(left_frame, width=30, **Style.ENTRY)
    func_entry.grid(row=0, column=1, pady=5)
   
    tk.Label(left_frame, text="Límite inferior (a):", bg=Style.BG, fg=Style.TEXT, font=(Style.FONT, 12)).grid(row=1, column=0, sticky="e", padx=5)
    lower_limit_entry = tk.Entry(left_frame, width=15, **Style.ENTRY)
    lower_limit_entry.grid(row=1, column=1, sticky="w", pady=5)
   
    tk.Label(left_frame, text="Límite superior (b):", bg=Style.BG, fg=Style.TEXT, font=(Style.FONT, 12)).grid(row=2, column=0, sticky="e", padx=5)
    upper_limit_entry = tk.Entry(left_frame, width=15, **Style.ENTRY)
    upper_limit_entry.grid(row=2, column=1, sticky="w", pady=5)


    func_entry.bind("<FocusIn>", lambda e: on_entry_focus(func_entry, "Función f(x)"))
    lower_limit_entry.bind("<FocusIn>", lambda e: on_entry_focus(lower_limit_entry, "Límite inferior (a)"))
    upper_limit_entry.bind("<FocusIn>", lambda e: on_entry_focus(upper_limit_entry, "Límite superior (b)"))
   
    for entry in (func_entry, lower_limit_entry, upper_limit_entry):
        entry.bind("<FocusOut>", lambda e, en=entry: on_entry_focus_out(en))


    btn_frame = tk.Frame(left_frame, bg=Style.BG)
    btn_frame.grid(row=3, column=0, columnspan=2, pady=10)
    tk.Button(btn_frame, text="Calcular", command=calculate_integral, **Style.BUTTON).pack(side="left", padx=5)
    tk.Button(btn_frame, text="Limpiar", command=clear_all_fields, **Style.BUTTON).pack(side="left", padx=5)


    result_label = tk.Label(left_frame, text="", bg=Style.BG, fg=Style.TEXT, font=(Style.FONT, 12), justify="left", wraplength=350)
    result_label.grid(row=4, column=0, columnspan=2, sticky="w", pady=10)


    calc_frame = tk.Frame(left_frame, bg=Style.BG)
    calc_frame.grid(row=5, column=0, columnspan=2, pady=10)
    create_calculator_buttons(calc_frame)
   
    right_frame = tk.Frame(main_frame, bg=Style.BG)
    right_frame.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
    right_frame.grid_rowconfigure(0, weight=5)
    right_frame.grid_rowconfigure(1, weight=1)
    right_frame.grid_columnconfigure(0, weight=1)


    graph_frame = tk.Frame(right_frame, bg=Style.BG)
    graph_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 10))


    fig = Figure(figsize=(6, 4), dpi=100, facecolor=Style.BG)
    fig.tight_layout(pad=3.0)
    ax = fig.add_subplot(111)
    canvas = FigureCanvasTkAgg(fig, master=graph_frame)
    canvas.get_tk_widget().pack(fill="both", expand=True)


    history_frame = tk.Frame(right_frame, bg="#2e2e3e", relief="solid", bd=1)
    history_frame.grid(row=1, column=0, sticky="ew", pady=(10, 0))
    history_frame.grid_propagate(False)
    history_frame.configure(height=120)
   
    tk.Label(history_frame, text="📊 Historial", bg="#2e2e3e", fg=Style.ACCENT,
             font=(Style.FONT, 10, "bold")).pack(pady=(5, 2))
   
    history_canvas = tk.Canvas(history_frame, bg="#2e2e3e", highlightthickness=0, height=80)
    scrollbar = tk.Scrollbar(history_frame, orient="vertical", command=history_canvas.yview)
    scrollable_frame = tk.Frame(history_canvas, bg="#2e2e3e")


    scrollable_frame.bind(
        "<Configure>",
        lambda e: history_canvas.configure(scrollregion=history_canvas.bbox("all"))
    )


    history_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    history_canvas.configure(yscrollcommand=scrollbar.set)


    history_label = tk.Label(scrollable_frame, text="Historial: (vacío)", bg="#2e2e3e", fg=Style.TEXT,
                           font=(Style.FONT, 9), justify="left", anchor="w")
    history_label.pack(fill="x", padx=5, pady=2)


    history_canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")


    status_var = tk.StringVar(value="Listo. Seleccione un campo para empezar.")
    status_bar = tk.Label(root, textvariable=status_var, bg="#2e2e3e", fg=Style.ACCENT, font=(Style.FONT, 10), anchor="w", padx=10)
    status_bar.pack(side="bottom", fill="x")


    reset_plot()
    current_entry = func_entry
    func_entry.focus_set()
   
    root.mainloop()


if __name__ == "__main__":
    create_gui()