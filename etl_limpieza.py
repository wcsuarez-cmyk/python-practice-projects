import pandas as pd
import os
from codigos.limpieza import ejecutar_limpieza

# =========================
# 0. BASE DEL PROYECTO
# =========================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# =========================
# 1. CARGA
# =========================
ruta = os.path.join(
    BASE_DIR,
    "data",
    "crudos",
    "accepted_2007_to_2018Q4.csv"
)

if not os.path.exists(ruta):
    raise FileNotFoundError(f"❌ No se encontró el archivo: {ruta}")

df = pd.read_csv(ruta, low_memory=False)
print(f"📦 Datos cargados: {df.shape}")

# =========================
# 2. LIMPIEZA
# =========================
print("🧹 Iniciando limpieza...")
df_limpio = ejecutar_limpieza(df)
print(f"✔ Datos después de limpieza: {df_limpio.shape}")

print(f"✅ Columnas finales: {len(df_limpio.columns)}")
print(f"📊 Distribución del Target (0=Bueno, 1=Malo):\n{df_limpio['target'].value_counts(normalize=True)}")

# =========================
# 3. GUARDAR EN DOWNLOADS
# =========================
salida = os.path.join(os.path.expanduser("~"), "Downloads", "dataset_limpio")
os.makedirs(salida, exist_ok=True)

ruta_final = os.path.join(salida, "dataset_limpio.csv")

df_limpio.to_csv(ruta_final, index=False, float_format='%.4f')

print(f"💾 Dataset limpio guardado en: {ruta_final}")