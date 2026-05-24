import pandas as pd
import os

#======================
# 1 cargar
#======================
df = pd.read_csv(
    r"C:\Cursos\Python\proyecto-riesgo-credito-bancario\data\crudos\accepted_2007_to_2018Q4.csv",
    low_memory=False,
    nrows=500000
)

#======================
#2 carpeta de salida
#==================
salida = r"C:\Users\USUARIO\Downloads\diagnostico"
os.makedirs(salida, exist_ok=True)

#=========================
#3 Resumen General Integridad y Dimensiones
#========================
resumen = {
    "total_filas_analizadas": df.shape[0],
    "total_columnas": df.shape[1],
    "duplicados_exactos": df.duplicated().sum(),
    "columnas_todas_nulas": df.columns[df.isnull().all()].tolist()
}
pd.DataFrame([resumen]).to_csv(f"{salida}/resumen_integridad.csv", index=False)

#====================
#4 Calidad de columnas (Nulos y tipos)
#===========================
calidad = pd.DataFrame({
    "tipo_datos": df.dtypes,
    "nulos": df.isnull().sum(),
    "porcentaje_nulos": (df.isnull().sum()/len(df))*100,
    "valores_unicos": df.nunique()
})
calidad.sort_values(by="nulos", ascending=False).to_csv(f"{salida}/calidad_columnas.csv")

#=================
#Estadistica descriptiva
#===================================
df.describe().T.to_csv(f"{salida}/estadistica_numerica.csv")

#===================================
#Cardinalidad y valores(categoricas)
#===================================
cat_cols = df.select_dtypes(include=['object']).columns
cardinalidad = []

for col in cat_cols:
    cardinalidad.append({
        "columna": col,
        "categorias_unica": df[col].nunique(), # Cambiado a nunique para evitar que el csv crezca demasiado
        "ejemplo_valor": df[col].dropna().iloc[0] if not df[col].dropna().empty else "N/A"
    })

pd.DataFrame(cardinalidad).to_csv(f"{salida}/cardinalidad_categorias.csv", index=False)

#====================
#6 Deteccion falsos textos
#============================
def detectar_numeros_en_texto(serie):
    muestra = serie.dropna().astype(str).head(100)
    if muestra.empty: return False
    contiene_digitos = muestra.str.contains(r'\d', regex=True).any()
    return contiene_digitos

falsos_textos = []
for col in cat_cols:
    if detectar_numeros_en_texto(df[col]):
        falsos_textos.append({
            "columna": col,
            "ejemplo": df[col].dropna().iloc[0] if not df[col].dropna().empty else "N/A",
            "parece_numerica": "si"
        })

pd.DataFrame(falsos_textos).to_csv(f"{salida}/posibles_numeros_como_texto.csv", index=False)

#==========================
#7 ANALISIS DE TARGET
#==================
if "loan_status" in df.columns:
    target_info = df["loan_status"].value_counts(dropna=False).reset_index()
    target_info.columns = ['status', 'cantidad']
    target_info["porcentaje"] = (target_info["cantidad"]/len(df))*100
    target_info.to_csv(f"{salida}/analisis_target.csv", index=False)

print("✔ diagnóstico completado")
