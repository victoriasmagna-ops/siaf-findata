""" Cubre las 3 pruebas exigidas por la rúbrica: unidad, integración y flujo de usuario."""
import os
import pandas as pd
from modules.seguridad import inicializar_bd, autenticar_usuario, cifrar_dato, descifrar_dato
from modules.validacion import validar_portafolios
from modules.analisis import calcular_resumen_portafolios


def test_unitario_cifrado_fernet():
    """Prueba Unitaria: Verifica cifrado y descifrado de datos sensibles."""
    rut_original = "12.345.678-9"
    cifrado = cifrar_dato(rut_original)
    assert cifrado != rut_original
    assert descifrar_dato(cifrado) == rut_original


def test_integracion_validacion_y_analisis():
    """Prueba de Integración: Conecta módulo de validación con módulo de análisis."""
    df = pd.DataFrame([
        {"portafolio": "A", "activo": "Bono", "rentabilidad_pct": 5.0, "riesgo_pct": 2.0, "monto_usd": 1000},
        {"portafolio": "A", "activo": "Bono", "rentabilidad_pct": 5.0, "riesgo_pct": 2.0, "monto_usd": 1000},  # Duplicado
        {"portafolio": "B", "activo": "Accion", "rentabilidad_pct": "texto", "riesgo_pct": 10.0, "monto_usd": 2000},  # Tipo inválido
    ])
    df_limpio, reporte = validar_portafolios(df)
    assert reporte["duplicados_eliminados"] == 1
    assert reporte["nulos_o_tipos_invalidos"] == 1

    resumen = calcular_resumen_portafolios(df_limpio)
    assert resumen.loc[0, "capital_total_usd"] == 1000


def test_usuario_autenticacion_bd(tmp_path):
    """Prueba de Usuario (End-to-End): Simula inicio de sesión contra base de datos SQLite."""
    db_test = str(tmp_path / "test_siaf.db")
    inicializar_bd(db_test)
    ok_valido, rol = autenticar_usuario("admin", "FinanData2026!", db_test)
    ok_invalido, _ = autenticar_usuario("admin", "clave_erronea", db_test)

    assert ok_valido is True
    assert rol == "Analista Senior"
    assert ok_invalido is False
    
