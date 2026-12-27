import customtkinter as ctk
import math
import sqlite3
import hashlib

# Configuración inicial de apariencia
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# =====================================================================
# GESTOR DE BASE DE DATOS LOCAL (SQLITE)
# =====================================================================
class GestorUsuarios:
    def __init__(self, db_name="liria_usuarios.db"):
        self.db_name = db_name
        self._inicializar_db()

    def _inicializar_db(self):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL
                )
                """
            )
            # Crear usuario por defecto (admin / 1234) si no existe
            hash_default = self._encriptar("1234")
            cursor.execute(
                "INSERT OR IGNORE INTO usuarios (usuario, password_hash) VALUES (?, ?)",
                ("admin", hash_default),
            )
            conn.commit()

    def _encriptar(self, texto):
        return hashlib.sha256(texto.encode("utf-8")).hexdigest()

    def verificar_credenciales(self, usuario, password):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT password_hash FROM usuarios WHERE usuario = ?", (usuario,)
            )
            fila = cursor.fetchone()
            if fila and fila[0] == self._encriptar(password):
                return True
        return False

    def registrar_usuario(self, usuario, password):
        try:
            with sqlite3.connect(self.db_name) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO usuarios (usuario, password_hash) VALUES (?, ?)",
                    (usuario, self._encriptar(password)),
                )
                conn.commit()
                return True, "Cuenta creada con éxito. Ya puedes iniciar sesión."
        except sqlite3.IntegrityError:
            return False, "Ese nombre de usuario ya está en uso."


# =====================================================================
# PARTE 1: PANTALLA DE ACCESO (LOGIN Y REGISTRO)
# =====================================================================
class PantallaLoginLiria(ctk.CTkFrame):
    def __init__(self, master, gestor_db, al_autenticar_callback=None, **kwargs):
        super().__init__(master, fg_color="#0B0F19", **kwargs)
        self.master = master
        self.gestor_db = gestor_db
        self.al_autenticar_callback = al_autenticar_callback
        self.modo_registro = False

        self._construir_interfaz()

    def _construir_interfaz(self):
        self.tarjeta = ctk.CTkFrame(
            self,
            width=400,
            height=480,
            corner_radius=16,
            fg_color="#111827",
            border_width=1,
            border_color="#1E293B",
        )
        self.tarjeta.place(relx=0.5, rely=0.5, anchor="center")
        self.tarjeta.pack_propagate(False)

        # Emblema superior
        self.emblema = ctk.CTkLabel(
            self.tarjeta,
            text="L",
            width=56,
            height=56,
            corner_radius=28,
            fg_color="#0284C7",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
        )
        self.emblema.pack(pady=(35, 12))

        self.lbl_titulo = ctk.CTkLabel(
            self.tarjeta,
            text="Iniciar Sesión en Liria AI",
            font=ctk.CTkFont(family="Segoe UI", size=21, weight="bold"),
            text_color="#F8FAFC",
        )
        self.lbl_titulo.pack(pady=(0, 4))

        self.lbl_subtitulo = ctk.CTkLabel(
            self.tarjeta,
            text="Ingresa tus credenciales para acceder",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#64748B",
        )
        self.lbl_subtitulo.pack(pady=(0, 24))

        # Entrada de usuario
        self.entry_usuario = ctk.CTkEntry(
            self.tarjeta,
            width=310,
            height=42,
            corner_radius=8,
            placeholder_text="Nombre de usuario",
            fg_color="#0B0F19",
            border_color="#1E293B",
            text_color="#F8FAFC",
        )
        self.entry_usuario.pack(pady=(0, 14))

        # Entrada de contraseña
        self.entry_password = ctk.CTkEntry(
            self.tarjeta,
            width=310,
            height=42,
            corner_radius=8,
            placeholder_text="Contraseña",
            show="•",
            fg_color="#0B0F19",
            border_color="#1E293B",
            text_color="#F8FAFC",
        )
        self.entry_password.pack(pady=(0, 10))
        self.entry_password.bind("<Return>", lambda e: self._procesar_formulario())

        # Mensaje de estado/error
        self.lbl_mensaje = ctk.CTkLabel(
            self.tarjeta,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#F87171",
            wraplength=300,
        )
        self.lbl_mensaje.pack(pady=(0, 10))

        # Botón principal
        self.btn_accion = ctk.CTkButton(
            self.tarjeta,
            text="Entrar",
            width=310,
            height=42,
            corner_radius=8,
            fg_color="#0284C7",
            hover_color="#38BDF8",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            command=self._procesar_formulario,
        )
        self.btn_accion.pack(pady=(4, 16))

        # Botón secundario para alternar entre Login y Registro
        self.btn_cambiar_modo = ctk.CTkButton(
            self.tarjeta,
            text="¿No tienes cuenta? Regístrate aquí",
            fg_color="transparent",
            hover_color="#1E293B",
            text_color="#38BDF8",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            command=self._alternar_modo,
        )
        self.btn_cambiar_modo.pack()

    def _alternar_modo(self):
        self.modo_registro = not self.modo_registro
        self.lbl_mensaje.configure(text="")
        if self.modo_registro:
            self.lbl_titulo.configure(text="Crear Cuenta en Liria AI")
            self.lbl_subtitulo.configure(text="Registra un nuevo usuario local")
            self.btn_accion.configure(text="Registrarse")
            self.btn_cambiar_modo.configure(text="¿Ya tienes cuenta? Inicia sesión")
        else:
            self.lbl_titulo.configure(text="Iniciar Sesión en Liria AI")
            self.lbl_subtitulo.configure(text="Ingresa tus credenciales para acceder")
            self.btn_accion.configure(text="Entrar")
            self.btn_cambiar_modo.configure(text="¿No tienes cuenta? Regístrate aquí")

    def _procesar_formulario(self):
        usuario = self.entry_usuario.get().strip()
        password = self.entry_password.get().strip()

        if not usuario or not password:
            self.lbl_mensaje.configure(
                text="Completa usuario y contraseña.", text_color="#F87171"
            )
            return

        if self.modo_registro:
            exito, msg = self.gestor_db.registrar_usuario(usuario, password)
            color = "#4ADE80" if exito else "#F87171"
            self.lbl_mensaje.configure(text=msg, text_color=color)
            if exito:
                self._alternar_modo()
                self.lbl_mensaje.configure(text=msg, text_color="#4ADE80")
        else:
            if self.gestor_db.verificar_credenciales(usuario, password):
                self.destroy()
                if self.al_autenticar_callback:
                    self.al_autenticar_callback(usuario)
            else:
                self.lbl_mensaje.configure(
                    text="Usuario o contraseña incorrectos (Prueba: admin / 1234).",
                    text_color="#F87171",
                )
# =====================================================================
# PARTE 2: PANTALLA DE CARGA ANIMADA (LOGOTIPO LIRIA AI)
# =====================================================================
class PantallaCargaLiria(ctk.CTkFrame):
    def __init__(self, master, al_finalizar_callback=None, **kwargs):
        super().__init__(master, fg_color="#0B0F19", **kwargs)
        self.master = master
        self.al_finalizar_callback = al_finalizar_callback

        # Variables de control de animación
        self.progreso = 0.0
        self.fase_pulso = 0.0
        self.animando = True

        # Mensajes dinámicos según el porcentaje de carga
        self.estados_carga = [
            (0.0, "Iniciando núcleo de Liria AI..."),
            (0.25, "Cargando módulos de procesamiento neuronal..."),
            (0.55, "Sincronizando base de conocimientos..."),
            (0.80, "Optimizando interfaz de usuario..."),
            (0.95, "Preparando entorno de trabajo..."),
        ]

        self._construir_interfaz()
        self._animar_logotipo()
        self._actualizar_progreso()

    def _construir_interfaz(self):
        self.contenedor_central = ctk.CTkFrame(self, fg_color="transparent")
        self.contenedor_central.place(relx=0.5, rely=0.5, anchor="center")

        self.canvas_logo = ctk.CTkCanvas(
            self.contenedor_central,
            width=160,
            height=160,
            bg="#0B0F19",
            highlightthickness=0,
        )
        self.canvas_logo.pack(pady=(0, 15))

        self.lbl_titulo = ctk.CTkLabel(
            self.contenedor_central,
            text="LIRIA AI",
            font=ctk.CTkFont(family="Segoe UI", size=34, weight="bold"),
            text_color="#F8FAFC",
        )
        self.lbl_titulo.pack(pady=(0, 5))

        self.lbl_subtitulo = ctk.CTkLabel(
            self.contenedor_central,
            text="Inteligencia Artificial Asistida",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color="#64748B",
        )
        self.lbl_subtitulo.pack(pady=(0, 35))

        self.barra_progreso = ctk.CTkProgressBar(
            self.contenedor_central,
            width=320,
            height=6,
            corner_radius=3,
            fg_color="#1E293B",
            progress_color="#38BDF8",
        )
        self.barra_progreso.set(0)
        self.barra_progreso.pack(pady=(0, 12))

        self.lbl_estado = ctk.CTkLabel(
            self.contenedor_central,
            text="Iniciando...",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#94A3B8",
        )
        self.lbl_estado.pack()

    def _animar_logotipo(self):
        """Dibuja y anima los anillos orbitales y el núcleo de Liria AI."""
        if not self.animando:
            return

        self.canvas_logo.delete("all")
        cx, cy = 80, 80

        pulso = math.sin(self.fase_pulso)
        radio_nucleo = 22 + (pulso * 3)
        radio_anillo_1 = 42 + (pulso * 4)
        radio_anillo_2 = 60 - (pulso * 2)

        # Halo exterior
        self.canvas_logo.create_oval(
            cx - radio_anillo_2,
            cy - radio_anillo_2,
            cx + radio_anillo_2,
            cy + radio_anillo_2,
            outline="#1E3A8A",
            width=1.5,
        )

        # Arco orbital giratorio 1 (Cian)
        angulo_1 = (self.fase_pulso * 60) % 360
        self.canvas_logo.create_arc(
            cx - radio_anillo_1,
            cy - radio_anillo_1,
            cx + radio_anillo_1,
            cy + radio_anillo_1,
            start=angulo_1,
            extent=110,
            style="arc",
            outline="#38BDF8",
            width=3,
        )

        # Arco orbital giratorio 2 (Violeta)
        angulo_2 = (-self.fase_pulso * 45) % 360
        self.canvas_logo.create_arc(
            cx - radio_anillo_1,
            cy - radio_anillo_1,
            cx + radio_anillo_1,
            cy + radio_anillo_1,
            start=angulo_2,
            extent=90,
            style="arc",
            outline="#818CF8",
            width=3,
        )

        # Núcleo central brillante
        self.canvas_logo.create_oval(
            cx - radio_nucleo,
            cy - radio_nucleo,
            cx + radio_nucleo,
            cy + radio_nucleo,
            fill="#0284C7",
            outline="#7DD3FC",
            width=2,
        )

        # Inicial "L" en el centro
        self.canvas_logo.create_text(
            cx,
            cy,
            text="L",
            fill="#FFFFFF",
            font=("Segoe UI", 18, "bold"),
        )

        self.fase_pulso += 0.08
        self.after(25, self._animar_logotipo)

    def _actualizar_progreso(self):
        """Incrementa la barra de carga y actualiza los mensajes de estado."""
        if self.progreso < 1.0:
            incremento = 0.012 if self.progreso < 0.7 else 0.018
            self.progreso = min(1.0, self.progreso + incremento)
            self.barra_progreso.set(self.progreso)

            for umbral, mensaje in reversed(self.estados_carga):
                if self.progreso >= umbral:
                    porcentaje = int(self.progreso * 100)
                    self.lbl_estado.configure(text=f"{mensaje} ({porcentaje}%)")
                    break

            self.after(35, self._actualizar_progreso)
        else:
            self.lbl_estado.configure(text="¡Listo! Abriendo Liria AI...")
            self.after(500, self._finalizar)

    def _finalizar(self):
        """Detiene las animaciones y ejecuta la transición a la siguiente pantalla."""
        self.animando = False
        self.destroy()
        if self.al_finalizar_callback:
            self.al_finalizar_callback()
# =====================================================================
# PARTE 3: PANEL PRINCIPAL DE LIRIA AI (ESPACIO DE TRABAJO)
# =====================================================================
class PanelPrincipalLiria(ctk.CTkFrame):
    def __init__(self, master, usuario, al_cerrar_sesion_callback=None, **kwargs):
        super().__init__(master, fg_color="#0F172A", **kwargs)
        self.master = master
        self.usuario = usuario
        self.al_cerrar_sesion_callback = al_cerrar_sesion_callback

        self._construir_interfaz()

    def _construir_interfaz(self):
        # Barra lateral izquierda
        self.sidebar = ctk.CTkFrame(
            self, width=220, corner_radius=0, fg_color="#0B0F19"
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        lbl_marca = ctk.CTkLabel(
            self.sidebar,
            text="LIRIA AI",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color="#38BDF8",
        )
        lbl_marca.pack(pady=(25, 5))

        lbl_usuario = ctk.CTkLabel(
            self.sidebar,
            text=f"Sesión: {self.usuario}",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#94A3B8",
        )
        lbl_usuario.pack(pady=(0, 30))

        btn_limpiar = ctk.CTkButton(
            self.sidebar,
            text="Nueva Conversación",
            fg_color="#1E293B",
            hover_color="#334155",
            command=self._limpiar_chat,
        )
        btn_limpiar.pack(padx=20, pady=8, fill="x")

        btn_salir = ctk.CTkButton(
            self.sidebar,
            text="Cerrar Sesión",
            fg_color="#7F1D1D",
            hover_color="#991B1B",
            command=self._cerrar_sesion,
        )
        btn_salir.pack(side="bottom", padx=20, pady=25, fill="x")

        # Área principal de conversación
        self.area_chat = ctk.CTkFrame(self, fg_color="transparent")
        self.area_chat.pack(side="right", fill="both", expand=True, padx=20, pady=20)

        self.historial = ctk.CTkTextbox(
            self.area_chat,
            corner_radius=12,
            fg_color="#111827",
            text_color="#F8FAFC",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            state="disabled",
        )
        self.historial.pack(fill="both", expand=True, pady=(0, 15))

        # Barra inferior de entrada de texto
        frame_input = ctk.CTkFrame(self.area_chat, fg_color="transparent")
        frame_input.pack(fill="x")

        self.entry_prompt = ctk.CTkEntry(
            frame_input,
            height=42,
            corner_radius=8,
            placeholder_text="Escribe tu mensaje para Liria AI...",
            fg_color="#111827",
            border_color="#1E293B",
        )
        self.entry_prompt.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_prompt.bind("<Return>", lambda e: self._enviar_mensaje())

        btn_enviar = ctk.CTkButton(
            frame_input,
            text="Enviar",
            width=100,
            height=42,
            corner_radius=8,
            fg_color="#0284C7",
            hover_color="#38BDF8",
            font=ctk.CTkFont(weight="bold"),
            command=self._enviar_mensaje,
        )
        btn_enviar.pack(side="right")

        self._agregar_mensaje("Liria AI", f"Hola {self.usuario}, sistema listo. ¿En qué puedo ayudarte hoy?")

    def _agregar_mensaje(self, emisor, texto):
        self.historial.configure(state="normal")
        self.historial.insert("end", f"[{emisor}]: {texto}\n\n")
        self.historial.see("end")
        self.historial.configure(state="disabled")

    def _enviar_mensaje(self):
        texto = self.entry_prompt.get().strip()
        if not texto:
            return
        self.entry_prompt.delete(0, "end")
        self._agregar_mensaje(self.usuario, texto)
        self._agregar_mensaje(
            "Liria AI", f"He recibido tu consulta: '{texto}'. (Conecta aquí tu modelo de IA)"
        )

    def _limpiar_chat(self):
        self.historial.configure(state="normal")
        self.historial.delete("1.0", "end")
        self.historial.configure(state="disabled")
        self._agregar_mensaje("Liria AI", "Conversación reiniciada.")

    def _cerrar_sesion(self):
        self.destroy()
        if self.al_cerrar_sesion_callback:
            self.al_cerrar_sesion_callback()
# =====================================================================
# PARTE 4: APLICACIÓN PRINCIPAL Y CONTROL DE TRANSICIONES
# =====================================================================
class AplicacionLiriaAI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Liria AI - Sistema Integral")
        self.geometry("950x620")
        self.minsize(800, 520)
        self.configure(fg_color="#0B0F19")

        self.gestor_db = GestorUsuarios()
        self.mostrar_login()

    def mostrar_login(self):
        """Paso 1: Muestra la pantalla de acceso."""
        pantalla_login = PantallaLoginLiria(
            self,
            gestor_db=self.gestor_db,
            al_autenticar_callback=self.mostrar_carga,
        )
        pantalla_login.pack(fill="both", expand=True)

    def mostrar_carga(self, usuario_autenticado):
        """Paso 2: Muestra la pantalla de carga animada de Liria AI."""
        pantalla_carga = PantallaCargaLiria(
            self,
            al_finalizar_callback=lambda: self.mostrar_panel_principal(
                usuario_autenticado
            ),
        )
        pantalla_carga.pack(fill="both", expand=True)

    def mostrar_panel_principal(self, usuario_autenticado):
        """Paso 3: Abre el entorno principal tras completar la carga."""
        panel = PanelPrincipalLiria(
            self,
            usuario=usuario_autenticado,
            al_cerrar_sesion_callback=self.mostrar_login,
        )
        panel.pack(fill="both", expand=True)


if __name__ == "__main__":
    app = AplicacionLiriaAI()
    app.mainloop()
