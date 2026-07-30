# Búsqueda de variantes de un lema en el CORDE

Herramienta de línea de comandos (CLI) para descargar del **CORDE** (_Corpus Diacrónico del Español_, creado por la Real Academia Española) los **párrafos** de **varias variantes ortográficas de un lema** de una sola vez, a partir de un Excel, y reunirlos en un único archivo.

Es un complemento de [`corde_scraper.py`](https://github.com/Mar-Garachana/corde-scraper): reutiliza su motor y sirve para estudios de historia de la lengua, donde una misma palabra presenta formas distintas a lo largo del tiempo (por ejemplo *dejar*, *dexar*, *lexar*).

> **Aviso sobre el uso de los datos.** Esta herramienta automatiza la consulta al CORDE, pero **no distribuye datos de la RAE**. El CORDE es propiedad de la Real Academia Española y su uso está sujeto a las [condiciones de uso del corpus](https://www.rae.es/banco-de-datos/corde). Quien utilice este script debe: hacer un uso académico y no comercial de los datos, citar al CORDE/RAE como fuente, no lanzar peticiones a un ritmo que pueda sobrecargar los servidores de la RAE y no redistribuir el corpus extraído. La responsabilidad del uso recae en cada usuario.

---

## Requisitos previos

- Un navegador soportado instalado: **Chrome**, **Firefox** o **Edge**.
- Un intérprete de **Python 3.11 o superior**.
- **`corde_scraper.py` en la misma carpeta.** Este script reutiliza sus funciones; sin él no arranca (dará el error `ModuleNotFoundError: No module named 'corde_scraper'`).

La instalación de las dependencias (`pip install -r requirements.txt`) es la misma del proyecto principal; se explica en su README.

---

## El Excel de variantes

Un archivo con dos columnas, **Lema** y **Variante** (una fila por forma); se ofrece modelo con el verbo `acertar`:

| Lema | Variante |
|--------|----------|
| acertar | Acertar |
| acertar | acertar |
| acertar | Açertar |
| acertar | açertar |

> El CORDE **distingue mayúsculas y ç**, por lo que cada variante es una búsqueda distinta; por eso conviene incluir todas las formas relevantes. La columna `Lema` sirve para agrupar después los resultados; si falta, se usa la propia variante como lema.
>
> El usuario puede aprovechar el archivo Excel que se proporciona y rellenarlo con sus datos. Debe quedar en la misma carpeta que el resto de archivos descargados.

---

## Manejo y uso

La forma más sencilla de empezar es ejecutar:

```bash
python corde_scraper_variantes.py -i "Formas para buscar.xlsx" -b chrome -v
```

Opciones:

- `-i`, `--input` : ruta del Excel con columnas `Lema` y `Variante` (**obligatorio**).
- `-b`, `--browser` : el navegador (`firefox`, `chrome` o `edge`). Por defecto: `firefox`.
- `-f`, `--format` : formato de salida, `excel` o `csv`. Por defecto: `excel`.
- `-o`, `--output` : directorio de salida. Por defecto, el directorio de instalación.
- `-m`, `--max-docs` : máximo de documentos por descarga en consultas de más de 1000 casos. Por defecto: `20` (límite del CORDE).
- `-p`, `--pausa` : pausa en segundos entre tandas. Por defecto: `1.5`.
- `--auto` : pulsa **Buscar** automáticamente, sin esperar a que ajustes los filtros.
- `-v`, `--verbose` : registra (*loggea*) los eventos del script.

Una vez ejecutado, el script lee el Excel y va **variante por variante**. Por cada una:

1. Abre la página del CORDE y **escribe la forma en el cajetín de consulta automáticamente**.
2. Es tu turno: ajusta los filtros que quieras (autor, cronología, medio, etc.) y pulsa **Buscar**. El script se encarga del resto (no toques «Recuperar»). (Si no quieres añadir más filtros, pulsa directamente **Buscar**).
3. Detecta solo si la variante supera los 1000 casos (descarga por documentos, en tandas) o no (recuperación directa), y extrae los párrafos.
4. Añade a cada fila dos columnas, **Lema** y **Variante**, y pasa a la siguiente forma.

Si no necesitas ajustar filtros y quieres buscar cada variante en todo el CORDE sin intervenir, añade `--auto` y el script pulsará «Buscar» por ti.

Al terminar todas las variantes, une los párrafos en un **único Excel** (o CSV) en la subcarpeta `results/DD-MM-YYYY/`.

> **Importante — variantes sin ejemplos.** Cuando una forma no devuelve resultados en el CORDE, el script lo detecta, lo indica en pantalla (`Sin casos para 'X'; se omite.`) y pasa a la siguiente. **Deja pasar unos segundos** hasta que aparezca la nueva ventana de búsqueda: es normal. **No pulses el botón de retroceso del navegador** mientras tanto; si lo haces, interferirás con el script y la búsqueda de esa variante se perderá.

> **Importante — límite de tiempo.** Para cada variante tienes un máximo de **5 minutos** para ajustar los filtros y pulsar **Buscar**; pasado ese tiempo el script pasa a la siguiente.

---

## Qué obtienes

El Excel final tiene una fila por ejemplo, con estas columnas:

- **Lema** y **Variante**: para saber de qué forma procede cada ejemplo y poder agrupar por lema.
- **Párrafo**: el número del párrafo en el CORDE.
- **Contenido**: el texto completo del párrafo en que aparece el ejemplo.
- **AÑO**, **AUTOR**, **TÍTULO**, **PAÍS**, **TEMA**, **PUBLICACIÓN**: los metadatos de la fuente.

Como el CORDE distingue mayúsculas y ç, cada variante es una búsqueda distinta y **no se eliminan duplicados**.

---

## Créditos

- **Script original:** [Elia Puertas](https://github.com/eliapuertas) — [Extraccion_de_concordanciasCORDE](https://github.com/eliapuertas/Extraccion_de_concordanciasCORDE).
- **Versión ampliada y búsqueda de variantes desde Excel:** Mar Garachana Camarero (Universitat de Barcelona) — [corde-scraper](https://github.com/Mar-Garachana/corde-scraper).

## Licencia

Este proyecto se distribuye bajo la licencia **GNU General Public License v3.0 (GPL-3.0)**, la misma que el proyecto original. Consulta el archivo [LICENSE](LICENSE) para los términos completos.

De acuerdo con la GPL-3.0, esta es una obra derivada del trabajo de Elia Puertas: se conserva la licencia y el aviso de copyright originales, y se indican los cambios realizados.
