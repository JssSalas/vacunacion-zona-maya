# Vacunación contra COVID-19 en la zona maya (México y Guatemala)

Análisis reproducible de la cobertura de vacunación contra COVID-19 en México (32 entidades federativas), Guatemala (22 departamentos) y análisis municipales de Quintana Roo (11 municipios), Tabasco (17 municipios) y Chiapas (puntos oficiales reportados por IMSS y SSA estatal).

## Estructura del proyecto

```text
.
├── analisis.py                       # Script principal (versión auditada y corregida)
├── analisis_municipal.py             # Script municipal Q. Roo y Chiapas (versión auditada)
├── analisis_municipal_tabasco.py     # Script municipal Tabasco y disponibilidad de datos por entidad
├── analisis_sensibilidad.py          # Sensibilidad: sin capitales, sin Chiapas, HC3 y serie MSPAS por fecha
├── originales/                       # Copias intactas de los scripts originales subidos
│   ├── analisis_original.py
│   └── analisis_municipal_original.py
├── notebooks/                        # Notebooks listos para Google Colab
│   ├── analisis_subnacional_mx_gt.ipynb
│   ├── analisis_municipal_qroo_chiapas.ipynb
│   └── analisis_municipal_tabasco.ipynb
├── data/                             # Insumos crudos y tablas derivadas generadas
├── referencia/                       # Salidas previas aportadas para verificación byte a byte
├── fig/                              # Figuras 1–4 regeneradas y corregidas, y Figura 5 (Tabasco)
├── fig_original/                     # Figuras producidas por los scripts originales
├── resultados.txt                    # Resumen estadístico completo (México y Guatemala)
├── resultados_municipal.txt          # Resumen estadístico municipal (Q. Roo y Chiapas)
├── resultados_municipal_tabasco.txt  # Resumen estadístico municipal (Tabasco)
├── resultados_sensibilidad.txt       # Resultados del análisis de sensibilidad
├── requirements.txt                  # Dependencias Python
├── LICENSE                           # Licencia MIT (código)
└── LICENSE-CC-BY-4.0.txt             # Licencia CC BY 4.0 (informe, figuras y tablas propias)
```

## Ejecución local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python analisis.py
python analisis_municipal.py
python analisis_municipal_tabasco.py
python analisis_sensibilidad.py   # requiere las tablas que genera analisis.py
```

## Fechas de los datos

| Fuente | Fecha |
| :--- | :--- |
| México, adultos con al menos 1 dosis (SSA) | 10-dic-2021 |
| México, dosis por entidad (SSA) | acumulado a abr-2023; la serie llega a feb-2024 |
| Guatemala, cobertura por municipio ([tablero MSPAS](https://tableros.mspas.gob.gt/covid/)) | tablero actualizado al **10-ago-2026**, descargado el 19-dic-2026; última dosis registrada: 24-feb-2026 |
| Quintana Roo, dosis por municipio (SESA) | 19-oct-2022 |
| Tabasco, dosis por municipio ([3.er Informe de Gobierno](https://informe.tabasco.gob.mx/pdf/informe_gobierno/covid_2021.pdf), p. 47) | 13-ene a 30-sep-2021 |
| Tabasco, esquemas completos por municipio ([4.º](https://informe.tabasco.gob.mx/pdf/informe_gobierno/covid_2022.pdf) y [5.º](https://informe.tabasco.gob.mx/pdf/informe_gobierno/covid_2023.pdf) informes) | oct-2021 a sep-2023 |

`data/mspas_dosis_por_fecha_nacional.csv` contiene las dosis nacionales de Guatemala por fecha de administración (`fecha`, `dosis`, `n`), tomadas del mismo tablero. Su suma (20,491,866 dosis) coincide exactamente con la de `data/mspas_municipal_raw.csv`.

## Análisis de sensibilidad

Brecha de primera dosis entre la zona maya y el resto del país, ponderada por población:

| Escenario | Zona maya | Resto | Diferencia (pp) | Razón |
| :--- | ---: | ---: | ---: | ---: |
| México, todas las entidades | 78.0% | 86.7% | -8.7 | 0.90 |
| México sin Ciudad de México | 78.0% | 85.5% | -7.5 | 0.91 |
| México sin Ciudad de México ni Estado de México | 78.0% | 84.3% | -6.2 | 0.93 |
| México sin Chiapas | 90.6% | 86.7% | +3.9 | 1.05 |
| Guatemala, todos los departamentos | 50.8% | 65.7% | -14.9 | 0.77 |
| Guatemala sin el departamento de Guatemala | 50.8% | 55.0% | -4.2 | 0.92 |

La brecha de Guatemala se redujo de 14.9 a 4.2 puntos al excluir el departamento de la capital, y la de México se invirtió al excluir Chiapas. Son resultados descriptivos: el diseño ecológico no permite atribuir causas. Los detalles están en `resultados_sensibilidad.txt` y en la sección 3.3 de `INFORME.md`.

## Análisis municipal: alcance y resultados

Hay cifra oficial propia para 30 de los 270 municipios de la región (Censo 2020). El análisis municipal **sigue incompleto** por falta de datos publicados.

| Entidad | Municipios con cifra | Fuente encontrada |
| :--- | ---: | :--- |
| Quintana Roo | 11 de 11 | SESA, 19-oct-2022 |
| Tabasco | 17 de 17 | Informes de gobierno, 2021-2023 |
| Chiapas | 2 de 124 | Coberturas declaradas de Tenejapa y Chanal; además, un dato agregado del Distrito de Salud II (18 municipios) |
| Yucatán | 0 de 106 | Los informes de gobierno consultados solo dan totales estatales |
| Campeche | 0 de 12 | Los informes de gobierno consultados solo dan totales estatales |

En Tabasco, al 30-sep-2021, los tres municipios con 10% o más de hablantes de lengua indígena (Centla, Nacajuca y Tacotalpa) registraron 76.7 primeras dosis o dosis únicas por cada 100 personas de 18 años y más, frente a 87.5 en los otros 14. Las correlaciones con el porcentaje de hablantes (ρ = -0.04, p = 0.87) y con el porcentaje rural (ρ = -0.15, p = 0.56) fueron débiles e imprecisas. El informe de Tabasco no especifica si cuenta las dosis por municipio de aplicación o de residencia. Las cifras de Tabasco y Quintana Roo tienen fechas distintas y no son comparables entre sí.

## Ejecución en Google Colab

Los notebooks en `notebooks/` detectan automáticamente si se ejecutan en Google Colab, instalan las dependencias faltantes y permiten montar la carpeta de Google Drive o clonar este repositorio.

- **Análisis subnacional (México y Guatemala):** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/JssSalas/vacunacion-zona-maya/blob/main/notebooks/analisis_subnacional_mx_gt.ipynb)
- **Análisis municipal (Quintana Roo y Chiapas):** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/JssSalas/vacunacion-zona-maya/blob/main/notebooks/analisis_municipal_qroo_chiapas.ipynb)
- **Análisis municipal (Tabasco):** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/JssSalas/vacunacion-zona-maya/blob/main/notebooks/analisis_municipal_tabasco.ipynb)

## Segunda revisión del código

Los scripts principales (`analisis.py` y `analisis_municipal.py`) incorporan correcciones de una segunda revisión independiente del código, hecha con una herramienta de IA. Los análisis del artículo se hicieron con los scripts del material suplementario. Las versiones anteriores a esa revisión están en `originales/`.

## Principales correcciones de auditoría

- Se verificó coincidencia **exacta byte a byte** de los tres CSV de salida (`mexico_entidades.csv`, `qroo_municipal_dosis.csv`, `chiapas_puntos_oficiales.csv`) al reproducir los scripts originales.
- Se corrigió el comentario invertido del índice de concentración `ci()` en `analisis.py` (un valor positivo indica concentración en áreas *menos* indígenas).
- Se eliminó el redondeo intermedio en `d100` de Guatemala y se añadió `r3`, `d100_con_r3`, `pob_mspas`, errores estándar robustos `HC3`, `VIF` y sensibilidad con pesos MSPAS.
- Se transparentó el fin real de las series de Our World in Data (`México: 7-oct-2022`, `Guatemala: 29-dic-2023`).
- **Corrección del 1-ene-2027:** los datos de Guatemala (MSPAS) corresponden al tablero actualizado al **10-ago-2026**. La versión anterior de este repositorio los fechaba por error al 1-may-2023. Los valores no cambiaron, solo las etiquetas. Las copias de `originales/` y `fig_original/` se conservan sin modificar, con sus rótulos previos.
- **Revisión de redacción del 1-ene-2027:** se sustituyeron en este archivo y en `INFORME.md` las frases que podían leerse como causales y se actualizaron los pendientes. Los datos, el código y los resultados no cambiaron.
- Se añadieron `os.makedirs(..., exist_ok=True)` y `sum(axis=1)` (compatibilidad con pandas 3/4).
- Se corrigieron solapamientos y recortes de etiquetas en las Figuras 3 y 4, y el tamaño del marcador de leyenda en la Figura 4B.

## Licencias

- **Código** (scripts `.py` y código de los notebooks): [MIT](LICENSE).
- **Informe, figuras y tablas de elaboración propia** (`INFORME.md`, `README.md`, `fig/`, `fig_original/` y tablas de resultados): [Creative Commons Atribución 4.0 Internacional (CC BY 4.0)](LICENSE-CC-BY-4.0.txt).
- **Datos oficiales y de terceros** (INEGI, INE, Secretaría de Salud, MSPAS, SESA, IMSS, Our World in Data y otros): conservan las condiciones de uso de sus fuentes y no quedan cubiertos por estas licencias.
