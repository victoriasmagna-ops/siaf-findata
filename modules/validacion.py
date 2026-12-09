"""
Módulo de Validación de Datos Financieros (RA3).
Procesa archivos CSV/JSON, valida tipos, elimina duplicados y detecta valores atípicos.
"""
import io
import json
import pandas as pd

COLUMNAS_REQUERIDAS = {"portafolio", "activo", "rentabilidad_pct", "riesgo_pct", "monto_usd"}


def cargar_archivo(archivo_bytes: bytes, nombre_archivo: str) -> pd.DataFrame:
    """Carga un archivo CSV o JSON en un DataFrame de pandas."""
    if nombre_archivo.lower().endswith(".csv"):
        return pd.read_csv(io.BytesIO(archivo_bytes))
    elif nombre_archivo.lower().endswith(".json"):
        datos = json.loads(archivo_bytes.decode("utf-8"))
        return pd.DataFrame(datos)
    else:
        raise ValueError("Formato no soportado. Utilice archivos .csv o .json.")


def validar_portafolios(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """
    Aplica reglas de calidad de datos:
    1. Verificación de esquema (columnas obligatorias).
    2. Conversión segura de tipos numéricos y limpieza de nulos.
    3. Eliminación de duplicados.
    4. Detección de valores atípicos (método IQR en rentabilidad_pct).
    """
    faltantes = COLUMNAS_REQUERIDAS - set(df.columns)
    if faltantes:
        raise ValueError(f"Faltan columnas obligatorias: {', '.join(faltantes)}")

    df_limpio = df.copy()
    filas_iniciales = len(df_limpio)

    # 1. Validación de tipos numéricos
    cols_num = ["rentabilidad_pct", "riesgo_pct", "monto_usd"]
    for col in cols_num:
        df_limpio[col] = pd.to_numeric(df_limpio[col], errors="coerce")

    nulos_eliminados = int(df_limpio[cols_num].isna().any(axis=1).sum())
    df_limpio = df_limpio.dropna(subset=cols_num)

    # 2. Eliminación de duplicados exactos
    antes_dup = len(df_limpio)
    df_limpio = df_limpio.drop_duplicates()
    duplicados_eliminados = antes_dup - len(df_limpio)

    # 3. Detección de valores atípicos (IQR sobre rentabilidad)
    q1 = df_limpio["rentabilidad_pct"].quantile(0.25)
    q3 = df_limpio["rentabilidad_pct"].quantile(0.75)
    iqr = q3 - q1
    lim_inf = q1 - 1.5 * iqr
    lim_sup = q3 + 1.5 * iqr

    df_limpio["es_atipico"] = (
        (df_limpio["rentabilidad_pct"] < lim_inf) | (df_limpio["rentabilidad_pct"] > lim_sup)
    )
    cantidad_atipicos = int(df_limpio["es_atipico"].sum())

    resumen = {
        "filas_iniciales": filas_iniciales,
        "nulos_o_tipos_invalidos": nulos_eliminados,
        "duplicados_eliminados": duplicados_eliminados,
        "valores_atipicos_detectados": cantidad_atipicos,
        "filas_validas": len(df_limpio),
    }
    return df_limpio, resumen

