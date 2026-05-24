from flask import Flask, render_template, request, redirect, session, flash, url_for
import pandas as pd
import os
import json
from datetime import datetime, timedelta
from werkzeug.security import check_password_hash
import urllib.parse
import random

# ==========================================
# ADMIN IMPORTS (TODOS LOS MOTORES CONECTADOS)
# ==========================================
from administrador import (
    # PRODUCTOS
    agregar_producto, eliminar_producto, obtener_productos,
    #CATEGORIAS
    agregar_categoria, eliminar_categoria,

    # EMPLEADOS
    agregar_empleado, eliminar_empleado, obtener_empleados,

    # SERVICIOS
    obtener_servicios, agregar_servicio, eliminar_servicio,

    # PROVEEDORES
    obtener_proveedores, agregar_provider, eliminar_proveedor, registrar_compra_proveedor,

    # CITAS
    guardar_cita, obtener_citas, obtener_citas_ocupadas, eliminar_cita, finalizar_servicio,

    # CONTABILIDAD
    registrar_venta, agregar_gasto, eliminar_registro_contable, obtener_resumen_dashboard,

    # STOCK / INVENTARIO
    actualizar_stock, obtener_categorias,

    # CLIENTES
    add_cliente_bd, eliminar_cliente,

    # ARCHIVOS
    CITAS_FILE, VENTAS_FILE, PRODUCTOS_FILE, EMPLEADOS_FILE,
    PROVEEDORES_FILE, SERVICIOS_FILE, GASTOS_FILE,

    # UTILIDADES
    safe_read, validar_horario
)
app = Flask(__name__)
app.secret_key = "sirena123"

# Configuración de carpetas y subida de archivos
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# ==========================================
# GESTIÓN DE IDIOMA Y APOYO
# ==========================================
TEXTOS = {
    "es": {
        "compra_ok": "¡Pedido confirmado! Nos contactaremos pronto 💖",
        "login_error": "❌ Usuario o contraseña incorrectos",
        "cita_ok": "Cita registrada con éxito 💖",
        "cita_error": "❌ El empleado ya tiene una cita a esa hora",
        "codigo_error": "❌ Código incorrecto",
        "codigo_expirado": "⏰ Código expirado"
    },
    "en": {
        "compra_ok": "Order confirmed! We will contact you soon 💖",
        "login_error": "❌ Incorrect username or password",
        "cita_ok": "Appointment booked successfully 💖",
        "cita_error": "❌ Employee busy at that time",
        "codigo_error": "❌ Incorrect code",
        "codigo_expirado": "⏰ Code expired"
    },
    "nl": {
        "compra_ok": "Bestelling bevestigd! We nemen snel contact op 💖",
        "login_error": "❌ Onjuiste gebruikersnaam of woord",
        "cita_ok": "Afspraak succesvol geboekt 💖",
        "cita_error": "❌ Medewerker bezet op dat moment",
        "codigo_error": "❌ Onjuiste code",
        "codigo_expirado": "⏰ Code verlopen"
    },
    "de": {
        "compra_ok": "Bestellung bestätigt! Wir melden uns bald 💖",
        "login_error": "❌ Benutzername o. Passwort falsch",
        "cita_ok": "Termin erfolgreich gebucht 💖",
        "cita_error": "❌ Mitarbeiter zu dieser Zeit besetzt",
        "codigo_error": "❌ Falscher Code",
        "codigo_expirado": "⏰ Code abgelaufen"
    },
    "fr": {
        "compra_ok": "Commande confirmée ! Nous vous contacterons bientôt 💖",
        "login_error": "❌ Identifiant ou mot de passe incorrect",
        "cita_ok": "Rendez-vous enregistré con éxito 💖",
        "cita_error": "❌ Employé déjà occupé à cette heure",
        "codigo_error": "❌ Code incorrect",
        "codigo_expirado": "⏰ Code expiré"
    },
    "zh": {
        "compra_ok": "订单已确认！我们会尽快联系您 💖",
        "login_error": "❌ 用户名或密码错误",
        "cita_ok": "预约成功 💖",
        "cita_error": "❌ 该时间段员工已有预约",
        "codigo_error": "❌ 验证码错误",
        "codigo_expirado": "⏰ 验证码已过期"
    }
}


def t(key):
    """ Función de traducción con respaldo en español """
    lang = session.get("lang", "es")
    return TEXTOS.get(lang, TEXTOS["es"]).get(key, key)


def generar_codigo():
    """ Genera código de verificación OTP """
    return str(random.randint(100000, 999999))


@app.before_request
def detectar_idioma():
    if "lang" not in session:
        browser_lang = request.headers.get("Accept-Language", "es").lower()

        if browser_lang.startswith("en"):
            session["lang"] = "en"
        elif browser_lang.startswith("nl"):
            session["lang"] = "nl"
        elif browser_lang.startswith("de"):
            session["lang"] = "de"
        elif browser_lang.startswith("fr"):
            session["lang"] = "fr"
        elif browser_lang.startswith("zh"):
            session["lang"] = "zh"
        else:
            session["lang"] = "es"


@app.route("/cambiar-idioma/<lang>")
def cambiar_idioma(lang):
    """ Cambia el idioma y retorna a la página anterior """
    if lang in TEXTOS:
        session["lang"] = lang
        session.modified = True
    return redirect(request.referrer or "/")

@app.context_processor
def inject_textos():
    return dict(t=t, lang=session.get("lang", "es"))
# ==========================================
# RUTAS PÚBLICAS (CLIENTES)
# ==========================================
@app.route("/")
def index():
    return render_template("index.html", lang=session.get("lang", "es"))


@app.route("/servicios")
def ver_servicios():
    df_serv = obtener_servicios().fillna("")
    return render_template("servicios.html",
                           servicios=df_serv.to_dict(orient='records'),
                           lang=session.get("lang", "es"))


@app.route("/productos")
def ver_productos():
    df_prod = obtener_productos().fillna("")
    lista_categorias = obtener_categorias()
    return render_template("productos.html",
                           productos=df_prod.to_dict(orient='records'),
                           lang=session.get("lang", "es"),
                           categorias=lista_categorias)


@app.route("/comprar", methods=["POST"])
def comprar():
    """ Procesa el carrito, descuenta stock y registra ventas """
    nombre = request.form.get("nombre")
    tel = request.form.get("telefono")
    carrito_json = request.form.get("carrito")
    total = float(request.form.get("total", 0))

    if carrito_json:
        try:
            items = json.loads(carrito_json)
            for item in items:
                # Descuenta del inventario
                actualizar_stock(item['nombre'], 1)
                # Registra la venta individual en ventas.xlsx
                registrar_venta(f"{nombre} ({tel})", f"Producto: {item['nombre']}", 1, item['precio'])
        except:
            # Respaldo en caso de error en el JSON
            registrar_venta(f"{nombre} ({tel})", "Venta Global Carrito", 1, total)

    # Retorna al index con el mensaje de confirmación traducido
    return render_template("index.html",
                           mensaje=t("compra_ok"),
                           lang=session.get("lang", "es"))


# ==========================================
# LOGIN OTP (CLIENTES)
# ==========================================
@app.route("/login-otp", methods=["GET", "POST"])
def login_otp():
    if request.method == "POST":
        telefono = request.form.get("telefono", "").replace(" ", "").replace("+", "")
        if not telefono:
            return redirect("/login-otp")
        codigo = generar_codigo()
        session.update({
            "otp_codigo": codigo,
            "otp_tel": telefono,
            "otp_expira": (datetime.now() + timedelta(minutes=7)).isoformat()
        })
        mensaje = urllib.parse.quote(f"Tu código SIRENA es: {codigo}")
        session["redirect_whatsapp"] = f"https://wa.me{telefono}?text={mensaje}"
        return redirect("/verificar")
    return render_template("login_clientes.html", lang=session.get("lang", "es"))


@app.route("/verificar", methods=["GET", "POST"])
def verificar():
    if request.method == "POST":
        codigo_user = request.form.get("codigo")
        expira = session.get("otp_expira")
        if not expira or datetime.now() > datetime.fromisoformat(expira):
            session.clear()
            return render_template("login_clientes.html", error=t("codigo_expirado"), lang=session.get("lang", "es"))
        if codigo_user == session.get("otp_codigo"):
            session["user"] = True
            return redirect("/")
        return render_template("verificar.html", error=t("codigo_error"), lang=session.get("lang", "es"))
    link = session.pop("redirect_whatsapp", None)
    return render_template("verificar.html", lang=session.get("lang", "es"), link_whatsapp=link)


@app.route("/agendar", methods=["GET", "POST"])
def agendar():
    servicios = [r["nombre"] for _, r in obtener_servicios().iterrows()]
    empleados = [r["nombre"] for _, r in obtener_empleados().iterrows()]
    if request.method == "POST":
        if not session.get("user"):
            return redirect("/login-otp")
        fecha = request.form.get("fecha")
        cliente = session.get("otp_tel")
        servicio = request.form.get("servicio")
        empleado = request.form.get("empleado")
        guardar_cita(cliente, servicio, fecha, empleado)
        return render_template("index.html", mensaje=t("cita_ok"), lang=session.get("lang", "es"))
    return render_template("agendar.html", servicios=servicios, empleados=empleados,
                           horarios_ocupados=obtener_citas_ocupadas(), lang=session.get("lang", "es"),
                           numero_whatsapp="584120000000")


# ==========================================
# ADMINISTRACIÓN (PROTEGIDA)
# ==========================================
@app.route("/sirena-admin-privado-2026", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user, password = request.form["user"], request.form["pass"]
        if user == "sirena.karina" and check_password_hash(
                "scrypt:32768:8:1$1cFnLx9zbHOO9riP$47116535094d536c6e84cf9a3189efdb924b2ecd8b13a68dc01508be77eef0bf3526aa74e41f3c1f966a151172ad7c0abe5d33b5b66a73fb06c88d55e9af53aa",
                password):
            session["admin"] = True
            return redirect("/admin")
        return render_template("login.html", error=t("login_error"), lang=session.get("lang", "es"))
    return render_template("login.html", lang=session.get("lang", "es"))

@app.route("/admin")
def admin_panel():
    if not session.get("admin"):
        return redirect("/sirena-admin-privado-2026")

    resumen = obtener_resumen_dashboard(periodo="mes")

    productos = obtener_productos().fillna("").to_dict(orient='records')
    empleados = obtener_empleados().to_dict(orient='records')
    proveedores = obtener_proveedores().to_dict(orient='records')
    servicios = obtener_servicios().to_dict(orient='records')

    ventas = safe_read(
        VENTAS_FILE,
        ["cliente_id", "producto", "cantidad", "total", "fecha"]
    ).to_dict(orient='records')

    gastos = safe_read(
        GASTOS_FILE,
        ["descripcion", "monto", "categoria", "fecha"]
    ).to_dict(orient='records')

    # =========================
    # CITAS
    # =========================
    df_citas = safe_read(
        CITAS_FILE,
        ["cliente_id", "servicio", "fecha", "estado", "empleado"]
    )

    citas = df_citas.to_dict(orient='records') if not df_citas.empty else []

    # =========================
    # CLIENTES MAP
    # =========================
    clientes = safe_read("clientes.xlsx", ["id", "nombre", "telefono"]).to_dict(orient='records')

    clientes_dict = {
        int(c["id"]): c["nombre"]
        for c in clientes
        if str(c.get("id", "")).isdigit()
    }

    # =========================
    # ENRIQUECER CITAS
    # =========================
    for c in citas:
        try:
            c["cliente_nombre"] = clientes_dict.get(int(c["cliente_id"]), "Cliente eliminado")
        except:
            c["cliente_nombre"] = "Cliente eliminado"

    return render_template(
        "admin.html",
        resumen=resumen,
        productos=productos,
        empleados=empleados,
        proveedores=proveedores,
        servicios=servicios,
        citas=citas,
        ventas=ventas,
        gastos=gastos,
        categorias=obtener_categorias(),
        clientes=clientes,
        lang=session.get("lang", "es")
    )


# --- ACCIONES ADMINISTRATIVAS ---
@app.route("/add_cita_manual", methods=["POST"])
def add_cita_manual():
    if not session.get("admin"):
        return redirect("/login")

    cliente = request.form.get("cliente_id")
    servicio = request.form.get("servicio")
    fecha = request.form.get("fecha")
    empleado = request.form.get("empleado")

    guardar_cita(cliente, servicio, fecha, empleado)

    return redirect("/admin")
@app.route("/finalizar_cita", methods=["POST"])
def finalizar_cita():
    id_cita = request.form.get("id")

    citas = obtener_citas()
    cita = citas[citas["id"] == int(id_cita)]

    if cita.empty:
        return "Cita no encontrada"

    fecha = cita.iloc[0]["fecha"]
    empleado = cita.iloc[0]["empleado"]

    finalizar_servicio(fecha, empleado)

    return redirect("/admin")

@app.route("/add_cita", methods=["POST"])
def add_cita():
    if not session.get("admin"):
        return redirect("/login")

    cliente = request.form.get("cliente", "").strip()
    servicio = request.form.get("servicio", "").strip()
    fecha = request.form.get("fecha", "").strip()
    empleado = request.form.get("empleado", "").strip()

    # 🔴 VALIDAR CAMPOS VACÍOS
    if not cliente or not servicio or not fecha or not empleado:
        flash("❌ Todos los campos son obligatorios", "danger")
        return redirect("/admin")

    # 🔴 VALIDAR HORARIO LABORAL
    if not validar_horario(fecha):
        flash("⏰ Horario inválido (8:00 AM - 7:00 PM)", "warning")
        return redirect("/admin")

    # 🔴 INTENTAR GUARDAR
    id_cita = guardar_cita(cliente, servicio, fecha, empleado, estado="pendiente")

    if not id_cita:
        flash("❌ El horario ya está ocupado para este especialista", "danger")
        return redirect("/admin")

    flash("✅ Cita agregada correctamente", "success")
    return redirect("/admin")

@app.route("/add_product", methods=["POST"])
def add_product():
    if session.get("admin"):
        file = request.files.get("imagen")
        filename = file.filename if file and file.filename != "" else ""
        if file and filename != "":
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        agregar_producto(request.form["nombre"], request.form["cantidad"], request.form["precio"],
                         request.form["categoria"], filename, descripcion=request.form.get("descripcion", ""))
    return redirect("/admin")

@app.route("/delete_product", methods=["POST"])
def delete_product():
    if session.get("admin"):
        id_prod = request.form.get("id")
        eliminar_producto(id_prod)
    return redirect("/admin")

@app.route("/add_service", methods=["POST"])
def add_service():
    if session.get("admin"):
        # ✅ CAPTURAMOS AMBOS PORCENTAJES
        nombre = request.form.get("nombre")
        precio = request.form.get("precio")
        descripcion = request.form.get("descripcion", "")

        # Estas dos deben coincidir con los 'name' del HTML que te pasé
        pct_empleado = request.form.get("porcentaje_empleado", 0)
        pct_descuento = request.form.get("porcentaje_descuento", 0)

        # ✅ LLAMAMOS A LA FUNCIÓN CON TODOS LOS PARÁMETROS
        agregar_servicio(nombre, precio, descripcion, pct_empleado, pct_descuento)

    return redirect("/admin")


@app.route("/delete_service", methods=["POST"])
def delete_service():
    if session.get("admin"):
        id_serv = request.form.get("id")
        if id_serv:
            eliminar_servicio(id_serv)
    return redirect("/admin")


@app.route("/delete_cita", methods=["POST"])
def delete_cita():
    if not session.get("admin"):
        return redirect("/login")

    cita_id = request.form.get("id")

    if not cita_id:
        print("❌ ID vacío")
        return redirect("/admin")

    eliminar_cita(cita_id)

    return redirect("/admin")



@app.route("/whatsapp_reporte")
def whatsapp_reporte():
    if session.get("admin"):
        from administrador import generar_link_whatsapp_cierre
        return redirect(generar_link_whatsapp_cierre("584120000000", request.args.get("periodo", "dia")))
    return redirect("/admin")


# ==========================================
# --- RUTAS DE GESTIÓN DE CLIENTES ---
# ==========================================

@app.route("/add_cliente", methods=["POST"])
def agregar_cliente_route():
    """ Recibe los datos del formulario y los guarda en la base de datos """
    if session.get("admin"):
        nombre = request.form.get("nombre")
        telefono = request.form.get("telefono")

        # ✅ CORREGIDO: Usamos el nombre exacto que tienes en administrador.py
        add_cliente_bd(nombre, telefono)

    return redirect("/admin")


@app.route("/delete_cliente", methods=["POST"])
def delete_cliente():
    """ Elimina la fila completa del cliente para que no aparezca más """
    if not session.get("admin"):
        return redirect("/admin")

    cliente_id = request.form.get("id")

    if not cliente_id:
        print("❌ Error: No se recibió un ID de cliente para eliminar")
        return redirect("/admin")

    # ✅ CORREGIDO: Usamos la función del administrador para que el filtrado
    # sea por fila completa y no deje rastros en el Excel.
    if eliminar_cliente(cliente_id):
        print(f"✅ Cliente {cliente_id} eliminado físicamente")
    else:
        print(f"⚠️ No se pudo encontrar al cliente {cliente_id} para borrar")

    return redirect("/admin")


@app.route("/add_employee", methods=["POST"])
def add_employee():
    if session.get("admin"):
        nombre = request.form.get("nombre")
        puesto = request.form.get("puesto")
        porcentaje = request.form.get("porcentaje")

        agregar_empleado(nombre, puesto, porcentaje)

    return redirect("/admin")

@app.route("/delete_employee", methods=["POST"])
def delete_employee():
    if session.get("admin"):
        empleado_id = request.form.get("id")

        eliminar_empleado(empleado_id)

    return redirect("/admin")

@app.route("/add_venta_manual", methods=["POST"])
def add_venta_manual():
    if session.get("admin"):
        producto = request.form.get("producto")
        cantidad = request.form.get("cantidad")
        total = request.form.get("total")
        # Usamos la función de contabilidad que ya tienes
        registrar_venta("MANUAL", producto, cantidad, total)
    return redirect("/admin")

@app.route("/delete_venta", methods=["POST"])
def delete_venta():
    if session.get("admin"):
        id_venta = request.form.get("id")
        # Función para limpiar el Excel de ventas
        eliminar_registro_contable(VENTAS_FILE, id_venta)
    return redirect("/admin")

@app.route("/add_gasto_manual", methods=["POST"])
def add_gasto_manual():
    if session.get("admin"):
        desc = request.form.get("descripcion")
        monto = request.form.get("monto")
        cat = request.form.get("categoria")
        # Usamos la función de gastos que ya tienes
        agregar_gasto(desc, monto, cat)
    return redirect("/admin")

@app.route("/delete_gasto", methods=["POST"])
def delete_gasto():
    if session.get("admin"):
        id_gasto = request.form.get("id")
        # Función para limpiar el Excel de gastos
        eliminar_registro_contable(GASTOS_FILE, id_gasto)
    return redirect("/admin")

@app.route('/registrar_compra', methods=['POST'])
def registrar_compra_unica():
    if not session.get("admin"):
        return redirect('/login')

    try:
        empresa = request.form.get('empresa')
        producto = request.form.get('producto')
        cantidad = request.form.get('cantidad')
        costo = request.form.get('costo')

        # 🔥 VALIDACIÓN REAL
        if not empresa or not producto or not cantidad or not costo:
            print("❌ Datos incompletos")
            return redirect('/admin')

        # 🔥 CONVERSIÓN SEGURA (CLAVE)
        cantidad = int(cantidad)
        costo = float(costo)

        registrar_compra_proveedor(empresa, producto, cantidad, costo)

        print("✅ Compra registrada correctamente")

    except Exception as e:
        print("❌ ERROR REAL:", e)

    return redirect('/admin')

@app.route("/delete_proveedor", methods=["POST"])
def delete_proveedor():
    if session.get("admin"):
        id_prov = request.form.get("id")
        if id_prov:
            eliminar_proveedor(id_prov)
    return redirect("/admin")

@app.route("/admin_add_column", methods=["POST"])
def admin_add_column():
    if not session.get("admin"):
        return redirect("/admin")

    try:
        tabla = request.form.get("tabla")
        columna = request.form.get("columna")

        if not tabla or not columna:
            flash("❌ Datos incompletos", "danger")
            return redirect("/admin")

        rutas = {
            "proveedores.xlsx": PROVEEDORES_FILE,
            "productos.xlsx": PRODUCTOS_FILE,
            "empleados.xlsx": EMPLEADOS_FILE,
            "ventas.xlsx": VENTAS_FILE,
            "gastos.xlsx": GASTOS_FILE,
            "citas.xlsx": CITAS_FILE,
            "clientes.xlsx": "clientes.xlsx"
        }

        archivo_real = rutas.get(tabla)

        if not archivo_real:
            flash("❌ Tabla no válida", "danger")
            return redirect("/admin")

        import os
        if not os.path.exists(archivo_real):
            flash("❌ Archivo no encontrado", "danger")
            return redirect("/admin")

        from administrador import administrador_agrega_columna

        resultado = administrador_agrega_columna(archivo_real, columna)

        flash(resultado, "success")

    except Exception as e:
        flash(f"❌ Error: {e}", "danger")

    return redirect("/admin")

@app.route("/admin_delete_column", methods=["POST"])
def admin_delete_column():
    if not session.get("admin"):
        return redirect("/sirena-admin-privado-2026")

    tabla = request.form.get("tabla")
    columna = request.form.get("columna")

    if not tabla or not columna:
        print("❌ Datos incompletos")
        return redirect("/admin")

    try:
        rutas = {
            "proveedores.xlsx": PROVEEDORES_FILE,
            "productos.xlsx": PRODUCTOS_FILE,
            "empleados.xlsx": EMPLEADOS_FILE,
            "ventas.xlsx": VENTAS_FILE,
            "gastos.xlsx": GASTOS_FILE,
            "citas.xlsx": CITAS_FILE,
            "clientes.xlsx": "clientes.xlsx"
        }

        archivo_real = rutas.get(tabla)

        if not archivo_real:
            print("❌ Tabla no válida")
            return redirect("/admin")

        df = pd.read_excel(archivo_real)

        columna = columna.strip().lower().replace(" ", "_")

        if columna in df.columns:
            df = df.drop(columns=[columna])
            df.to_excel(archivo_real, index=False)
            print(f"✅ Columna {columna} eliminada de {tabla}")
        else:
            print("⚠️ La columna no existe")

    except Exception as e:
        print("❌ Error eliminando columna:", e)

    return redirect("/admin")

@app.route("/add_categoria", methods=["POST"])
def add_categoria():
    if session.get("admin"):
        nombre = request.form.get("nombre", "").strip()

        if not nombre:
            flash("❌ Nombre de categoría vacío", "danger")
            return redirect("/admin")

        if agregar_categoria(nombre):
            flash("✅ Categoría agregada", "success")
        else:
            flash("⚠️ La categoría ya existe", "warning")

    return redirect("/admin")
@app.route("/delete_categoria", methods=["POST"])
def delete_categoria():
    if session.get("admin"):
        nombre = request.form.get("nombre", "").strip()

        if nombre:
            eliminar_categoria(nombre)
            flash("🗑️ Categoría eliminada", "success")
        else:
            flash("❌ Error al eliminar categoría", "danger")

    return redirect("/admin")
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
