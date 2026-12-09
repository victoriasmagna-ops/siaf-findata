"""
Módulo de Análisis Financiero y Visualización Accesible (RA2 / RA3).
Calcula métricas comparativas de portafolios y genera gráficos interactivos.
"""
import pandas as pd
import plotly.express as px


def calcular_resumen_portafolios(df: pd.DataFrame, tasa_libre_riesgo: float = 2.0) -> pd.DataFrame:
    """Agrupa por portafolio calculando capital total, rentabilidad, riesgo y Ratio de Sharpe."""
    resumen = (
        df.groupby("portafolio", as_index=False)
        .agg(
            capital_total_usd=("monto_usd", "sum"),
            rentabilidad_media_pct=("rentabilidad_pct", "mean"),
            riesgo_medio_pct=("riesgo_pct", "mean"),
            cantidad_activos=("activo", "count"),
        )
    )
    resumen["ratio_sharpe"] = (
        (resumen["rentabilidad_media_pct"] - tasa_libre_riesgo)
        / resumen["riesgo_medio_pct"].replace(0, 0.01)
    ).round(2)
    return resumen.round(2)


def grafico_riesgo_rentabilidad(df: pd.DataFrame):
    """Genera un gráfico de dispersión Riesgo vs Rentabilidad con paleta accesible (Safe/Colorblind)."""
    fig = px.scatter(
        df,
        x="riesgo_pct",
        y="rentabilidad_pct",
        size="monto_usd",
        color="portafolio",
        symbol="es_atipico",
        hover_data=["activo", "monto_usd"],
        color_discrete_sequence=px.colors.qualitative.Safe,
        labels={
            "riesgo_pct": "Riesgo / Volatilidad (%)",
            "rentabilidad_pct": "Rentabilidad Esperada (%)",
            "portafolio": "Portafolio",
            "es_atipico": "Atípico (IQR)",
        },
        title="Mapa Comparativo: Riesgo vs. Rentabilidad por Portafolio",
    )
    fig.update_layout(template="plotly_white")
    return fig


