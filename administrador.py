import pandas as pd
import shutil
import os
from datetime import datetime
import urllib.parse

# =========================
# ARCHIVOS Y CONFIGURACIÓN
# =========================
CLIENTES_FILE = "clientes.xlsx"
CITAS_FILE = "citas.xlsx"
PRODUCTOS_FILE = "productos.xlsx"
VENTAS_FILE = "ventas.xlsx"
EMPLEADOS_FILE = "empleados.xlsx"
GASTOS_FILE = "gastos.xlsx"
SERVICIOS_FILE = "servicios.xlsx"
CATEGORIAS_FILE = "categorias.xlsx"
PROVEEDORES_FILE = "proveedores.xlsx"

TASA_USD = 1.75


# =========================
# LECTURA SEGURA Y BLINDAJE
# =========================
def safe_read(file, columns):
    try:
        # Si no existe el archivo → lo crea limpio
        if not os.path.exists(file):
            df = pd.DataFrame(columns=columns)
            df.to_excel(file, index=False)
            return df

        try:
            df = pd.read_excel(file)
        except:
            return pd.DataFrame(columns=columns)

        # 🔹 Si está completamente vacío o corrupto
        if df is None or df.empty:
            df = pd.DataFrame(columns=columns)
            df.to_excel(file, index=False)
            return df

        modificado = False

        # 🔹 Asegurar columnas obligatorias
        for col in columns:
            if col not in df.columns:
                df[col] = ""
                modificado = True

        # 🔹 Detectar si hay NaN ANTES de limpiar
        if df.isnull().values.any():
            modificado = True

        # 🔹 LIMPIEZA AUTOMÁTICA
        df = df.fillna("")  # elimina NaN
        df.columns = [str(c).strip() for c in df.columns]  # limpia nombres

        # 🔹 (OPCIONAL PRO 🔥) eliminar columnas basura
        columnas_validas = set(columns)
        columnas_actuales = set(df.columns)

        basura = columnas_actuales - columnas_validas
        if basura:
            pass
            # df = df[[col for col in df.columns if col in columnas_validas]]

        # Guardar si hubo cambios
        if modificado:
            try:
                df.to_excel(file, index=False)
            except Exception as e:
                print(f"Error guardando {file}: {e}")

        return df

    except Exception as e:
        print(f"Error leyendo {file}: {e}")
        return pd.DataFrame(columns=columns)

def hacer_backup(archivo):
    carpeta = "backup"

    if not os.path.exists(carpeta):
        os.makedirs(carpeta)

    nombre_archivo = os.path.basename(archivo)  # 🔥 importante
    nombre_backup = f"{carpeta}/{nombre_archivo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

    if os.path.exists(archivo):
        shutil.copy(archivo, nombre_backup)

def obtener_nuevo_id(df):
    if df.empty or "id" not in df.columns:
        return 1
    ids_numericos = pd.to_numeric(df["id"], errors="coerce")
    return int(ids_numericos.max() + 1) if not ids_numericos.isna().all() else 1


def normalizar_texto(texto):
    return str(texto).strip().lower()


# =========================
# INICIALIZADOR (PUNTO 3)
# =========================
def inicializar_excel_admin():
    archivos = {
        CLIENTES_FILE: ["id", "nombre", "telefono"],
        CITAS_FILE: ["cliente_id", "servicio", "fecha", "estado", "empleado"],
        PRODUCTOS_FILE: ["id", "producto", "cantidad", "precio", "categoria", "imagen", "descripcion", "link_pago"],
        VENTAS_FILE: ["cliente_id", "producto", "cantidad", "total", "fecha"],
        EMPLEADOS_FILE: ["id", "nombre", "puesto", "porcentaje"],
        GASTOS_FILE: ["descripcion", "monto", "categoria", "fecha"],
        SERVICIOS_FILE: ["id", "nombre", "precio", "descripcion", "porcentaje_empleado"],
        CATEGORIAS_FILE: ["nombre"],
        PROVEEDORES_FILE: ["id", "nombre_empresa", "nombre_contacto", "telefono", "correo", "producto",
                           "costo_unitario"]
    }
    for file, cols in archivos.items():
        safe_read(file, cols)


# =========================
# GESTIÓN DE CATEGORÍAS
# =========================
def obtener_categorias():
    """
    Lee las categorías desde el Excel para que los filtros
    en la App sean automáticos y dinámicos.
    """
    df = safe_read(CATEGORIAS_FILE, ["nombre"])
    if df.empty:
        # Retorno de seguridad por si el archivo está recién creado
        return ["belleza", "perfumeria", "artesania"]

    # Retorna la lista limpia, sin repetidos y sin valores nulos
    return df["nombre"].dropna().unique().tolist()


def agregar_categoria(nombre):
    """Permite al administrador crear nuevas categorías desde la App"""
    df = safe_read(CATEGORIAS_FILE, ["nombre"])
    nombre_limpio = normalizar_texto(nombre)

    if nombre_limpio not in df["nombre"].apply(normalizar_texto).values:
        nueva = pd.DataFrame([{"nombre": nombre_limpio}])
        df = pd.concat([df, nueva], ignore_index=True)
        df.to_excel(CATEGORIAS_FILE, index=False)
        return True
    return False

def eliminar_categoria(nombre):
    """Elimina una categoría del Excel"""
    df = safe_read(CATEGORIAS_FILE, ["nombre"])

    # Normalizamos igual que cuando agregas
    nombre_limpio = normalizar_texto(nombre)

    # Filtrar (elimina la categoría)
    df = df[~df["nombre"].apply(normalizar_texto).eq(nombre_limpio)]

    # Guardar cambios
    df.to_excel(CATEGORIAS_FILE, index=False)

    return True
# =========================
# PRODUCTOS (CRUD COMPLETO)
# =========================
def obtener_productos():
    return safe_read(PRODUCTOS_FILE,
                     ["id", "producto", "cantidad", "precio", "categoria", "imagen", "descripcion", "link_pago"])


def agregar_producto(nombre, cantidad, precio, categoria, imagen="", descripcion="", link_pago=""):
    df = obtener_productos()
    nuevo_id = obtener_nuevo_id(df)
    nuevo = pd.DataFrame(
        [{"id": nuevo_id, "producto": nombre.strip(), "cantidad": int(cantidad), "precio": float(precio),
          "categoria": categoria, "imagen": imagen, "descripcion": descripcion, "link_pago": link_pago}])
    pd.concat([df, nuevo], ignore_index=True).to_excel(PRODUCTOS_FILE, index=False)


def eliminar_producto(id_prod):  # PUNTO 2
    df = obtener_productos()
    df[pd.to_numeric(df["id"], errors="coerce") != float(id_prod)].to_excel(PRODUCTOS_FILE, index=False)


def actualizar_stock(producto_nombre, cantidad_cambio):
    df = obtener_productos()
    nombre_buscado = normalizar_texto(producto_nombre)
    idx = df["producto"].apply(normalizar_texto) == nombre_buscado
    if idx.any():
        stock_actual = pd.to_numeric(df.loc[idx, "cantidad"], errors="coerce").fillna(0).iloc[0]
        nuevo_stock = int(stock_actual) - int(cantidad_cambio)
        df.loc[idx, "cantidad"] = max(0, nuevo_stock)
        df.to_excel(PRODUCTOS_FILE, index=False)
        return True
    return False


def obtener_servicios():
    # Añadimos 'porcentaje_descuento' a la estructura
    return safe_read(SERVICIOS_FILE,
                     ["id", "nombre", "precio", "descripcion", "porcentaje_empleado", "porcentaje_descuento"])


def agregar_servicio(nombre, precio, descripcion, pct_empleado, pct_descuento):
    df = obtener_servicios()
    nuevo_id = obtener_nuevo_id(df)

    # Limpiamos ambos porcentajes por si escriben el símbolo %
    emp_limpio = str(pct_empleado).replace('%', '').strip() or 0
    desc_limpio = str(pct_descuento).replace('%', '').strip() or 0

    nueva_fila = pd.DataFrame([{
        "id": int(nuevo_id),
        "nombre": str(nombre).strip(),
        "precio": float(precio),
        "descripcion": str(descripcion).strip(),
        "porcentaje_empleado": float(emp_limpio),  # Lo que gana el trabajador
        "porcentaje_descuento": float(desc_limpio)  # La promo para el cliente
    }])

    df_final = pd.concat([df, nueva_fila], ignore_index=True)
    df_final["id"] = pd.to_numeric(df_final["id"]).astype(int)
    df_final.to_excel(SERVICIOS_FILE, index=False)


def eliminar_servicio(id_serv):
    df = obtener_servicios()
    if df.empty: return False
    # Normalización para eliminar fila completa
    df["id"] = df["id"].astype(str).str.replace(".0", "", regex=False).str.strip()
    target = str(id_serv).replace(".0", "").strip()

    df_nuevo = df[df["id"] != target].copy()
    if len(df_nuevo) < len(df):
        df_nuevo.to_excel(SERVICIOS_FILE, index=False)
        return True
    return False


# =========================
# EMPLEADOS (CRUD COMPLETO - PUNTO 1)
# =========================
def obtener_empleados():
    return safe_read(EMPLEADOS_FILE, ["id", "nombre", "puesto", "porcentaje"])


def agregar_empleado(nombre, puesto, porcentaje):
    df = obtener_empleados()
    nuevo_id = obtener_nuevo_id(df)
    nueva = pd.DataFrame([{"id": nuevo_id, "nombre": nombre, "puesto": puesto, "porcentaje": float(porcentaje)}])
    pd.concat([df, nueva], ignore_index=True).to_excel(EMPLEADOS_FILE, index=False)


def eliminar_empleado(id_emp):
    df = obtener_empleados()
    df[pd.to_numeric(df["id"], errors="coerce") != float(id_emp)].to_excel(EMPLEADOS_FILE, index=False)
# =========================
# CITAS Y AGENDA (BLINDADO PRO)
# =========================
def obtener_citas():
    return safe_read(CITAS_FILE, ["id", "cliente_id", "servicio", "fecha", "estado", "empleado"])
def obtener_citas_ocupadas():
    """
    Retorna las fechas/horas ocupadas (no canceladas).
    Usado para bloquear horarios en frontend.
    """
    df = safe_read(CITAS_FILE, ["fecha", "estado"])

    if df.empty:
        return []

    return df[df["estado"] != "Cancelado"]["fecha"].astype(str).tolist()


def validar_horario(fecha_str):
    """
    Valida que la cita esté dentro del horario laboral (8:00 - 19:00).
    Soporta formatos con 'T' o espacio.
    """
    try:
        fmt = "%Y-%m-%dT%H:%M" if "T" in fecha_str else "%Y-%m-%d %H:%M"
        hora = datetime.strptime(fecha_str, fmt).hour
        return 8 <= hora < 19
    except:
        return False

# =========================
# GENERADOR DE ID (GLOBAL Y CORRECTO)
# =========================
def obtener_nuevo_id(df):
    if df.empty or "id" not in df.columns:
        return 1

    ids = pd.to_numeric(df["id"], errors="coerce")

    if ids.dropna().empty:
        return 1

    return int(ids.dropna().max() + 1)


# =========================
# GUARDAR CITA (VERSIÓN FINAL COMPLETA)
# =========================
def guardar_cita(cliente_info, servicio, fecha, empleado, estado="pendiente"):
    """
    Registra la cita. Si cliente_info es ID, busca el nombre.
    Si es texto (turista), guarda el texto directo.
    """
    # 1. Leer con todas las columnas necesarias
    columnas = ["id", "cliente_id", "nombre_cliente", "servicio", "fecha", "estado", "empleado"]
    df = safe_read(CITAS_FILE, columnas)

    # 🔴 Validar horario laboral
    if not validar_horario(fecha):
        return None

    # 🔴 Validar disponibilidad (Mismo empleado en misma fecha)
    existe = df[(df["fecha"].astype(str) == str(fecha)) &
                (df["empleado"] == empleado) &
                (df["estado"] != "Cancelado")]

    if not existe.empty:
        return None  # Ocupado

    # 🟢 PROCESAR CLIENTE (Híbrido: Local o Turista)
    try:
        # Si cliente_info es un número, es un ID de cliente local
        c_id = int(cliente_info)
        nombre_final = obtener_nombre_cliente(c_id)
        id_final = c_id
    except:
        # Si no es número, es un nombre escrito manualmente (Turista)
        nombre_final = str(cliente_info).strip()
        id_final = "MANUAL"

    # 🟢 GENERAR ID DE CITA
    nuevo_id = obtener_nuevo_id(df)

    # 🟢 CREAR DICCIONARIO COMPLETO (Sin que falte nada)
    nueva = {
        "id": int(nuevo_id),
        "cliente_id": id_final,
        "nombre_cliente": nombre_final,  # ✅ Columna que tu tabla busca
        "servicio": servicio,
        "fecha": fecha,
        "empleado": empleado,
        "estado": estado
    }

    # 🟢 GUARDAR
    df = pd.concat([df, pd.DataFrame([nueva])], ignore_index=True)
    df.to_excel(CITAS_FILE, index=False)
    return nuevo_id


# =========================
# OBTENER CITAS (AJUSTADA)
# =========================
def obtener_citas():
    return safe_read(CITAS_FILE, ["id", "cliente_id", "nombre_cliente", "servicio", "fecha", "estado", "empleado"])

# =========================
# CLIENTES
# =========================
def add_cliente_bd(nombre, telefono):
    df = safe_read(CLIENTES_FILE, ["id", "nombre", "telefono"])

    # 🔥 asegurar limpieza de IDs antes de generar uno nuevo
    df["id"] = pd.to_numeric(df.get("id", 0), errors="coerce")

    nuevo_id = obtener_nuevo_id(df)

    nuevo = {
        "id": int(nuevo_id),
        "nombre": str(nombre).strip(),
        "telefono": str(telefono).strip()
    }

    df = pd.concat([df, pd.DataFrame([nuevo])], ignore_index=True)

    # 🔥 asegurar limpieza final antes de guardar
    df["id"] = pd.to_numeric(df["id"], errors="coerce").fillna(0).astype(int)

    df.to_excel(CLIENTES_FILE, index=False)


def eliminar_cliente(id_cliente):
    df = safe_read(CLIENTES_FILE, ["id", "nombre", "telefono"])

    if df.empty:
        return False

    # 🔥 normalizar IDs (CLAVE)
    df["id"] = pd.to_numeric(df["id"], errors="coerce")

    try:
        id_cliente = int(id_cliente)
    except:
        return False

    df = df[df["id"] != id_cliente]

    df.to_excel(CLIENTES_FILE, index=False)

    return True
def obtener_nombre_cliente(cliente_id):
    df = safe_read(CLIENTES_FILE, ["id", "nombre", "telefono"])

    df["id"] = pd.to_numeric(df["id"], errors="coerce")

    fila = df[df["id"] == int(cliente_id)]

    if fila.empty:
        return "Cliente eliminado"

    return fila["nombre"].values[0]


# ============================================================
# ELIMINAR CITA (PROFESIONAL - LIBERACIÓN TOTAL DE HORARIOS)
# ============================================================
def eliminar_cita(id_cita):
    """
    Elimina físicamente la fila del Excel.
    Esto rompe la relación FECHA-EMPLEADO en la base de datos,
    liberando el horario para nuevas citas inmediatamente.
    """
    # 1. Leemos con TODAS las columnas para no perder datos de las otras filas
    columnas_control = ["id", "cliente_id", "nombre_cliente", "servicio", "fecha", "estado", "empleado"]
    df = safe_read(CITAS_FILE, columnas_control)

    if df.empty:
        return False

    try:
        # 2. NORMALIZACIÓN DE ID (Evita errores de float 1.0 vs int 1)
        # Convertimos la columna y el objetivo a string limpio
        df["id"] = df["id"].astype(str).str.replace(".0", "", regex=False).str.strip()
        target = str(id_cita).replace(".0", "").strip()

        # 3. COMPROBACIÓN DE EXISTENCIA
        if target not in df["id"].values:
            print(f"⚠️ El ID {target} no fue localizado en {CITAS_FILE}")
            return False

        # 4. FILTRADO PROFESIONAL (Extirpación de la fila)
        # Creamos un DataFrame que excluye la cita. Al no existir la fila,
        # el empleado y la fecha quedan LIBRES.
        df_limpio = df[df["id"] != target].copy()

        # 5. LIMPIEZA DE RESIDUOS
        # Eliminamos cualquier fila que haya quedado totalmente vacía
        df_limpio = df_limpio.dropna(subset=["id"])

        # 6. ESCRITURA SEGURA
        df_limpio.to_excel(CITAS_FILE, index=False)

        print(f"✅ ÉXITO: Cita {target} eliminada. Horario y Especialista liberados.")
        return True

    except Exception as e:
        print(f"❌ ERROR CRÍTICO al eliminar cita: {e}")
        return False


# ============================================================
# OBTENER CITAS OCUPADAS (SINCRONIZADO CON ELIMINACIÓN)
# ============================================================
def obtener_citas_ocupadas():
    """
    Motor de consulta para el frontend.
    Si una fila fue borrada por eliminar_cita(), este método
    ya no la encontrará, habilitando el botón en la web.
    """
    # Leemos lo mínimo necesario para velocidad
    df = safe_read(CITAS_FILE, ["fecha", "estado"])

    if df.empty:
        return []

    # Solo bloqueamos horarios de citas que existen físicamente
    # y cuyo estado sea diferente a 'Cancelado'
    filtro_ocupadas = (df["estado"].str.lower() != "cancelado")

    lista_fechas = df[filtro_ocupadas]["fecha"].astype(str).unique().tolist()

    return lista_fechas

def finalizar_servicio(fecha, empleado_nombre):
    """
    MOTOR DEL NEGOCIO (VERSIÓN PRO):
    - Valida existencia de cita
    - Aplica descuentos correctamente
    - Calcula comisión sobre valor REAL
    - Evita errores de datos
    - Genera contabilidad limpia
    """

    # 🔹 Leer citas (incluyendo descuentos si existen)
    citas = safe_read(
        CITAS_FILE,
        ["cliente_id", "servicio", "fecha", "estado", "empleado", "descuento_pct"]
    )

    idx = (
        (citas["fecha"].astype(str) == str(fecha)) &
        (citas["empleado"] == empleado_nombre)
    )

    # ❌ Validaciones base
    if not idx.any():
        return "Cita no encontrada"

    if citas.loc[idx, "estado"].values[0] == "Realizado":
        return "Ya procesada"

    # 🔹 Datos base
    serv_nombre = citas.loc[idx, "servicio"].values[0]
    cli_id = citas.loc[idx, "cliente_id"].values[0]

    df_s = obtener_servicios()
    df_e = obtener_empleados()

    # =========================
    # 🔴 VALIDAR SERVICIO
    # =========================
    f_serv = df_s[
        df_s["nombre"].apply(normalizar_texto) == normalizar_texto(serv_nombre)
    ]

    if f_serv.empty:
        return f"Error: el servicio '{serv_nombre}' no existe en la tabla"

    precio_base = float(f_serv["precio"].values[0])

    # =========================
    # 🔴 VALIDAR EMPLEADO
    # =========================
    f_emp = df_e[
        df_e["nombre"].apply(normalizar_texto) == normalizar_texto(empleado_nombre)
    ]

    if f_emp.empty:
        return f"Error: empleado '{empleado_nombre}' no existe"

    porc = float(f_emp["porcentaje"].values[0])

    # =========================
    # 🟡 DESCUENTO (PRO)
    # =========================
    descuento_pct = 0

    if "descuento_pct" in citas.columns:
        try:
            descuento_pct = float(citas.loc[idx, "descuento_pct"].values[0])
        except:
            descuento_pct = 0

    # 🔒 Control de seguridad
    if descuento_pct < 0:
        descuento_pct = 0

    if descuento_pct > 50:
        return "Error: descuento demasiado alto (máx 50%)"

    descuento_valor = precio_base * (descuento_pct / 100)
    precio_final = precio_base - descuento_valor

    # =========================
    # 🟢 COMISIÓN CORRECTA
    # =========================
    # 🔥 CLAVE: sobre lo que paga el cliente
    comision = precio_final * (porc / 100)

    # =========================
    # 🟢 ACTUALIZAR CITA
    # =========================
    citas.loc[idx, "estado"] = "Realizado"
    citas.loc[idx, "precio_base"] = precio_base
    citas.loc[idx, "descuento_pct"] = descuento_pct
    citas.loc[idx, "descuento_valor"] = descuento_valor
    citas.loc[idx, "precio_final"] = precio_final

    citas.to_excel(CITAS_FILE, index=False)

    # =========================
    # 🟢 CONTABILIDAD
    # =========================
    registrar_venta(
        cli_id,
        f"Servicio: {serv_nombre}",
        1,
        precio_final
    )

    agregar_gasto(
        f"Comisión: {empleado_nombre} ({serv_nombre})",
        comision,
        "Nómina",
        estado="pendiente"
    )

# =========================
# REPORTES FINANCIEROS 🔥
# =========================

def reporte_nomina_pendiente():
    """
    Genera resumen de comisiones por empleado.
    Robusta ante errores de formato.
    """

    df_gastos = safe_read(GASTOS_FILE, ["descripcion", "monto", "categoria"])

    if df_gastos.empty:
        return []

    # Filtrar nómina
    nomina = df_gastos[df_gastos["categoria"] == "Nómina"].copy()

    if nomina.empty:
        return []

    # Extraer empleado de forma segura
    nomina["empleado"] = nomina["descripcion"].str.extract(r'Comisión:\s*(.*?)\s*\(')

    # ⚠️ Manejar errores
    nomina["empleado"] = nomina["empleado"].fillna("DESCONOCIDO")

    # Convertir monto a número
    nomina["monto"] = pd.to_numeric(nomina["monto"], errors="coerce").fillna(0)

    # Agrupar
    resumen = nomina.groupby("empleado")["monto"].sum().reset_index()

    # Ordenar
    resumen = resumen.sort_values(by="monto", ascending=False)

    return resumen.to_dict(orient="records")


# =========================
# PROVEEDORES
# =========================
def obtener_proveedores():
    return safe_read(PROVEEDORES_FILE, [
        "id",
        "nombre_empresa",
        "nombre_contacto",
        "telefono",
        "correo",
        "producto",
        "cantidad",
        "costo_unitario"
    ])
def agregar_provider(empresa, contacto, tel, correo, producto, cantidad, costo):
    df = obtener_proveedores()

    nuevo_id = obtener_nuevo_id(df)

    nueva = pd.DataFrame([{
        "id": nuevo_id,
        "nombre_empresa": empresa.strip().lower(),
        "nombre_contacto": contacto,
        "telefono": tel,
        "correo": correo,
        "producto": producto.strip().lower(),
        "cantidad": int(cantidad),
        "costo_unitario": float(costo)
    }])

    df = pd.concat([df, nueva], ignore_index=True)
    df.to_excel(PROVEEDORES_FILE, index=False)


def eliminar_proveedor(id_prov):
    df = obtener_proveedores()
    df = df[pd.to_numeric(df["id"], errors="coerce") != float(id_prov)]
    df.to_excel(PROVEEDORES_FILE, index=False)


# ESTA ES LA FUNCIÓN QUE UNE TODO
def registrar_compra_proveedor(empresa, producto_nombre, cantidad, costo_unitario):
    total = float(costo_unitario) * int(cantidad)

    # 🔥 Guardar en proveedores BIEN
    agregar_provider(
        empresa,
        "Compra Directa",
        "N/A",
        "N/A",
        producto_nombre,
        cantidad,
        costo_unitario
    )

    # 🔥 Guardar gasto
    agregar_gasto(
        f"Compra a {empresa}: {producto_nombre}",
        total,
        "Proveedores"
    )
# =========================
# DASHBOARD PROFESIONAL (PUNTO 4)
# =========================
def obtener_resumen_dashboard(periodo="mes"):
    ventas = safe_read(VENTAS_FILE, ["total", "fecha"])
    gastos = safe_read(GASTOS_FILE, ["monto", "fecha", "categoria"])
    filtro = datetime.now().strftime("%Y-%m") if periodo == "mes" else datetime.now().strftime("%Y-%m-%d")

    df_v = ventas[ventas["fecha"].astype(str).str.contains(filtro)]
    df_g = gastos[gastos["fecha"].astype(str).str.contains(filtro)]

    ingresos = df_v["total"].sum() if not df_v.empty else 0
    egresos = df_g["monto"].sum() if not df_g.empty else 0
    costo_prov = df_g[df_g["categoria"] == "Proveedores"]["monto"].sum() if not df_g.empty else 0

    return {
        "ingresos_brutos": round(ingresos, 2),
        "gastos_totales": round(egresos, 2),
        "utilidad_neta": round(ingresos - egresos, 2),
        "margen_real": round(ingresos - costo_prov, 2),  # PUNTO 4
        "utilidad_usd": round((ingresos - egresos) / TASA_USD, 2)
    }


# =========================
# NOTIFICACIONES (PUNTO 5)
# =========================
def notificar_wa(telefono_admin, mensaje):
    mensaje_cod = urllib.parse.quote(mensaje)
    return f"https://wa.me/{telefono_admin}?text={mensaje_cod}"  # PUNTO 5 corregido


# ==========================================
# AUXILIARES DE CONTABILIDAD (BLINDADOS)
# ==========================================

def registrar_venta(cliente_id, producto, cantidad, total):
    """
    Registra una venta con ID único para permitir su gestión.
    Si no es un servicio, descuenta del inventario.
    """
    # Leemos con 'id' incluido para que el borrado sea posible
    ventas = safe_read(VENTAS_FILE, ["id", "cliente_id", "producto", "cantidad", "total", "fecha"])

    # Generamos nuevo ID único usando la función global
    nuevo_id = obtener_nuevo_id(ventas)

    nueva_fila = {
        "id": int(nuevo_id),
        "cliente_id": cliente_id,
        "producto": producto,
        "cantidad": int(cantidad),
        "total": float(total),
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M")
    }

    # Concatenamos y guardamos la fila completa
    df_resultado = pd.concat([ventas, pd.DataFrame([nueva_fila])], ignore_index=True)
    df_resultado.to_excel(VENTAS_FILE, index=False)

    # Actualizar stock solo si es producto físico
    if "Servicio:" not in str(producto):
        actualizar_stock(producto, cantidad)


def agregar_gasto(desc, monto, cat, estado="pendiente"):
    """
    Registra un gasto o pago de nómina con ID único.
    """
    # Leemos con 'id' incluido
    df = safe_read(GASTOS_FILE, ["id", "descripcion", "monto", "categoria", "fecha", "estado"])

    nuevo_id = obtener_nuevo_id(df)

    nueva_fila = {
        "id": int(nuevo_id),
        "descripcion": desc,
        "monto": float(monto),
        "categoria": cat,
        "fecha": datetime.now().strftime("%Y-%m-%d"),
        "estado": estado
    }

    df_resultado = pd.concat([df, pd.DataFrame([nueva_fila])], ignore_index=True)
    df_resultado.to_excel(GASTOS_FILE, index=False)


# ============================================================
# ELIMINACIÓN FÍSICA PROFESIONAL (LIBERA FILAS COMPLETAS)
# ============================================================
def eliminar_registro_contable(archivo, id_registro):
    """
    Extirpa físicamente una fila de Ventas o Gastos usando su ID.
    Reescribe el archivo omitiendo la fila para que no queden 'fantasmas'.
    """
    try:
        # Leemos el archivo completo (Excel)
        df = pd.read_excel(archivo)
        if df.empty:
            return False

        # Normalizamos el ID para que '1.0' (Excel) coincida con '1' (HTML)
        df["id"] = df["id"].astype(str).str.replace(".0", "", regex=False).str.strip()
        target = str(id_registro).replace(".0", "").strip()

        # Comprobar si el ID existe antes de intentar filtrar
        if target not in df["id"].values:
            print(f"⚠️ ID {target} no localizado en {archivo}")
            return False

        # FILTRADO MAESTRO: Creamos un nuevo DataFrame SIN la fila del ID
        # Al guardar este DF, la fila completa desaparece del Excel.
        df_limpio = df[df["id"] != target].copy()

        # Sobrescribimos el archivo físico
        df_limpio.to_excel(archivo, index=False)
        print(f"✅ Fila {target} extirpada con éxito de {archivo}")
        return True

    except Exception as e:
        print(f"❌ Error crítico en eliminación contable: {e}")
        return False


# ==========================================
# PERSONALIZACIÓN DINÁMICA (MODO PRO)
# ==========================================

def administrador_agrega_columna(archivo, nombre_columna):
    """Crear columna dinámica en cualquier tabla"""
    try:
        df = pd.read_excel(archivo)

        nombre_columna = nombre_columna.strip().replace(" ", "_").lower()

        if not nombre_columna:
            return "❌ Nombre inválido"

        if nombre_columna not in df.columns:
            df[nombre_columna] = ""
            df.to_excel(archivo, index=False)
            return f"✅ Columna '{nombre_columna}' creada"

        return f"ℹ️ La columna '{nombre_columna}' ya existe"

    except Exception as e:
        return f"❌ Error: {e}"


def administrador_elimina_columna(archivo, nombre_columna):
    """Eliminar columna dinámica de cualquier tabla"""
    try:
        df = pd.read_excel(archivo)

        nombre_columna = nombre_columna.strip().replace(" ", "_").lower()

        # 🔥 PROTECCIÓN (columnas base que NO debes borrar)
        columnas_protegidas = ["id"]

        if nombre_columna in columnas_protegidas:
            return f"❌ No puedes eliminar la columna protegida '{nombre_columna}'"

        if nombre_columna in df.columns:
            df = df.drop(columns=[nombre_columna])
            df.to_excel(archivo, index=False)
            return f"🗑️ Columna '{nombre_columna}' eliminada correctamente"

        return f"ℹ️ La columna '{nombre_columna}' no existe"

    except Exception as e:
        return f"❌ Error: {e}"


def obtener_columnas_tabla(archivo):
    """Devuelve todas las columnas de cualquier tabla"""
    try:
        df = pd.read_excel(archivo)
        return df.columns.tolist()
    except:
        return []


def guardar_datos_dinamicos(archivo, **datos):
    """Guardar datos respetando columnas dinámicas"""
    try:
        df = pd.read_excel(archivo)

        # 🔥 crear columnas si no existen
        for col in datos.keys():
            if col not in df.columns:
                df[col] = ""

        nueva_fila = pd.DataFrame([datos])

        df = pd.concat([df, nueva_fila], ignore_index=True)
        df.to_excel(archivo, index=False)

        return "✅ Datos guardados correctamente"

    except Exception as e:
        return f"❌ Error: {e}"