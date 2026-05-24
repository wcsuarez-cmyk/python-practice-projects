import pandas as pd
import os

# ==========================================
# 1. CONFIGURACIÓN DE RUTAS SEGURAS (PUNTO 2)
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def ruta(nombre_archivo):
    """ Retorna la ruta absoluta del archivo para evitar errores de carpeta """
    return os.path.join(BASE_DIR, nombre_archivo)

# ==========================================
# 2. FUNCIÓN DE SINCRONIZACIÓN MEJORADA (PUNTO 1)
# ==========================================
def sincronizar_tabla(path, df_base):
    """
    Crea o actualiza tablas asegurando que las columnas mínimas existan
    sin dañar las columnas dinámicas del administrador.
    """
    try:
        if not os.path.exists(path):
            df_base.to_excel(path, index=False)
            print(f"✅ Archivo creado: {os.path.basename(path)}")
        else:
            df_existente = pd.read_excel(path)
            modificado = False

            # Verificamos columnas mínimas
            for col in df_base.columns:
                if col not in df_existente.columns:
                    # ✅ SOLUCIÓN PRO: Usamos pd.NA para no romper tipos numéricos
                    df_existente[col] = pd.NA
                    modificado = True

            if modificado:
                df_existente.to_excel(path, index=False)
                print(f"🔄 Tabla sincronizada (columnas nuevas añadidas): {os.path.basename(path)}")
            else:
                print(f"ℹ️ Tabla al día: {os.path.basename(path)}")
    except Exception as e:
        print(f"❌ Error en {os.path.basename(path)}: {e}")

# ==========================================
# 3. ESTRUCTURAS BASE (EL CORAZÓN DEL SISTEMA)
# ==========================================

# PROVEEDORES
sincronizar_tabla(ruta("proveedores.xlsx"), pd.DataFrame(columns=[
    "id", "nombre_empresa", "nombre_contacto", "telefono", "correo", "producto", "cantidad", "costo_unitario"
]))

# PRODUCTOS
sincronizar_tabla(ruta("productos.xlsx"), pd.DataFrame(columns=[
    "id", "producto", "cantidad", "precio", "categoria", "imagen", "descripcion", "link_pago"
]))

# SERVICIOS
sincronizar_tabla(ruta("servicios.xlsx"), pd.DataFrame(columns=[
    "id",
    "nombre",
    "precio",
    "descripcion",
    "porcentaje_empleado",
    "porcentaje_descuento"
]))


# EMPLEADOS
sincronizar_tabla(ruta("empleados.xlsx"), pd.DataFrame(columns=[
    "id", "nombre", "puesto", "porcentaje"
]))

# CITAS
sincronizar_tabla(ruta("citas.xlsx"), pd.DataFrame(columns=[
    "cliente_id","nombre", "servicio", "fecha", "estado", "empleado"
]))

# VENTAS
sincronizar_tabla(ruta("ventas.xlsx"), pd.DataFrame(columns=[
    "cliente_id", "producto", "cantidad", "total", "fecha"
]))

# GASTOS
sincronizar_tabla(ruta("gastos.xlsx"), pd.DataFrame(columns=[
    "descripcion", "monto", "categoria", "fecha"
]))

# CATEGORIAS (PUNTO 3: ESTRUCTURA ESTABLE)
sincronizar_tabla(ruta("categorias.xlsx"), pd.DataFrame(
    columns=["nombre"],
    data=[["belleza"], ["perfumeria"], ["artesania"]]
))

print("\n🚀 BASE DE DATOS SIRENA LISTA, BLINDADA Y SINCRONIZADA")
