# corde_scraper.py — Extracción de concordancias y párrafos del CORDE
#
# Copyright (C) 2025  Elia Puertas  (versión original)
# Copyright (C) 2026  Mar Garachana Camarero, Universitat de Barcelona
#
# Este archivo es una versión modificada del script original de Elia Puertas
# (https://github.com/eliapuertas/Extraccion_de_concordanciasCORDE).
# Modificación realizada en 2026 por Mar Garachana Camarero: se añade la
# extracción de párrafos (opción «-t par») además de las concordancias.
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

import os
import time
import logging
import pyautogui
import re
import argparse
import platform
import shutil
import pandas as pd
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, NoAlertPresentException
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from itertools import zip_longest
from datetime import date, datetime
from urllib.parse import urljoin


# Primera regex para dividir la línea en dos bloques
REGEX_PATTERN_1 = re.compile(r'(?<=\d)\s{2,}')
# Segunda regex para separar el tema y la publicación
REGEX_PATTERN_2 = re.compile(r'\s(?=\d+\.[A-Z].+)')
# Tercera regex para el año y el autor
REGEX_PATTERN_3 = re.compile(r'\s{2,}')
# Cuarta regex para obtener el tema y la publicación por separado
REGEX_PATTERN_4 = re.compile(r'\s(?=[A-Z])')

def download_driver(navegador:str, drivers_dir:Path) -> Path:
    """
    Descargamos el driver del navegador indicado usando webdriver-manager
    y lo COPIAMOS en el directorio especificado
    """
    current_platform = platform.system().lower()
    if navegador =='chrome':
        downloaded_path =  ChromeDriverManager().install()
        # Definimos el nombre correcto del archivo en funicón del OS
        target_file = "chromedriver.exe" if current_platform == "windows" else "chromedriver"
        target_path = drivers_dir / target_file
    
    elif navegador == 'firefox':
        downloaded_path = GeckoDriverManager().install()
        # Definimos el nombre correcto del archivo en función del OS
        target_file = "geckodriver.exe" if current_platform == "windows" else "geckodriver"
        target_path = drivers_dir / target_file
    
    elif navegador == 'edge':
        downloaded_path = EdgeChromiumDriverManager().install()
        # Definimos el nombre correcto del archivo en función del OS
        target_file = "msedgedriver.exe" if current_platform == "windows" else "msedgedriver"
        target_path = drivers_dir / target_file
    
    # Ahora, con independencia del OS vamos a copiar lo descargado en el 
    # dir objetivo en caso de que no exista
    if not target_path.exists():
        shutil.copy2(downloaded_path, target_path)
    return target_path

def configurar_driver(navegador):
    try:
        logging.info(f"Configurando driver para {navegador}...")
        # Determinamos el directorio base (donde se encuentra este script)
        base_dir = Path(__file__).resolve().parent
        # Obtenemos el SO
        current_platform = platform.system().lower()
        
        # Directorio específico para los drivers
        drivers_dir = base_dir / 'drivers' / current_platform
        drivers_dir.mkdir(parents=True, exist_ok=True)

        if navegador.lower() == 'chrome':
            driver_file = "chromedriver.exe" if current_platform == "windows" else "chromedriver"
            driver_path = drivers_dir / driver_file
            if driver_path.exists():
                logging.info(f"El driver para {navegador} ya existe en: {driver_path}")
                downloaded_driver = driver_path
            else:
                logging.info(f"No se encontró el driver para {navegador} en {drivers_dir}. Descargando...")
                downloaded_driver = download_driver(navegador, drivers_dir)
                logging.info(f"Driver descargado en: {downloaded_driver}")

            if not downloaded_driver.exists():
                raise FileNotFoundError(f"ChromeDriver no encontrado en {downloaded_driver}")
            
            options = webdriver.ChromeOptions()
            options.add_argument("--start-maximized")
            service = ChromeService(executable_path=downloaded_driver)
            driver = webdriver.Chrome(service=service, options=options)

        elif navegador.lower() == 'firefox':
            driver_file = "geckodriver.exe" if current_platform == "windows" else "geckodriver"
            driver_path = drivers_dir / driver_file
            if driver_path.exists():
                logging.info(f"El driver para {navegador} ya existe en: {driver_path}")
                downloaded_driver = driver_path
            else:
                logging.info(f"No se encontró el driver para {navegador} en {drivers_dir}. Descargando...")
                downloaded_driver = download_driver(navegador, drivers_dir)
                logging.info(f"Driver descargado en: {downloaded_driver}")

            if not downloaded_driver.exists():
                raise FileNotFoundError(f"ChromeDriver no encontrado en {downloaded_driver}")
            
            options = webdriver.FirefoxOptions()
            service = FirefoxService(executable_path=downloaded_driver)
            driver = webdriver.Firefox(service=service, options=options)
            driver.maximize_window()  # Maximizar la ventana de Firefox

        elif navegador.lower() == 'edge':
            driver_file = "msedgedriver.exe" if current_platform == "windows" else "msedgedriver"
            driver_path = drivers_dir / driver_file
            if driver_path.exists():
                logging.info(f"El driver para {navegador} ya existe en: {driver_path}")
                downloaded_driver = driver_path
            else:
                logging.info(f"No se encontró el driver para {navegador} en {drivers_dir}. Descargando...")
                downloaded_driver = download_driver(navegador, drivers_dir)
                logging.info(f"Driver descargado en: {downloaded_driver}")

            if not downloaded_driver.exists():
                raise FileNotFoundError(f"ChromeDriver no encontrado en {downloaded_driver}")
            
            options = webdriver.EdgeOptions()
            options.add_argument("--start-maximized")
            service = EdgeService(executable_path=downloaded_driver)
            driver = webdriver.Edge(service=service, options=options)

        else:
            raise ValueError(f"Navegador no soportado: {navegador}")
        
        driver.browser_name = navegador.capitalize()
        return driver

    except Exception as e:
        logging.error(f"Error en configurar_driver: {e}")
        raise

def parsear_concordancia(ocurrencia: str) -> list[str]:
    """
    Dado un string que contiene las columnas que debemos extraer,
    utilizamos varias regex para obtener una lista de strings.
    Devuelve siempre los resultados, aunque falten o sobren columnas.
    """
    if not ocurrencia:
        return []

    # Separación inicial por "**"
    first_processing = ocurrencia.split("**")
    if len(first_processing) != 2:
        return [ocurrencia.strip()]

    num_concord = first_processing[0].strip()
    year_autor = first_processing[1].strip()

    result = []
    result.extend(REGEX_PATTERN_1.split(num_concord))

    # Separación año / autor
    second_processing = REGEX_PATTERN_2.split(year_autor)
    if len(second_processing) == 2:
        year_autor_2 = second_processing[0].strip()
        topic_pub = second_processing[1].strip()
    else:
        year_autor_2 = year_autor
        topic_pub = ""

    result.extend(REGEX_PATTERN_3.split(year_autor_2))

    # Separación título / país
    if topic_pub:
        partes = REGEX_PATTERN_4.split(topic_pub, maxsplit=1)
        result.extend(partes)
    else:
        result.append(topic_pub)

    # Rellenamos hasta 8 campos
    while len(result) < 8:
        result.append('_')

    titulo = result[4]

    # Buscamos el país
    pattern_pais_final = re.compile(
        r'\b([A-ZÁÉÍÓÚÑÜ]{2,}(?:\s+[A-ZÁÉÍÓÚÑÜ]{2,})*)\b(?=[\s\]\)\.\,\;\:\-]*$)',
        re.UNICODE
    )
    match_pais = pattern_pais_final.search(titulo)

    if not match_pais:
        posibles_mayus = re.findall(r'\b[A-ZÁÉÍÓÚÑÜ]{3,}\b', titulo)
        if posibles_mayus:
            candidato = posibles_mayus[-1]  # tomamos la última palabra en mayúsculas
            # Excluir números romanos
            if not re.fullmatch(
                r'I{1,3}|IV|V|VI{0,3}|IX|X|XI{0,3}|XV|XX|XXX|XL|L|LX|LXX|XC|C|CC|CCC|CD|D|DC|DCC|CM|M{1,4}',
                candidato
            ):
                match_pais = re.search(re.escape(candidato), titulo)

    # Separamos el título y el país
    if match_pais:
        posible_pais = match_pais.group(0).strip()
        # Eliminamos solo el país detectado del título
        result[4] = re.sub(r'\s*' + re.escape(posible_pais) + r'[\s\]\)\.\,\;\:\-]*', '', titulo).strip()

        if result[5] not in ['_', '']:
            result.insert(5, posible_pais)
            result = result[:8]
        else:
            result[5] = posible_pais

    return result[:8]

def extraer_parrafos(driver):
    """
    Extrae párrafos de la página de CORDE.
    Los párrafos están en <table> elementos alternados:
    - Tables impares: contenido del párrafo
    - Tables pares: metadatos (AÑO, AUTOR, TÍTULO, etc.)
    """
    result = []
    id_parrafos = []
    
    while True:
        # Obtener todas las tables
        tables = driver.find_elements(By.TAG_NAME, "table")
        
        logging.info(f'Encontradas {len(tables)} tables en total')
        
        # Procesar tablas consecutivas buscando parejas párrafo+metadatos
        i = 0
        while i < len(tables):
            try:
                table = tables[i]
                text = table.text
                
                # Buscar una tabla con "Párrafo nº"
                if "Párrafo nº" in text:
                    # Extraer número de párrafo
                    match = re.search(r'Párrafo nº (\d+)', text)
                    if match:
                        num_parrafo = match.group(1)
                        
                        # Evitar duplicados
                        if num_parrafo in id_parrafos:
                            logging.info('Se encontró un párrafo duplicado, saliendo del loop')
                            return result
                        
                        id_parrafos.append(num_parrafo)
                        
                        # Extraer contenido del párrafo (todo lo que viene después de "Párrafo nº X.")
                        # Dividir por saltos de línea y buscar el patrón
                        lines = text.split('\n')
                        contenido_lines = []
                        encontrado_numero = False
                        
                        for line in lines:
                            if encontrado_numero:
                                if line.strip():  # Solo agregar líneas no vacías
                                    contenido_lines.append(line.strip())
                            elif re.match(r'Párrafo nº \d+\.?', line):
                                encontrado_numero = True
                        
                        contenido = ' '.join(contenido_lines)
                        
                        # Buscar metadatos en la siguiente tabla
                        metadata = {}
                        if i + 1 < len(tables):
                            try:
                                next_table = tables[i + 1]
                                next_text = next_table.text
                                
                                # Si la siguiente tabla contiene "AÑO:", "AUTOR:", etc., es metadatos
                                if "AÑO:" in next_text or "AUTOR:" in next_text:
                                    # Extraer metadatos
                                    for line in next_text.split('\n'):
                                        if ':' in line:
                                            key, value = line.split(':', 1)
                                            key = key.strip()
                                            value = value.strip()
                                            metadata[key] = value
                                    i += 1  # Saltar la tabla de metadatos en el siguiente loop
                            except:
                                pass
                        
                        # Crear diccionario resultado
                        parrafo_dict = {
                            'Párrafo': num_parrafo,
                            'Contenido': contenido,
                            'AÑO': metadata.get('AÑO', ''),
                            'AUTOR': metadata.get('AUTOR', ''),
                            'TÍTULO': metadata.get('TÍTULO', ''),
                            'PAÍS': metadata.get('PAÍS', ''),
                            'TEMA': metadata.get('TEMA', ''),
                            'PUBLICACIÓN': metadata.get('PUBLICACIÓN', '')
                        }
                        result.append(parrafo_dict)
            except Exception as e:
                logging.warning(f'Error procesando tabla: {e}')
            
            i += 1
        
        # Buscar botón "Siguiente"
        try:
            siguiente_btn = driver.find_element(By.XPATH, "//a[contains(text(), 'Siguiente')]")
            logging.info('Encontrado botón Siguiente, cargando siguiente página...')
            siguiente_btn.click()
            time.sleep(2)
        except:
            logging.info('No hay más páginas')
            break
    
    return result

def extraer_concordancias(driver):
    """
    Vamos a extraer todas las concordancias que se han extraído para un 
    mismo resultado.
    Para cada concordancia extraemos un diccionario tal que:
    {
        n: Número
        concord: Concordancia devuelta
        fecha: Fecha
        autor: Autor
        titulo: Título
        pais: País
        tema: Tema
    }
    """
    # El primer paso es asegurarnos de que de verdad nos encontramos
    # en una página que recupera Concordancias y no Documentos, por ejemplo
    dropdown = driver.find_element(By.CSS_SELECTOR, "select[name='tipo1']")
    # Lo seleccionamos con Select
    select_obj = Select(dropdown)
    # Extraemos el tipo que está seleccionado
    selected = select_obj.first_selected_option.text
    if 'Concordancias' not in selected.strip():
        # Validamos el string
        raise ValueError('La página en la que nos encontramos no tiene concordancias')
    result = []
    # Tenemos que guardar un listado del ID de la concordancia
    id_concordancias = []
    # Iniciamos un bucle infinito:
    while True:
        # Paso 1, obtenemos el contenedor de las concordancias
        outer_element = driver.find_element(By.TAG_NAME, "tt")
        
        # Paso 2, extraemos las cabeceras de los resultados
        header_element = outer_element.find_element(By.TAG_NAME, 'b').text
        headers = re.sub('\s+', ' ', header_element).split(' ')
        
        # Paso 3, extraemos el texto de las concordancias MENOS el de los títulos
        concords = outer_element.text.replace(header_element, '').split('\n')

        # Paso 4, procesamos cada concordancia
        clean_concords = []
        for concord in concords:
            processed = parsear_concordancia(concord)
            if processed is not None and len(processed)>1:
                # Después de garantizar que la concordancia es una lista
                # extraemos el primer elemento, que es el número/ID
                # si el ID no existe:
                #     guardamos el ID y la propia concordancia
                # si el ID SÍ existe salimos de este bucle y no procesamos
                # más
                if processed[0] not in id_concordancias:
                    id_concordancias.append(processed[0])
                    clean_concords.append(processed)
                else:
                    break
            else:
                pass
        
        # Paso 5, creamos un diccionario con cada uno de los resultados
        # Y cada resultado lo incluimos en la lista que sera nuestro resultado final 
        for clean_concord in clean_concords:
            result.append({header:att for header,att in zip_longest(headers, clean_concord, fillvalue='_')})
        # Evaluamos la condición de salida: que no haya un botón de Siguiente
        # Recargamos la página:
        driver.execute_script("""
        window.onbeforeunload = null;
        window.addEventListener('beforeunload', e => e.stopImmediatePropagation(), true);
        """)
        driver.refresh()
        try:
            alert = driver.switch_to.alert
            alert.accept()
        except NoAlertPresentException:
            pass
        link_elements = driver.find_elements(By.CSS_SELECTOR, "td.texto a[href*='visualizar']")
        # Solo hay dos opciones con enlace <siguiente>
        siguientes = [element for element in link_elements if 'Siguiente' in element.text]
        if len(siguientes) > 0:
            siguientes[0].click()
            del link_elements
        else:
            # Borramos para evitar que los threads de selenium
            # se vuelvan locos
            del link_elements
            break
    return result

def guardar_resultados(resultados:list[dict], 
                       format:str='excel', 
                       output_path:Path=Path(__file__).resolve().parent)->None:
    """
    Una vez que ya hemos completado el parsing de la web vamos a guardar
    los resultados en dos posibles formatos: csv o excel
    
    Para ello crearemos un dataframe: los resultados no son más que una
    lista de resultados.
    
    Y después llamaremos al método correspondiente
    """
    if format not in ['excel','csv']:
        raise ValueError('Formato no reconocido.')
    if resultados is None or len(resultados) < 1:
        raise ValueError('No hay resultados para exportar')
    df = pd.DataFrame.from_records(resultados)
    # Crearemos una carpeta con los resultados de hoy
    today_str = date.today().strftime("%d-%m-%Y") 
    final_path = output_path / 'results' / today_str
    final_path.mkdir(parents=True, exist_ok=True)
    
    # Ahora guardamos en el formato especificado:
    if format == 'csv':
        file_name = datetime.now().strftime("%Y-%m-%d_%H-%M") + '.csv'
        df.to_csv(final_path/file_name)
    elif format == 'excel':
        file_name = datetime.now().strftime("%Y-%m-%d_%H-%M") + '.xlsx'
        df.to_excel(final_path/file_name)

# ---------------------------------------------------------------------------
# Utilidades para el caso de consultas de más de 1000 casos (lista de
# documentos) y para la detección automática del tamaño de la consulta.
# ---------------------------------------------------------------------------

URL_CORDE = 'https://corpus.rae.es/cordenet.html'
# Valores del desplegable "tipo1" del CORDE.
TIPO1_VALUES = {'concord': '4', 'par': '5'}
# El CORDE pagina la lista de documentos de 50 en 50 y no permite recuperar
# más de 20 documentos por descarga.
DOCS_POR_PANTALLA = 50
MAX_DOCS_DEFAULT = 20


def _aceptar_alerta_si_hay(driver):
    """Acepta el diálogo 'onbeforeunload' que a veces muestra el CORDE al navegar."""
    try:
        driver.switch_to.alert.accept()
    except NoAlertPresentException:
        pass


def sin_resultados(driver):
    """Detecta la pantalla de 'sin casos' (el CORDE muestra '0 casos')."""
    try:
        texto = driver.find_element(By.TAG_NAME, "body").text
    except Exception:
        return False
    return re.search(r"\b0\s+casos", texto) is not None


def hay_pantalla_resultados(driver):
    """True si estamos en la pantalla de obtención de ejemplos (tiene 'tipo1')."""
    return bool(driver.find_elements(By.CSS_SELECTOR, "select[name='tipo1']"))


def es_lista_de_documentos(driver):
    """True si la consulta superó los 1000 casos y hay lista de documentos."""
    tiene_casillas = bool(driver.find_elements(By.CSS_SELECTOR, "input[name='lista']"))
    return tiene_casillas and hay_pantalla_resultados(driver)


def total_pantallas(driver):
    """Lee 'Pantalla: X de N' y devuelve N (número total de pantallas)."""
    try:
        texto = driver.find_element(By.TAG_NAME, "body").text
    except Exception:
        return None
    m = re.search(r"Pantalla:\s*\d+\s*de\s*(\d+)", texto)
    return int(m.group(1)) if m else None


def url_lista_documentos(driver):
    """Devuelve una plantilla de URL de la lista de documentos (con 'iniItem=')."""
    enlaces = driver.find_elements(By.CSS_SELECTOR, "a[href*='iniItem=']")
    if not enlaces:
        return None
    return urljoin(driver.current_url, enlaces[0].get_attribute("href"))


def construir_url_pantalla(plantilla, offset):
    """Sustituye el valor de iniItem en la plantilla por 'offset'."""
    return re.sub(r"iniItem=\d+", f"iniItem={offset}", plantilla)


def cargar_pantalla(driver, plantilla, offset, url_fallback):
    """Carga (fresca) la lista de documentos en el desplazamiento 'offset'."""
    if plantilla:
        driver.get(construir_url_pantalla(plantilla, offset))
    elif url_fallback:
        driver.get(url_fallback)
    _aceptar_alerta_si_hay(driver)


def marcar_rango(driver, inicio, cantidad):
    """
    Marca 'cantidad' casillas a partir del índice 'inicio' (por posición) y
    desmarca todas las demás (incluida la primera, que el CORDE trae marcada).
    """
    driver.execute_script(
        """
        var cbs = document.querySelectorAll("input[name='lista']");
        var inicio = arguments[0], cantidad = arguments[1];
        for (var i = 0; i < cbs.length; i++) {
            cbs[i].checked = (i >= inicio && i < inicio + cantidad);
        }
        """,
        inicio, cantidad,
    )


def extraer_por_tipo(driver, tipo):
    """Extrae según el tipo pedido: 'par' (párrafos) o 'concord' (concordancias)."""
    if tipo == 'par':
        return extraer_parrafos(driver)
    return extraer_concordancias(driver)


def recuperar_y_extraer(driver, tipo):
    """Selecciona el tipo en el desplegable, pulsa 'Recuperar' y extrae."""
    Select(
        driver.find_element(By.CSS_SELECTOR, "select[name='tipo1']")
    ).select_by_value(TIPO1_VALUES[tipo])
    driver.find_element(
        By.CSS_SELECTOR, "input[type='submit'][value='Recuperar']"
    ).click()
    _aceptar_alerta_si_hay(driver)
    time.sleep(2)
    return extraer_por_tipo(driver, tipo)


def recolectar_masivo(driver, tipo='par', max_docs=MAX_DOCS_DEFAULT, pausa=1.5):
    """
    Desde la lista de documentos ya visible, recorre TODAS las pantallas en
    tandas de 'max_docs' documentos (límite del CORDE) y devuelve todos los
    resultados del tipo pedido.
    """
    n_pantallas = total_pantallas(driver) or 1
    logging.info("Detectadas %d pantallas de documentos.", n_pantallas)
    plantilla = url_lista_documentos(driver)
    if not plantilla and n_pantallas > 1:
        logging.error("No se encontraron enlaces de paginación; se procesa solo la 1ª pantalla.")
        n_pantallas = 1
    url_fallback = driver.current_url
    max_docs = max(1, max_docs)

    resultados = []
    for i in range(n_pantallas):
        offset = i * DOCS_POR_PANTALLA
        logging.info("Pantalla %d/%d (iniItem=%d)…", i + 1, n_pantallas, offset)
        inicio = 0
        while True:
            cargar_pantalla(driver, plantilla, offset, url_fallback)
            if not es_lista_de_documentos(driver):
                logging.warning("  La pantalla %d no muestra documentos; se omite.", i + 1)
                break
            n_cb = len(driver.find_elements(By.CSS_SELECTOR, "input[name='lista']"))
            if inicio >= n_cb:
                break
            cantidad = min(max_docs, n_cb - inicio)
            logging.info("  Documentos %d–%d de %d…", inicio + 1, inicio + cantidad, n_cb)
            marcar_rango(driver, inicio, cantidad)
            parte = recuperar_y_extraer(driver, tipo)
            logging.info("    -> %d resultados.", len(parte))
            resultados.extend(parte)
            inicio += max_docs
            time.sleep(pausa)
    return resultados


def recoger_segun_tamano(driver, tipo, max_docs=MAX_DOCS_DEFAULT, pausa=1.5):
    """
    Decide el flujo según la consulta supere o no los 1000 casos, esperando a que
    la página termine de cargar. La lista de documentos (caso >1000) es una página
    grande cuyo desplegable 'tipo1' aparece a medio cargar antes que sus opciones y
    que las casillas; por eso esperamos a una señal de página lista antes de decidir:
      - que aparezcan las casillas de documentos (caso >1000), o
      - que el desplegable 'tipo1' tenga ya sus opciones (caso <1000).
    """
    def _hay_casillas(d):
        return bool(d.find_elements(By.CSS_SELECTOR, "input[name='lista']"))

    def _obtencion_cargada(d):
        sel = d.find_elements(By.CSS_SELECTOR, "select[name='tipo1']")
        if not sel:
            return False
        try:
            return len(Select(sel[0]).options) >= 2
        except Exception:
            return False

    try:
        WebDriverWait(driver, 30).until(
            lambda d: _hay_casillas(d) or _obtencion_cargada(d)
        )
    except Exception:
        pass

    if es_lista_de_documentos(driver):
        logging.info("Más de 1000 casos: descarga por documentos en tandas de %d.", max_docs)
        return recolectar_masivo(driver, tipo, max_docs, pausa)
    logging.info("Recuperación directa (consulta de hasta 1000 casos).")
    return recuperar_y_extraer(driver, tipo)


def esperar_resultados(driver):
    """
    Espera (hasta 5 min) a que el usuario pulse 'Buscar' y aparezca la pantalla
    de resultados, un '0 casos', o se abandone el formulario. Después espera a
    que la página esté totalmente cargada (clave para la lista de documentos).
    Devuelve 'ok', 'sin_casos' o 'timeout'.
    """
    try:
        WebDriverWait(
            driver, 300, ignored_exceptions=[StaleElementReferenceException]
        ).until(
            lambda d: hay_pantalla_resultados(d)
            or sin_resultados(d)
            or not d.find_elements(By.NAME, "texto")
        )
    except Exception:
        return 'timeout'
    try:
        WebDriverWait(driver, 20).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
    except Exception:
        pass
    try:
        WebDriverWait(driver, 10).until(
            lambda d: hay_pantalla_resultados(d) or sin_resultados(d)
        )
    except Exception:
        pass
    if sin_resultados(driver) or not hay_pantalla_resultados(driver):
        return 'sin_casos'
    return 'ok'


def main():
    parser = argparse.ArgumentParser(
        description='Extrae concordancias o párrafos del CORDE (cualquier tamaño de consulta).'
    )
    parser.add_argument('-b', '--browser', default='firefox', type=str,
                        choices=['chrome', 'firefox', 'edge'],
                        help='Navegador: chrome, firefox o edge.')
    parser.add_argument('-t', '--type', default='concord', type=str,
                        choices=['concord', 'par'],
                        help="Tipo de resultado: 'concord' (concordancias) o 'par' (párrafos).")
    parser.add_argument('-f', '--format', default='excel', type=str,
                        choices=['csv', 'excel'],
                        help='Formato de salida (excel o csv).')
    parser.add_argument('-o', '--output', type=Path, default=Path(__file__).resolve().parent,
                        help='Directorio de salida. Por defecto, el de instalación.')
    parser.add_argument('-m', '--max-docs', type=int, default=MAX_DOCS_DEFAULT,
                        help='Máximo de documentos por descarga en consultas >1000 (por defecto 20).')
    parser.add_argument('-p', '--pausa', type=float, default=1.5,
                        help='Pausa (segundos) entre tandas en consultas >1000.')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Información detallada del progreso.')
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)-8s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )
    logging.info("Comenzando la ejecución del script.")

    driver = configurar_driver(args.browser.lower())
    driver.set_page_load_timeout(300)
    driver.set_script_timeout(300)

    driver.get(URL_CORDE)
    print("Escribe tu consulta en el CORDE, ajusta los filtros si quieres y pulsa 'Buscar'.")
    print("(No pulses 'Recuperar': de eso se encarga el script.)")

    estado = esperar_resultados(driver)
    if estado == 'timeout':
        logging.error("No se alcanzó la pantalla de resultados a tiempo.")
        driver.quit()
        return
    if estado == 'sin_casos':
        print("La búsqueda no ha devuelto casos.")
        driver.quit()
        return

    # Detección automática (esperando a que la página cargue del todo): si la
    # consulta superó los 1000 casos, se descarga por documentos en tandas; si no,
    # se recupera directamente.
    resultados = recoger_segun_tamano(driver, args.type, args.max_docs, args.pausa)

    if resultados:
        guardar_resultados(resultados, args.format, args.output)
        logging.info("Resultados guardados de forma exitosa (%d).", len(resultados))
        print(f"Listo: {len(resultados)} resultados guardados.")
    else:
        print("No se obtuvo ningún resultado.")
    driver.quit()


if __name__ == "__main__":
    main()

