# Vacunación contra COVID-19 en la zona maya (México y Guatemala)

Análisis reproducible de la cobertura de vacunación contra COVID-19 en México (32 entidades federativas), Guatemala (22 departamentos) y casos municipales de Quintana Roo (11 municipios) y Chiapas (puntos oficiales reportados por IMSS y SSA estatal).

## Estructura del proyecto

```text
.
├── analisis.py                       # Script principal (versión auditada y corregida)
├── analisis_municipal.py             # Script municipal Q. Roo y Chiapas (versión auditada)
├── originales/                       # Copias intactas de los scripts originales subidos
│   ├── analisis_original.py
│   └── analisis_municipal_original.py
├── notebooks/                        # Notebooks listos para Google Colab
│   ├── analisis_subnacional_mx_gt.ipynb
│   └── analisis_municipal_qroo_chiapas.ipynb
├── data/                             # Insumos crudos y tablas derivadas generadas
├── referencia/                       # Salidas previas aportadas para verificación byte a byte
├── fig/                              # Figuras 1–4 regeneradas y corregidas
├── fig_original/                     # Figuras producidas por los scripts originales
├── resultados.txt                    # Resumen estadístico completo (México y Guatemala)
├── resultados_municipal.txt          # Resumen estadístico municipal (Q. Roo y Chiapas)
└── requirements.txt                  # Dependencias Python
```

## Ejecución local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python analisis.py
python analisis_municipal.py
```

## Ejecución en Google Colab

Los notebooks en `notebooks/` detectan automáticamente si se ejecutan en Google Colab, instalan las dependencias faltantes y permiten montar la carpeta de Google Drive o clonar este repositorio.

- **Análisis subnacional (México y Guatemala):** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/JssSalas/vacunacion-zona-maya/blob/main/notebooks/analisis_subnacional_mx_gt.ipynb)
- **Análisis municipal (Quintana Roo y Chiapas):** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/JssSalas/vacunacion-zona-maya/blob/main/notebooks/analisis_municipal_qroo_chiapas.ipynb)

## Principales correcciones de auditoría

- Se verificó coincidencia **exacta byte a byte** de los tres CSV de salida (`mexico_entidades.csv`, `qroo_municipal_dosis.csv`, `chiapas_puntos_oficiales.csv`) al reproducir los scripts originales.
- Se corrigió el comentario invertido del índice de concentración `ci()` en `analisis.py` (un valor positivo indica concentración en áreas *menos* indígenas).
- Se eliminó el redondeo intermedio en `d100` de Guatemala y se añadió `r3`, `d100_con_r3`, `pob_mspas`, errores estándar robustos `HC3`, `VIF` y sensibilidad con pesos MSPAS.
- Se transparentó el fin real de las series de Our World in Data (`México: 7-oct-2022`, `Guatemala: 29-dic-2023`) y se unificó la fecha de corte de Guatemala (MSPAS) al **1-may-2023** (corrigiendo la etiqueta previa `10-ago-2026` en la Figura 3).
- Se añadieron `os.makedirs(..., exist_ok=True)` y `sum(axis=1)` (compatibilidad con pandas 3/4).
- Se corrigieron solapamientos y recortes de etiquetas en las Figuras 3 y 4, y el tamaño del marcador de leyenda en la Figura 4B.
