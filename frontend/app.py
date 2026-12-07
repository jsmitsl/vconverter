
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import threading
import queue

from backend.video_converter import convertir_video


class VideoConverterApp:

    def __init__(self, root):

        self.root = root
        self.root.title("Video Converter")
        self.root.geometry("600x430")
        self.root.resizable(False, False)

        self.archivo_entrada = tk.StringVar()
        self.archivo_salida = tk.StringVar()
        self.resolucion = tk.StringVar(value="720p")
        self.estado = tk.StringVar(value="Selecciona un video MP4")

        self.cola = queue.Queue()
        self.ocupado = False

        self.crear_interfaz()

    def crear_interfaz(self):

        # Contenedor principal
        principal = ttk.Frame(self.root, padding=25)
        principal.pack(fill="both", expand=True)

        # Título
        ttk.Label(
            principal,
            text="Conversor de video MP4",
            font=("Arial", 19, "bold")
        ).pack(pady=(0, 20))

        # Archivo de entrada
        ttk.Label(
            principal,
            text="Video original:"
        ).pack(anchor="w")

        entrada_frame = ttk.Frame(principal)
        entrada_frame.pack(fill="x", pady=5)

        ttk.Entry(
            entrada_frame,
            textvariable=self.archivo_entrada
        ).pack(side="left", fill="x", expand=True)

        self.boton_entrada = ttk.Button(
            entrada_frame,
            text="Seleccionar",
            command=self.seleccionar_entrada
        )
        self.boton_entrada.pack(side="right", padx=(8, 0))

        # Resolución
        ttk.Label(
            principal,
            text="Resolución de salida:"
        ).pack(anchor="w", pady=(15, 5))

        self.combo_resolucion = ttk.Combobox(
            principal,
            textvariable=self.resolucion,
            values=["1080p", "720p", "480p", "360p"],
            state="readonly",
            width=15
        )
        self.combo_resolucion.pack(anchor="w")

        # Archivo de salida
        ttk.Label(
            principal,
            text="Guardar video como:"
        ).pack(anchor="w", pady=(15, 5))

        salida_frame = ttk.Frame(principal)
        salida_frame.pack(fill="x", pady=5)

        ttk.Entry(
            salida_frame,
            textvariable=self.archivo_salida
        ).pack(side="left", fill="x", expand=True)

        self.boton_salida = ttk.Button(
            salida_frame,
            text="Examinar",
            command=self.seleccionar_salida
        )
        self.boton_salida.pack(side="right", padx=(8, 0))

        # Botón de conversión
        self.boton_convertir = ttk.Button(
            principal,
            text="CONVERTIR VIDEO",
            command=self.iniciar_conversion
        )
        self.boton_convertir.pack(fill="x", pady=(25, 15))

        # Progreso
        self.progreso = ttk.Progressbar(
            principal,
            orient="horizontal",
            mode="determinate",
            maximum=100
        )
        self.progreso.pack(fill="x", pady=5)

        self.etiqueta_progreso = ttk.Label(
            principal,
            text="0%"
        )
        self.etiqueta_progreso.pack()

        # Estado
        ttk.Label(
            principal,
            textvariable=self.estado,
            wraplength=520
        ).pack(pady=15)

        ttk.Separator(principal).pack(fill="x", pady=5)

        ttk.Label(
            principal,
            text="Procesamiento mediante FFmpeg",
            font=("Arial", 9)
        ).pack()

    def seleccionar_entrada(self):

        archivo = filedialog.askopenfilename(
            title="Seleccionar video",
            filetypes=[
                ("Videos MP4", "*.mp4"),
                ("Todos los archivos", "*.*")
            ]
        )

        if archivo:
            self.archivo_entrada.set(archivo)

            ruta = Path(archivo)

            nombre_salida = (
                ruta.stem + "_convertido.mp4"
            )

            self.archivo_salida.set(
                str(ruta.with_name(nombre_salida))
            )

    def seleccionar_salida(self):

        archivo = filedialog.asksaveasfilename(
            title="Guardar video convertido",
            defaultextension=".mp4",
            filetypes=[
                ("Video MP4", "*.mp4")
            ],
            initialfile="video_convertido.mp4"
        )

        if archivo:
            self.archivo_salida.set(archivo)

    def iniciar_conversion(self):

        entrada = self.archivo_entrada.get()
        salida = self.archivo_salida.get()

        if not entrada:
            messagebox.showwarning(
                "Atención",
                "Selecciona un video MP4."
            )
            return

        if not salida:
            messagebox.showwarning(
                "Atención",
                "Selecciona dónde guardar el video."
            )
            return

        altura = int(
            self.resolucion.get().replace("p", "")
        )

        self.progreso["value"] = 0
        self.etiqueta_progreso.config(text="0%")
        self.estado.set("Preparando conversión...")

        self.ocupado = True
        self.cambiar_controles("disabled")

        hilo = threading.Thread(
            target=self.ejecutar_conversion,
            args=(entrada, salida, altura),
            daemon=True
        )

        hilo.start()

        self.root.after(100, self.revisar_cola)

    def ejecutar_conversion(self, entrada, salida, altura):

        try:

            def actualizar_progreso(valor):
                self.cola.put(("progreso", valor))

            resultado = convertir_video(
                entrada,
                salida,
                altura,
                actualizar_progreso
            )

            self.cola.put(("exito", resultado))

        except Exception as error:

            self.cola.put(("error", str(error)))

    def revisar_cola(self):

        try:
            while True:

                tipo, dato = self.cola.get_nowait()

                if tipo == "progreso":

                    porcentaje = round(dato, 1)

                    self.progreso["value"] = porcentaje

                    self.etiqueta_progreso.config(
                        text=f"{porcentaje}%"
                    )

                    self.estado.set("Convirtiendo video...")

                elif tipo == "exito":

                    self.progreso["value"] = 100
                    self.etiqueta_progreso.config(text="100%")
                    self.estado.set("Conversión finalizada.")

                    self.finalizar_conversion()

                    messagebox.showinfo(
                        "Conversión exitosa",
                        f"Video guardado en:\n{dato}"
                    )

                elif tipo == "error":

                    self.estado.set("Error en la conversión.")

                    self.finalizar_conversion()

                    messagebox.showerror(
                        "Error",
                        dato
                    )

        except queue.Empty:
            pass

        if self.ocupado:
            self.root.after(100, self.revisar_cola)

    def cambiar_controles(self, estado):

        self.boton_entrada.config(state=estado)
        self.boton_salida.config(state=estado)
        
        self.combo_resolucion.config(
            state="disabled" if estado == "disabled" else "readonly")

        self.boton_convertir.config(
            state="disabled" if estado == "disabled" else "normal"
        )

    def finalizar_conversion(self):

        self.ocupado = False
        self.cambiar_controles("normal")


def iniciar_app():

    root = tk.Tk()

    app = VideoConverterApp(root)

    root.mainloop()


if __name__ == "__main__":
    iniciar_app()
