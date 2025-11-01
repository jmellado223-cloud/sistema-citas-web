# app.py

from flask import Flask, render_template, request, redirect, url_for, flash, get_flashed_messages
from flask_sqlalchemy import SQLAlchemy
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
import datetime
from config import * # Importa todas las constantes de config.py

# ----------------------------------------------------
# 1. INICIALIZACIÓN DE FLASK Y DB
# ----------------------------------------------------
app = Flask(__name__)
app.config.from_pyfile('config.py')
db = SQLAlchemy(app)
app.secret_key = 'tu_clave_secreta_aqui' 

# ----------------------------------------------------
# 2. MODELO DE BASE DE DATOS (TABLA Cita)
# ----------------------------------------------------
class Cita(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    empresa = db.Column(db.String(100), nullable=False)
    contacto = db.Column(db.String(100), nullable=False)
    telefono = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    servicio = db.Column(db.String(100), nullable=False)
    fecha_cita = db.Column(db.Date, nullable=False)
    estado = db.Column(db.String(50), default=ESTADO_PENDIENTE)
    comentarios = db.Column(db.Text, default="")
    
    def __repr__(self):
        return f'<Cita {self.id} - {self.empresa} - {self.estado}>'

# ----------------------------------------------------
# 3. FUNCIONES DE CORREO
# ----------------------------------------------------

def enviar_correo(datos_cliente, fecha_cita_str):
    """Envía la notificación inicial por correo al gerente (EMISOR -> GERENTE)."""
    
    pendientes = Cita.query.filter_by(estado=ESTADO_PENDIENTE).count()
    
    asunto = "NUEVA CITA AGENDADA para Instalación Solar"
    
    cuerpo = f"""
    ¡Hola Gerente!
    Se ha AGENDADO una nueva cita.

    --- DATOS DE LA NUEVA CITA ---
    Empresa: {datos_cliente['empresa']}
    Contacto: {datos_cliente['contacto']}
    Servicio: {datos_cliente['servicio']}
    Fecha Solicitada: {fecha_cita_str}
    
    --- RESUMEN ---
    Total Pendientes en el sistema: {pendientes + 1} (Incluyendo la nueva)
    """
    
    mensaje = MIMEMultipart()
    mensaje['From'] = CORREO_EMISOR
    mensaje['To'] = CORREO_GERENTE
    mensaje['Subject'] = asunto
    mensaje.attach(MIMEText(cuerpo, 'plain'))
    
    try:
        servidor = smtplib.SMTP('smtp.gmail.com', 587)
        servidor.starttls()
        servidor.login(CORREO_EMISOR, CONTRASENA_EMISOR)
        servidor.sendmail(CORREO_EMISOR, CORREO_GERENTE, mensaje.as_string())
        servidor.quit()
        return True
    
    except Exception as e:
        print(f"Error al enviar correo: {e}")
        return False

def enviar_correo_cliente(cita_atendida):
    """
    Envía la notificación al cliente indicando que la cita ha sido procesada 
    y se encuentra "en proceso".
    """
    
    asunto = f"✅ Su Solicitud de Cita para {cita_atendida.servicio} está En Proceso"
    
    cuerpo = f"""
    ¡Estimado(a) {cita_atendida.contacto}!

    Queremos confirmar que su solicitud de cita para **{cita_atendida.servicio}** ha sido **PROCESADA** por nuestro equipo de Paneles Solares.
    
    --- MENSAJE IMPORTANTE ---
    **Su solicitud está en proceso, en breve nos pondremos en contacto con usted.**
    
    Gracias por su paciencia.

    --- COMENTARIO DE NUESTRO EQUIPO (Para su referencia) ---
    {cita_atendida.comentarios if cita_atendida.comentarios else "La gestión ha iniciado."}

    Atentamente,
    El equipo de Agendamiento de Paneles Solares
    """
    
    mensaje = MIMEMultipart()
    mensaje['From'] = CORREO_EMISOR
    mensaje['To'] = cita_atendida.email # Se envía al correo del cliente
    mensaje['Subject'] = asunto
    mensaje.attach(MIMEText(cuerpo, 'plain'))
    
    try:
        servidor = smtplib.SMTP('smtp.gmail.com', 587)
        servidor.starttls()
        servidor.login(CORREO_EMISOR, CONTRASENA_EMISOR)
        servidor.sendmail(CORREO_EMISOR, cita_atendida.email, mensaje.as_string())
        servidor.quit()
        return True
    
    except Exception as e:
        print(f"Error al enviar correo al cliente: {e}")
        return False

def enviar_correo_limpieza_completa():
    """
    Envía el correo de reporte final (GERENTE -> EMISOR) cuando la lista queda vacía.
    """
    asunto = "✅ Confirma Gerente: Tareas de Citas 100% Atendidas y Cerradas"
    cuerpo = """
    Hola Emisor/Sistema,
    Te confirmo que he revisado y completado todas las citas que estaban en estado 'Pendiente'.
    El proceso de gestión se ha ejecutado y **el sistema está libre de tareas pendientes.**
    """
    
    mensaje = MIMEMultipart()
    mensaje['From'] = CORREO_GERENTE 
    mensaje['To'] = CORREO_EMISOR
    mensaje['Subject'] = asunto
    mensaje.attach(MIMEText(cuerpo, 'plain'))
    
    try:
        servidor = smtplib.SMTP('smtp.gmail.com', 587)
        servidor.starttls()
        servidor.login(CORREO_GERENTE, CONTRASENA_GERENTE) 
        servidor.sendmail(CORREO_GERENTE, CORREO_EMISOR, mensaje.as_string())
        servidor.quit()
        return True
    
    except Exception as e:
        print(f"Error al enviar correo de reporte del Gerente: {e}")
        return False


# ----------------------------------------------------
# 4. RUTAS (URLS) DE LA APLICACIÓN
# ----------------------------------------------------

@app.route('/', methods=['GET', 'POST'])
def agendar():
    """Ruta para el formulario de agendamiento (Cliente)."""
    if request.method == 'POST':
        try:
            # 1. Obtener datos y validar fecha
            fecha_cita_str = request.form['fecha_cita']
            fecha_cita_dt = datetime.datetime.strptime(fecha_cita_str, '%Y-%m-%d').date()
            
            if fecha_cita_dt < datetime.date.today():
                flash('La fecha no puede ser en el pasado. Usa formato AAAA-MM-DD.', 'error')
                return redirect(url_for('agendar'))
            
            # 2. Crear objeto Cita
            nueva_cita = Cita(
                empresa=request.form['empresa'],
                contacto=request.form['contacto'],
                telefono=request.form['telefono'],
                email=request.form['email'],
                servicio=request.form['servicio'],
                fecha_cita=fecha_cita_dt
            )

            # 3. Guardar en la base de datos
            db.session.add(nueva_cita)
            db.session.commit()
            
            # 4. Enviar notificación al gerente (EMISOR -> GERENTE)
            if enviar_correo(request.form, fecha_cita_str):
                flash('✅ Cita agendada con éxito. La notificación ha sido enviada al gerente.', 'success')
            else:
                flash('⚠️ Cita guardada, pero falló el envío del correo al gerente.', 'warning')

        except ValueError:
            flash('Error de formato de fecha. Usa AAAA-MM-DD.', 'error')
        except Exception as e:
            flash(f'Error al agendar: {e}', 'error')
        
        return redirect(url_for('agendar'))

    return render_template('agendar.html', SERVICIOS=SERVICIOS)


@app.route('/admin')
def gestor_citas():
    """Ruta para el gestor de citas (Administrador)."""
    citas = Cita.query.order_by(Cita.id.desc()).all()
    return render_template('gestor.html', 
                           citas=citas, 
                           pendiente=ESTADO_PENDIENTE, 
                           atendido=ESTADO_ATENDIDO)

@app.route('/actualizar/<int:cita_id>', methods=['POST'])
def actualizar_cita(cita_id):
    """
    FUNCIÓN FINAL: 
    1. Si es 'Atendido', Notifica al cliente (En Proceso), Borra la cita.
    2. Si no quedan pendientes, Reporte Final (Gerente -> Emisor).
    """
    
    cita = Cita.query.get_or_404(cita_id)
    nuevo_estado = request.form.get('estado')
    cita.comentarios = request.form.get('comentarios', '')
    
    if nuevo_estado == ESTADO_ATENDIDO:
        
        # Guardar el estado/comentario final antes de notificar y borrar
        cita.estado = nuevo_estado
        db.session.commit()
        
        # 1. Notificación al Cliente (En Proceso)
        if enviar_correo_cliente(cita):
            flash(f'Cita ID {cita_id} marcada como ATENDIDA. Notificación enviada al cliente: "En Proceso".', 'success')
        else:
            flash(f'Cita ID {cita_id} marcada como ATENDIDA. Falló el envío del correo al cliente.', 'warning')
        
        # 2. Eliminar la cita permanentemente de la DB
        db.session.delete(cita)
        db.session.commit()
        
        # 3. Verificar si NO quedan citas pendientes
        citas_pendientes_restantes = Cita.query.filter_by(estado=ESTADO_PENDIENTE).count()
        
        if citas_pendientes_restantes == 0:
            # 4. Lógica de Reporte Final del Gerente al Emisor
            if enviar_correo_limpieza_completa():
                flash('✅ Reporte Final enviado. Todas las citas han sido atendidas y borradas.', 'success')
            else:
                flash('⚠️ Falló el envío del reporte final.', 'warning')
        else:
             # Si no hay errores de correo, muestra el mensaje de progreso
             if 'warning' not in get_flashed_messages(with_categories=True):
                flash(f'Cita ID {cita_id} atendida y borrada. Quedan {citas_pendientes_restantes} pendientes.', 'info')


    else:
        # Si el estado es "Pendiente" o solo se actualiza comentario
        cita.estado = nuevo_estado
        db.session.commit()
        flash(f'Cita ID {cita_id} actualizada a {cita.estado}.', 'success')
        
    return redirect(url_for('gestor_citas'))


# ----------------------------------------------------
# 5. INICIO DE LA APLICACIÓN
# ----------------------------------------------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all() 
    app.run(debug=True)
