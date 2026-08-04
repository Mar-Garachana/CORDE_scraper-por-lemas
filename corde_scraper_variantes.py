# corde_scraper_variantes.py — Descarga de PÁRRAFOS del CORDE para varias
# variantes ortográficas de un lema, leídas desde un Excel.
#
# Copyright (C) 2026  Mar Garachana Camarero, Universitat de Barcelona
#
# Obra derivada del script original de Elia Puertas
# (https://github.com/eliapuertas/Extraccion_de_concordanciasCORDE) y de su
# versión ampliada (https://github.com/Mar-Garachana/corde-scraper).
# Reutiliza funciones de corde_scraper.py, que debe estar en la MISMA carpeta
# que este archivo.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# -----------------------------------------------------------------------------
# QUÉ HACE
# -----------------------------------------------------------------------------
# Lee un Excel con dos columnas, "Lema" y "Variante" (una fila por forma), y
# para cada VARIANTE:
#   1. abre la página de consulta del CORDE y escribe la variante en el cajetín,
#   2. espera a que TÚ ajustes los filtros que quieras (época, medio, país…) y
#      pulses "Buscar" (así cada variante puede llevar filtros distintos),
#   3. recoge todos los párrafos: si la consulta supera los ~1000 casos usa el
#      motor masivo (tandas de 20 documentos); si no, los recupera directamente,
#   4. añade a cada fila las columnas "Lema" y "Variante".
# Al final une todos los párrafos de todas las variantes en un único Excel/CSV.
#
# El CORDE distingue mayúsculas y ç, así que cada variante es una búsqueda
# distinta (no se eliminan duplicados).
#
# USO (junto a corde_scraper.py, en la misma carpeta):
#   python3 corde_scraper_variantes.py -i "Formas para buscar.xlsx" -b chrome -v
#   py      corde_scraper_variantes.py -i "Formas para buscar.xlsx" -b edge   -v
#
#   -i/--input   : ruta del Excel con columnas Lema y Variante (obligatorio).
#   --auto       : pulsa "Buscar" automáticamente, sin esperar a filtros manuales
#                  (busca cada variante en todo el CORDE).
# -----------------------------------------------------------------------------

import re
import time
import logging
import argparse
from pathlib import Path

import pandas as pd
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.common.exceptions import StaleElementReferenceException

# Todo lo necesario vive ahora en corde_scraper.py (que integra el modo masivo).
from corde_scraper import (
    configurar_driver,
    extraer_parrafos,
    guardar_resultados,
    URL_CORDE,
    TIPO1_VALUES,
    MAX_DOCS_DEFAULT,
    es_lista_de_documentos,
    recolectar_masivo,
    recoger_segun_tamano,
    _aceptar_alerta_si_hay,
)


def leer_variantes(ruta):
    """
    Lee el Excel y devuelve una lista de pares (lema, variante).
    Acepta las columnas 'Lema' y 'Variante' (sin distinguir mayúsculas).
    Si falta la columna 'Lema', se usa la propia variante como lema.
    """
    df = pd.read_excel(ruta)
    columnas = {str(c).strip().lower(): c for c in df.columns}
    col_var = columnas.get("variante")
    col_lema = columnas.get("lema")
    if col_var is None:
        raise ValueError(
            "El Excel debe tener una columna 'Variante' (y opcionalmente 'Lema')."
        )

    pares = []
    for _, fila in df.iterrows():
        variante = fila[col_var]
        if pd.isna(variante) or str(variante).strip() == "":
            continue
        variante = str(variante).strip()
        lema = str(fila[col_lema]).strip() if col_lema is not None and not pd.isna(fila[col_lema]) else variante
        pares.append((lema, variante))
    return pares


def escribir_consulta(driver, variante):
    """Abre la página de consulta del CORDE y escribe la variante en el cajetín."""
    driver.get(URL_CORDE)
    # El campo del cajetín 'Consulta' se llama 'texto' (según el HTML del CORDE).
    campo = WebDriverWait(
        driver, 60, ignored_exceptions=[StaleElementReferenceException]
    ).until(lambda d: d.find_element(By.NAME, "texto"))
    campo.clear()
    campo.send_keys(variante)


def sin_resultados(driver):
    """
    Detecta la pantalla de 'sin casos'. El CORDE muestra una línea 'Resultado:'
    con el recuento; para una búsqueda vacía dice '0 casos'. Se usa una regex
    con límite de palabra para no confundir '10 casos' o '20 casos' con '0 casos'.
    """
    try:
        texto = driver.find_element(By.TAG_NAME, "body").text
    except Exception:
        return False
    return re.search(r"\b0\s+casos", texto) is not None


def hay_pantalla_resultados(driver):
    """True si estamos en la pantalla de obtención de ejemplos (tiene 'tipo1')."""
    return bool(driver.find_elements(By.CSS_SELECTOR, "select[name='tipo1']"))


def recuperar_directo(driver):
    """
    Caso de <1000 casos: en la pantalla de obtención de ejemplos, pide párrafos
    de todo y los extrae (sin lista de documentos).
    """
    try:
        Select(
            driver.find_element(By.CSS_SELECTOR, "select[name='tipo1']")
        ).select_by_value(TIPO1_VALUES["par"])
        driver.find_element(
            By.CSS_SELECTOR, "input[type='submit'][value='Recuperar']"
        ).click()
        _aceptar_alerta_si_hay(driver)
        time.sleep(2)
    except Exception as e:
        logging.warning("No se pudo iniciar el modo directo de párrafos: %s", e)
    return extraer_parrafos(driver)


def recoger_parrafos(driver, max_docs, pausa):
    """Decide el flujo según la consulta supere o no los ~1000 casos."""
    # La lista de documentos (caso >1000) es una página grande: el desplegable
    # 'tipo1' aparece arriba antes de que se rendericen las casillas de más abajo.
    # Esperamos a que la página esté COMPLETAMENTE cargada antes de decidir, para
    # no confundir el caso masivo con el directo.
    try:
        WebDriverWait(driver, 20).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
    except Exception:
        pass
    # Margen extra por si las casillas tardan un instante más en aparecer.
    try:
        WebDriverWait(driver, 10).until(
            lambda d: bool(d.find_elements(By.CSS_SELECTOR, "input[name='lista']"))
        )
    except Exception:
        pass

    if es_lista_de_documentos(driver):
        logging.info("  (más de 1000 casos: usando el motor masivo)")
        return recolectar_masivo(driver, "par", max_docs, pausa)
    logging.info("  (menos de 1000 casos: recuperación directa)")
    return recuperar_directo(driver)


def construir_parser():
    parser = argparse.ArgumentParser(
        description="Descarga párrafos del CORDE para varias variantes de un lema."
    )
    parser.add_argument(
        "-i", "--input", type=Path, required=True,
        help="Excel con columnas 'Lema' y 'Variante'.",
    )
    parser.add_argument(
        "-b", "--browser", default="firefox", type=str,
        choices=["chrome", "firefox", "edge"],
        help="Navegador: chrome, firefox o edge.",
    )
    parser.add_argument(
        "-t", "--type", default="par", type=str, choices=["concord", "par"],
        help="Tipo de resultado: 'concord' (concordancias) o 'par' (párrafos).",
    )
    parser.add_argument(
        "-f", "--format", default="excel", type=str, choices=["csv", "excel"],
        help="Formato de salida.",
    )
    parser.add_argument(
        "-o", "--output", type=Path, default=Path(__file__).resolve().parent,
        help="Directorio de salida.",
    )
    parser.add_argument(
        "-m", "--max-docs", type=int, default=MAX_DOCS_DEFAULT,
        help="Máximo de documentos por descarga en consultas >1000 (por defecto 20).",
    )
    parser.add_argument(
        "-p", "--pausa", type=float, default=1.5,
        help="Pausa (segundos) entre tandas.",
    )
    parser.add_argument(
        "--auto", action="store_true",
        help="Pulsa 'Buscar' automáticamente (sin esperar a filtros manuales).",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Información detallada.",
    )
    return parser


def main():
    parser = construir_parser()
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)-8s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )

    pares = leer_variantes(args.input)
    if not pares:
        print("No se encontraron variantes en el Excel.")
        return
    print(f"Se han leído {len(pares)} variantes del Excel.")

    driver = configurar_driver(args.browser.lower())
    driver.set_page_load_timeout(300)
    driver.set_script_timeout(300)

    resultados = []
    for n, (lema, variante) in enumerate(pares, 1):
        print(f"\n[{n}/{len(pares)}] Lema '{lema}' — variante '{variante}'")
        escribir_consulta(driver, variante)

        if args.auto:
            driver.find_element(
                By.CSS_SELECTOR, "input[type='submit'][value='Buscar']"
            ).click()
        else:
            print(
                "  He escrito la variante en el CORDE. Ajusta los filtros si "
                "quieres y pulsa 'Buscar'. (No pulses 'Recuperar'.)"
            )

        # Fase 1: esperamos (hasta 5 min) a que el usuario pulse 'Buscar'. La espera
        # termina en cuanto aparece la pantalla de resultados, un '0 casos', o se
        # abandona el formulario de consulta (el campo 'texto' desaparece).
        try:
            WebDriverWait(
                driver, 300, ignored_exceptions=[StaleElementReferenceException]
            ).until(
                lambda d: hay_pantalla_resultados(d)
                or sin_resultados(d)
                or not d.find_elements(By.NAME, "texto")
            )
        except Exception:
            logging.warning("  No hubo respuesta; se omite la variante '%s'.", variante)
            continue

        # Fase 2: pequeño margen para que termine de renderizar la respuesta.
        try:
            WebDriverWait(driver, 15).until(
                lambda d: hay_pantalla_resultados(d) or sin_resultados(d)
            )
        except Exception:
            pass

        # Si no hay casos (o no llegó la pantalla de resultados), pasamos a la siguiente.
        if sin_resultados(driver) or not hay_pantalla_resultados(driver):
            print(f"  Sin casos para '{variante}'; se omite.")
            continue

        parrafos = recoger_segun_tamano(driver, args.type, args.max_docs, args.pausa)
        # Etiquetamos cada párrafo con su lema y su variante (columnas al principio).
        for p in parrafos:
            fila = {"Lema": lema, "Variante": variante}
            fila.update(p)
            resultados.append(fila)
        print(f"  -> {len(parrafos)} párrafos para '{variante}'.")

    print(f"\nTotal de párrafos recogidos (todas las variantes): {len(resultados)}")
    if resultados:
        guardar_resultados(resultados, args.format, args.output)
        print("Resultados guardados correctamente.")
    else:
        print("No se obtuvo ningún párrafo; no se guarda archivo.")

    driver.quit()


if __name__ == "__main__":
    main()
