"""
Aplicación Principal SIAF - FinanData Investments S.A.
Integra autenticación (bcrypt), validación de datos, análisis visual y auditoría SQLite.
"""
import sqlite3
import pandas as pd
import streamlit as st
from modules.seguridad import (
    inicializar_bd,
    autenticar_usuario,
    generar_hash_integridad,
    registrar_auditoria,
    DB_PATH,
)
from modules.validacion import cargar_archivo, validar_portafolios
from modules.analisis import calcular_resumen_portafolios, grafico_riesgo_rentabilidad

st.set_page_config(page_title="SIAF - FinanData Investments S.A.", layout="wide")
inicializar_bd()

if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
    st.session_state.usuario = ""
    st.session_state.rol = ""

# --- PANTALLA DE LOGIN ---
if not st.session_state.autenticado:
    st.title("🔐 SIAF — FinanData Investments S.A.")
    st.subheader("Acceso Seguro al Sistema Integrado de Análisis Financiero")

    with st.form("login_form"):
        user = st.text_input("Usuario")
        pwd = st.text_input("Contraseña", type="password")
        submit = st.form_submit_button("Iniciar Sesión")

        if submit:
            ok, rol = autenticar_usuario(user, pwd)
            if ok:
                st.session_state.autenticado = True
                st.session_state.usuario = user
                st.session_state.rol = rol
                st.rerun()
            else:
                st.error("Credenciales inválidas. El intento ha sido registrado en auditoría.")
    st.info("Credenciales de demostración: Usuario `admin` | Contraseña `FinanData2026!`")
    st.stop()

# --- PANEL PRINCIPAL ---
st.sidebar.title(f"👤 {st.session_state.usuario}")
st.sidebar.caption(f"Rol: {st.session_state.rol}")
if st.sidebar.button("Cerrar Sesión"):
    registrar_auditoria(st.session_state.usuario, "LOGOUT", "Cierre de sesión manual")
    st.session_state.autenticado = False
    st.rerun()

st.title("📊 Sistema Integrado de Análisis Financiero (SIAF)")
st.markdown("Plataforma segura, trazable y ética para la evaluación de portafolios de inversión.")

archivo = st.file_uploader("Cargar portafolios (.csv o .json)", type=["csv", "json"])

if archivo is not None:
    contenido = archivo.getvalue()
    huella_sha256 = generar_hash_integridad(contenido)

    try:
        df_raw = cargar_archivo(contenido, archivo.name)
        df_valido, reporte_calidad = validar_portafolios(df_raw)
        registrar_auditoria(
            st.session_state.usuario,
            "CARGA_PORTAFOLIO",
            f"Archivo: {archivo.name} | SHA-256: {huella_sha256[:16]}...",
        )

        st.success(f"Archivo validado correctamente. Integridad SHA-256: `{huella_sha256[:24]}...`")

        # Métricas de calidad de datos
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Filas Válidas", reporte_calidad["filas_validas"])
        c2.metric("Duplicados Eliminados", reporte_calidad["duplicados_eliminados"])
        c3.metric("Tipos Inválidos / Nulos", reporte_calidad["nulos_o_tipos_invalidos"])
        c4.metric("Valores Atípicos (IQR)", reporte_calidad["valores_atipicos_detectados"])

        # Análisis comparativo
        st.subheader("Comparativa de Portafolios")
        resumen = calcular_resumen_portafolios(df_valido)
        st.dataframe(resumen, use_container_width=True)

        # Gráfico accesible
        st.plotly_chart(grafico_riesgo_rentabilidad(df_valido), use_container_width=True)

        # Advertencia ética y de transparencia
        st.warning(
            "**Aviso de Transparencia Algorítmica (RA2):** Los indicadores mostrados son de carácter "
            "informativo y no constituyen una decisión automatizada vinculante. Las recomendaciones "
            "requieren supervisión humana para evitar sesgos socioeconómicos."
        )

    except Exception as e:
        st.error(f"Error al procesar el archivo: {e}")

# --- LOG DE AUDITORÍA (TRAZABILIDAD) ---
with st.expander("🛡️ Registro de Auditoría y Trazabilidad (SQLite)"):
    conn = sqlite3.connect(DB_PATH)
    df_log = pd.read_sql_query("SELECT fecha, usuario, accion, detalle FROM auditoria ORDER BY id DESC LIMIT 15", conn)
    conn.close()
    st.dataframe(df_log, use_container_width=True)
    
