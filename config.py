# config.py

# --- Credenciales de Correo (Usa tus App Passwords de Gmail) ---
# EMISOR: Quien envía la notificación inicial (al Gerente)
CORREO_EMISOR = "j.mellado999@gmail.com"  
CONTRASENA_EMISOR = "hnsi jszt zhfe cssx" 

# GERENTE: Quien recibe la notificación inicial y envía el reporte de "Limpieza Completa" al Emisor
CORREO_GERENTE = "j.mellado223@gmail.com"   
CONTRASENA_GERENTE = "ezwy nsyx fvni ohlp" 

# --- Configuración de la Base de Datos (SQLite) ---
SQLALCHEMY_DATABASE_URI = 'sqlite:///citas.db' 
SQLALCHEMY_TRACK_MODIFICATIONS = False

# --- Constantes de la Aplicación ---
SERVICIOS = [
    "Evaluación de Ahorro", 
    "Instalación (Ya tengo cotización)", 
    "Soporte y Mantenimiento"
] 
ESTADO_PENDIENTE = "Pendiente"
ESTADO_ATENDIDO = "Atendido"
