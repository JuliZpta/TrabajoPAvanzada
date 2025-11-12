import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title="Dashboard Estudiantil - Grupo 050", layout="wide", initial_sidebar_state="expanded")
st.title("📊 Dashboard Estudiantil – Grupo 050")

# ---------- CARGAR DATOS ----------

df = pd.read_excel('ListadoDeEstudiantesGrupo_050 (1).xlsx')

df = df.copy()

df = df.dropna()
df = df.reset_index(drop=True)

# ---------- NORMALIZACIONES BÁSICAS ----------

# Construir Nombre Completo a partir de columnas existentes
if 'Nombre_Estudiante' in df.columns and 'Apellido_Estudiante' in df.columns:
    df['NombreCompleto'] = (df['Nombre_Estudiante'].astype(str).str.strip() + ' ' +
                            df['Apellido_Estudiante'].astype(str).str.strip()).str.replace(r'\s+', ' ', regex=True).str.strip()

df = df.rename(columns={'Estatura': 'Estatura_cm'})


# Si existe la columna 'Peso', convierte sus valores a números (reemplaza comas por puntos para decimales);
# si no existe, crea la columna con valores vacíos (NaN)
if 'Peso' in df.columns:
    df['Peso'] = pd.to_numeric(df['Peso'].astype(str).str.replace(',', '.'), errors='coerce')
else:
    df['Peso'] = np.nan


# Cambiar los valores específicos para JULIAN ZAPATA ARANGO
df.loc[df['NombreCompleto'].str.upper() == 'JULIAN ZAPATA ARANGO', ['Fecha_Nacimiento', 'Estatura_cm']] = ['2004-06-16', 174]
# Calcular la edad a partir de la columna 'Fecha_Nacimiento'

df['Fecha_Nacimiento'] = pd.to_datetime(df['Fecha_Nacimiento'], dayfirst=True, errors='coerce')
df['Edad'] = ((pd.Timestamp.today() - df['Fecha_Nacimiento']).dt.days // 365).astype('Int64')


# IMC (solo cuando haya Peso y Estatura)
df['Estatura_m'] = df['Estatura_cm'] / 100.0
df['IMC'] = df.apply(lambda r: round(r['Peso'] / (r['Estatura_m']**2), 2)
                     if pd.notna(r['Peso']) and pd.notna(r['Estatura_m']) and r['Estatura_m'] > 0 else np.nan, axis=1)

# Clasificación IMC (simple)
def clasificar_imc(imc):
    if pd.isna(imc):
        return pd.NA
    imc = float(imc)
    if imc < 18.5:
        return "Bajo peso (<18.5)"
    elif imc < 25:
        return "Normal (18.5-24.9)"
    elif imc < 30:
        return "Sobrepeso (25-29.9)"
    elif imc < 35:
        return "Obesidad 1(30 - 34.9)"
    elif imc <40:
        return "Obesidad 2(35 . 39,9)"
    else:
        return "Obesisdad 3"

df['Clasificación IMC'] = df['IMC'].apply(clasificar_imc)

# ---------- LIMPIEZA DE TEXTO Y FORMATOS UNIFICADOS ----------

# Convertir textos a formato consistente
cols_texto = ['RH', 'Color_Cabello', 'Barrio_Residencia']
for col in cols_texto:
    if col in df.columns:
        df[col] = df[col].astype(str).str.strip().str.upper()

# Fecha_Nacimiento: mostrar solo la fecha (sin hora)
if 'Fecha_Nacimiento' in df.columns:
    df['Fecha_Nacimiento'] = pd.to_datetime(df['Fecha_Nacimiento'], errors='coerce').dt.date

df['RH'] = df['RH'].astype(str).str.replace(' ', '', regex=True)




# ---------- INTEGRANTES: crear columna segura ----------
integrantes_lista = [
    "JULIAN ZAPATA ARANGO",
    "JUAN JOSÉ ORREGO ARIAS",
    "JUAN PABLO ROLDAN PATIÑO",
    "SANTIAGO CANO FLOREZ"
]

# Asignar Integrante sólo cuando NombreCompleto coincide exactamente con alguno de los integrantes
df['Integrante'] = df['NombreCompleto'].where(df['NombreCompleto'].isin(integrantes_lista), other='OTROS')

# ---------- INTERFAZ (Filtros) ----------
st.sidebar.header(" Filtros")

# Si columnas RH, Color_Cabello, Barrio_Residencia están presentes, usar sus valores; si no, crear vacíos seguros
rh_options = df['RH'].dropna().unique().tolist() if 'RH' in df.columns else []
hair_options = df['Color_Cabello'].dropna().unique().tolist() if 'Color_Cabello' in df.columns else []
barrio_options = df['Barrio_Residencia'].dropna().unique().tolist() if 'Barrio_Residencia' in df.columns else []

sel_rh = st.sidebar.multiselect("Tipo de Sangre (RH)", options=sorted(rh_options), default=sorted(rh_options))
sel_hair = st.sidebar.multiselect("Color de Cabello", options=sorted(hair_options), default=sorted(hair_options))
sel_barrio = st.sidebar.multiselect("Barrio de Residencia", options=sorted(barrio_options), default=sorted(barrio_options))

# Integrantes (usar lista controlada)
sel_integrantes = st.sidebar.multiselect("Integrantes del grupo", options=integrantes_lista, default=[])

# Sliders de edad y estatura: establecer rangos seguros si hay NaNs
edad_min = int(df['Edad'].dropna().min()) if df['Edad'].dropna().size>0 else 0
edad_max = int(df['Edad'].dropna().max()) if df['Edad'].dropna().size>0 else 100
est_min = int(df['Estatura_cm'].dropna().min()) if df['Estatura_cm'].dropna().size>0 else 100
est_max = int(df['Estatura_cm'].dropna().max()) if df['Estatura_cm'].dropna().size>0 else 220

rango_edad = st.sidebar.slider("Rango de Edad", min_value=edad_min, max_value=edad_max, value=(edad_min, edad_max))
rango_est = st.sidebar.slider("Rango de Estatura (cm)", min_value=est_min, max_value=est_max, value=(est_min, est_max))

# ---------- APLICAR FILTROS (todo en orden, sin sobrescribir) ----------
df_filtrado = df.copy()

# RH
if sel_rh:
    df_filtrado = df_filtrado[df_filtrado['RH'].isin(sel_rh)]

# Color de cabello
if sel_hair:
    df_filtrado = df_filtrado[df_filtrado['Color_Cabello'].isin(sel_hair)]

# Barrio
if sel_barrio:
    df_filtrado = df_filtrado[df_filtrado['Barrio_Residencia'].isin(sel_barrio)]

# Integrantes (si se seleccionó al menos uno)
if sel_integrantes:
    df_filtrado = df_filtrado[df_filtrado['Integrante'].isin(sel_integrantes)]

# Sliders (edad y estatura)
df_filtrado = df_filtrado[
    (df_filtrado['Edad'].between(rango_edad[0], rango_edad[1])) &
    (df_filtrado['Estatura_cm'].between(rango_est[0], rango_est[1]))
]

# ---------- MOSTRAR RESULTADOS ----------
columnas_mostrar = [
    "Código", "NombreCompleto", "Fecha_Nacimiento",
    "Edad", "Estatura_cm", "Peso", "RH", "Barrio_Residencia", "IMC", "Clasificación IMC"
]
df_mostrar = df_filtrado[columnas_mostrar].copy()
st.subheader(" Datos filtrados")
st.dataframe(df_mostrar, use_container_width=True)

# KPIs
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Estudiantes", int(len(df_filtrado)))
k2.metric("Edad Promedio", round(df_filtrado['Edad'].mean(), 2) if df_filtrado['Edad'].dropna().size>0 else "N/A")
k3.metric("Estatura Promedio (cm)", round(df_filtrado['Estatura_cm'].mean(), 2) if df_filtrado['Estatura_cm'].dropna().size>0 else "N/A")
k4.metric("Peso Promedio (kg)", round(df_filtrado['Peso'].mean(), 2) if df_filtrado['Peso'].dropna().size>0 else "N/A")
k5.metric("IMC Promedio", round(df_filtrado['IMC'].mean(), 2) if df_filtrado['IMC'].dropna().size>0 else "N/A")

# Gráficos 
st.markdown("###  Distribución por edad y tipo de sangre")
c1, c2 = st.columns([2,1])
with c1:
    if df_filtrado['Edad'].dropna().size>0:
        fig_age = px.histogram(df_filtrado, x='Edad', nbins=10, title='Distribución por Edad')
        fig_age.update_layout(bargap=0.2)
        st.plotly_chart(fig_age, use_container_width=True)
with c2:
    if 'RH' in df_filtrado.columns and df_filtrado['RH'].dropna().size>0:
        fig_rh = px.pie(df_filtrado, names='RH', title='Distribución por Tipo de Sangre')
        st.plotly_chart(fig_rh, use_container_width=True)

st.markdown("### Relaciones y Colores")
c3, c4 = st.columns(2)
with c3:
    fig3 = px.scatter(df_filtrado, x="Estatura_cm", y="Peso", color="Clasificación IMC",
                      title="Relación Estatura vs Peso")
    st.plotly_chart(fig3, use_container_width=True)
with c4:
    # Crear DataFrame con nombres correctos
    color_counts = df_filtrado["Color_Cabello"].value_counts().reset_index()
    color_counts.columns = ["Color_Cabello", "count"]

    # Crear el gráfico de barras
    fig4 = px.bar(
        color_counts,
        x="Color_Cabello",
        y="count",
        title="Distribución por color de Cabello",
        color="Color_Cabello",
        text="count"
    )
    st.plotly_chart(fig4, use_container_width=True)


st.markdown("###  Tallas y Barrios")
c5, c6 = st.columns(2)
with c5:
    if "Talla_Zapato" in df_filtrado.columns:
        fig5 = px.line(df_filtrado, x="Talla_Zapato", y="IMC", title="Distribución de Tallas de Zapato")
        st.plotly_chart(fig5, use_container_width=True)
with c6:
    # Calcular top 10 barrios
    top_barrios = df_filtrado["Barrio_Residencia"].value_counts().head(10).reset_index()
    top_barrios.columns = ["Barrio_Residencia", "count"]

    # Crear gráfico de barras 
    fig6 = px.bar(
        top_barrios,
        x="Barrio_Residencia",
        y="count",
        title="Top 10 Barrios de Residencia",
        text="count",
        color="Barrio_Residencia"
    )
    st.plotly_chart(fig6, use_container_width=True)


# ---------- TOP 5 EXPORTABLES ----------
st.markdown("###  Archivos de Exportación")
top_est = df.nlargest(5, "Estatura_cm")
top_peso = df.nlargest(5, "Peso")

st.download_button(" Descargar Top 5 Mayor Estatura", data=top_est.to_csv(index=False).encode('utf-8'),
                   file_name="Top5_MayorEstatura.csv", mime="text/csv")
st.download_button(" Descargar Top 5 Mayor Peso", data=top_peso.to_csv(index=False).encode('utf-8'),
                   file_name="Top5_MayorPeso.csv", mime="text/csv")

# ---------- RESUMEN ESTADÍSTICO ----------
st.markdown("###  Resumen Estadístico")
resumen = df_filtrado[["Estatura_cm", "Peso", "IMC"]].describe().T
resumen = resumen.T
st.dataframe(resumen.round(2), use_container_width=True)


