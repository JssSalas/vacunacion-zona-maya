# Informe de reproducción, auditoría y resultados: vacunación contra COVID-19 en la zona maya (México y Guatemala)

> **Resumen ejecutivo:** Ambos scripts originales se reprodujeron sin errores y generaron **coincidencias exactas byte a byte** frente a los tres archivos CSV de referencia (`mexico_entidades.csv`, `qroo_municipal_dosis.csv` y `chiapas_puntos_oficiales.csv`). La auditoría detectó discrepancias de fechas/etiquetas, un comentario invertido en el índice de concentración, pequeños detalles metodológicos (denominadores mezclados en Guatemala, omisión de `r3`, comparación no contemporánea en Quintana Roo) y solapamientos/recortes visuales en las Figuras 3 y 4. Se preservaron los originales en `originales/` y se generaron versiones auditadas y corregidas junto con notebooks listos para Google Colab.

---

## 1. Verificación de reproducibilidad

| Archivo de salida | Comparación contra referencia previa | Estado |
| :--- | :--- | :--- |
| `data/mexico_entidades.csv` | `diff -u` contra `referencia/mexico_entidades.csv` | Coincidencia exacta (byte a byte) |
| `data/qroo_municipal_dosis.csv` | `diff -u` contra `referencia/qroo_municipal_dosis.csv` | Coincidencia exacta (byte a byte) |
| `data/chiapas_puntos_oficiales.csv` | `diff -u` contra `referencia/chiapas_puntos_oficiales.csv` | Coincidencia exacta (byte a byte) |
| `data/guatemala_departamentos.csv` | Reconstruido desde `mspas_municipal_raw.csv` (340 municipios, 22 departamentos) | Sin referencia previa; auditado contra valores internos |

**Validación cruzada de insumos crudos:**
- `etn.xlsx` (hoja `02`): la suma de las 32 entidades (`119,976,584` hab. de 3+ años; `7,364,645` HLI) coincide exactamente con la fila nacional (`Estados Unidos Mexicanos`).
- `pob.xlsx` (hoja `01`): la suma de las 32 entidades (`126,014,024` hab.; `26,983,528` en localidades `<2,500` hab., cols. `3–6`) coincide exactamente con la fila nacional.
- `mxvac.xlsx` (hoja `DATA_SET`): `3,325` filas, `0` nulos, `0` duplicados, `32` entidades, rango **dic-2020 a feb-2024** (`211,638,039` dosis totales; `210,377,024` hasta abr-2023).
- `municipios_inegi2020_peninsula_chiapas.csv`: diferencia exacta de **`0`** en población total y HLI frente a `etn.xlsx` y `pob.xlsx` en Campeche (12 mun.), Chiapas (124 mun.), Quintana Roo (11 mun.) y Yucatán (106 mun.). Los 18 municipios del Distrito de Salud II de Chiapas se emparejan 18/18.

---

## 2. Hallazgos de auditoría y correcciones aplicadas

### 2.1 Etiquetas, fechas y comentarios

| Hallazgo | Evidencia | Acción aplicada |
| :--- | :--- | :--- |
| **Fecha inconsistente en Guatemala (MSPAS)** | En `analisis_original.py`, línea 27 indica `corte 1-may-2023`, pero el eje Y de la Figura 3 (línea 91) dice `corte 10-ago-2026` y el pie dice `(2026)`. `mspas_municipal_raw.csv` no incluye columna de fecha. Al contrastar los valores manuales contra el CSV, la diferencia máx. es `0.39 pp` en `d1` y `0.62 pp` en `esq` (compatible con redondeo y diferencia poblacional). | **Corregido el 1-ene-2027:** la fecha correcta es **`10-ago-2026`**. El [tablero del MSPAS](https://tableros.mspas.gob.gt/covid/) indica “Actualizado en: 10/08/2026 23:59” y su serie por fecha de administración llega al `24-feb-2026`, con `123,364` dosis posteriores al `1-may-2023`. La suma de la serie coincide exactamente con la del CSV municipal (`20,491,866`). La versión anterior de este informe había unificado la etiqueta al `1-may-2023`. |
| **Fin truncado/rezagado de series OWID** | `owid1.csv` y `owid2.csv` terminan el **`2022-10-07`** en México y el **`2023-12-29`** en Guatemala. El script original cortaba la Figura 1 en `2023-06-30` e imprimía el dato de México del `2022-10-07` (`75.6% / 63.6%`) como si fuera `2022-12-31` y `2023-04-30`. | Se extendió la Figura 1 hasta ene-2024 marcando el fin real de México (`7-oct-2022`), y la impresión tabular ahora muestra `dato_real` y marca `[dato rezagado]` si supera 14 días. |
| **Comentario invertido en índice de concentración `ci()`** | Línea 58 decía `negativo = concentrado en menos indígenas`, pero al ordenar `ascending=False` (`r≈0` = más indígena, `r≈1` = menos indígena), un **`CI` positivo** (`+0.027` MX, `+0.079` GT) significa mayor cobertura en áreas *menos* indígenas. | Se corrigió el comentario en `analisis.py` (la fórmula y los signos numéricos ya seguían la convención estándar de equidad). |
| **Advertencias y portabilidad** | Faltaba crear `data/` y `fig/` y se usaba `.sum(1)` (obsoleto en pandas 3/4). | Se añadieron `os.makedirs(..., exist_ok=True)` y `.sum(axis=1)`. |

### 2.2 Auditoría metodológica y anomalías en datos crudos

1. **Datos transcritos en código sin archivo fuente adjunto:**
   - `cob1_dic21` (México, SSA 10-dic-2021) en `analisis.py`.
   - `dosis` por municipio de Quintana Roo (SESA 19-oct-2022) y `puntos` de Chiapas (IMSS/SSA) en `analisis_municipal.py` (con URLs de referencia documentadas en los scripts).
2. **Denominadores mezclados en Guatemala (`pob` INE 2018 vs. `poblacion` MSPAS):**
   - Totales muy cercanos (`14,901,286` vs. `14,853,007`, `-0.32%`), pero por departamento oscilan entre `-7.34%` (Chiquimula) y `+7.90%` (Sacatepéquez).
   - Impacto mínimo en resultados: con pesos MSPAS, `gt_maya_d1` pasa de `50.8%` a `51.1%` y el coeficiente WLS de `pct_maya` pasa de `-0.068` (`p=0.267`) a `-0.066` (`p=0.288`).
3. **Columna `r3` omitida y redondeo previo en `d100` de Guatemala:**
   - `mspas_municipal_raw.csv` incluye `15,699` dosis `r3`. Diferencia máx. por redondeo intermedio: `0.14 pp`; al incluir `r3`: `0.51 pp` (Petén). Se conservó `d100` sin redondeo intermedio y se agregó `d100_con_r3`.
4. **Anomalías esperables por registro administrativo en MSPAS:**
   - **11 municipios** presentan `d1 > poblacion` (destaca Ciudad de Guatemala: `1,569,345` dosis vs. `1,089,167` hab., compatible con un registro por lugar de aplicación y no de residencia).
   - **2 municipios** presentan `esq > d1` (Sololá: `989` vs. `936`; Petén: `22,831` vs. `20,193`, posiblemente relacionado con vacunas monodosis).
5. **Salto de abril de 2022 en Campeche (`mxvac.xlsx`):**
   - Campeche registró **`309,218` dosis** en abril de 2022 (`309,146` de `AstraZeneca Adulto`), frente a `27,641` en marzo y `12,456` en mayo — fue la 3.ª entidad con más dosis aplicadas del país ese mes (posible carga atrasada o campaña concentrada). Se anotó en la Figura 2.
6. **Comparación federal y estructura etaria en Quintana Roo:**
   - El acumulado SESA al 19-oct-2022 (`3,549,858` dosis) es **`+4.75%`** mayor que el corte federal equivalente (`<= oct-2022`, `3,389,027`) y `+4.48%` mayor que el total federal acumulado hasta feb-2024 (`3,397,556`).
   - La zona maya tiene menor dosis/100 hab. (`189.5` vs. `191.2`, `ρ=-0.28, p=0.40`), pero **mayor dosis por adulto `18+`** (`2.99` vs. `2.73`, `ρ=+0.30, p=0.37`), lo cual es coherente con una estructura etaria más joven (`63.4%` de población `18+` vs. `70.2%` en el resto).

---

## 3. Síntesis de resultados estadísticos

### 3.1 Correlaciones de Spearman y brechas ponderadas

| Indicador | México (32 entidades) | Guatemala (22 deptos.) |
| :--- | :--- | :--- |
| Spearman % indígena vs. cobertura 1.ª dosis | `ρ = -0.286` (`p = 0.1123`) | `ρ = -0.318` (`p = 0.1494`) |
| Spearman % indígena vs. dosis/100 hab. | `ρ = -0.232` (`p = 0.2020`) | `ρ = -0.312` (`p = 0.1571`; con `r3`: `-0.303`, `p=0.1701`) |
| Spearman % indígena vs. esquema completo | — | `ρ = -0.328` (`p = 0.1361`) |
| Spearman % rural vs. cobertura 1.ª dosis | **`ρ = -0.372` (`p = 0.0362`)** | **`ρ = -0.530` (`p = 0.0111`)** |
| Cobertura zona maya vs. resto (1.ª dosis) | `78.0%` vs. `86.7%` (**`-8.7 pp`**) | `50.8%` vs. `65.7%` (**`-14.9 pp`**) |
| Dosis/100 hab. zona maya vs. resto | `139.4` vs. `170.1` (**`-30.7`**) | `111.2` vs. `152.9` (**`-41.7`**) |
| Índice de concentración (`CI`, positivo = favorece menos indígenas) | **`+0.027`** | **`+0.079`** |

### 3.2 Regresiones WLS ponderadas por población (convencional vs. robusta HC3)

- **México** (`cob1_dic21 ~ pct_hli + pct_rural`, `R² = 0.537`, `VIF = 1.55`, `n = 32`):
  - `Intercept`: `+94.03`
  - `pct_hli`: **`-0.398`** (SE conv. `0.197`, `p = 0.052` | SE `HC3` `0.243`, `p = 0.101`)
  - `pct_rural`: **`-0.269`** (SE conv. `0.111`, `p = 0.021` | SE `HC3` `0.137`, `p = 0.050`)
- **Guatemala** (`d1 ~ pct_maya + pct_rural`, `R² = 0.790`, `VIF = 1.06`, `n = 22`):
  - `Intercept`: `+88.74`
  - `pct_maya`: **`-0.068`** (SE conv. `0.060`, `p = 0.267` | SE `HC3` `0.074`, `p = 0.354`)
  - `pct_rural`: **`-0.566`** (SE conv. `0.085`, `p < 0.001` | SE `HC3` `0.241`, `p = 0.019`)

Al incluir ambos predictores, el porcentaje rural tuvo la asociación estadísticamente más fuerte con una menor cobertura en los dos países. En México, el coeficiente de lengua indígena fue de mayor magnitud pero menos preciso (`-0.40 pp` por cada `1 pp` de HLI) y bajó a `-0.23` al excluir Chiapas (`61%` de cobertura; `1.78%` de las dosis nacionales frente a `4.40%` de la población). Los modelos no incluyen pobreza, escolaridad ni oferta de servicios, y el diseño ecológico no permite atribuir causas.

### 3.3 Análisis de sensibilidad

Generado con `analisis_sensibilidad.py` (salidas: `resultados_sensibilidad.txt` y `data/sensibilidad_brechas.csv`). `ρ` y `β` son la correlación de Spearman y el coeficiente WLS del porcentaje rural.

| Escenario | n | Zona maya vs. resto (1.ª dosis) | Diferencia (pp) | Razón | CI | `ρ` rural (`p`) | `β` rural (`p` HC3) |
| :--- | ---: | :--- | ---: | ---: | ---: | :--- | :--- |
| México, todas las entidades | 32 | `78.0%` vs. `86.7%` | `-8.7` | `0.90` | `+0.027` | `-0.37` (`0.036`) | `-0.27` (`0.060`) |
| Sin Ciudad de México | 31 | `78.0%` vs. `85.5%` | `-7.5` | `0.91` | `+0.025` | `-0.31` (`0.091`) | `-0.18` (`0.212`) |
| Sin Ciudad de México ni Estado de México | 30 | `78.0%` vs. `84.3%` | `-6.2` | `0.93` | `+0.027` | `-0.31` (`0.100`) | `-0.14` (`0.374`) |
| Sin Chiapas | 31 | `90.6%` vs. `86.7%` | `+3.9` | `1.05` | `+0.016` | `-0.31` (`0.091`) | `-0.26` (`0.075`) |
| Guatemala, todos los departamentos | 22 | `50.8%` vs. `65.7%` | `-14.9` | `0.77` | `+0.079` | `-0.53` (`0.011`) | `-0.57` (`0.030`) |
| Sin el departamento de Guatemala | 21 | `50.8%` vs. `55.0%` | `-4.2` | `0.92` | `+0.036` | `-0.46` (`0.036`) | `-0.35` (`0.051`) |

- **Guatemala:** la brecha baja de `14.9` a `4.2` puntos sin la capital. El rezago se concentra en los cuatro departamentos con más de 85% de población maya (`42.7%`); los otros cuatro de la zona maya (`59.2%`) superan al resto sin la capital (`55.0%`).
- **México:** la brecha se invierte al excluir Chiapas. La asociación con la ruralidad se debilita al excluir la Ciudad de México.
- **Valores `p` HC3:** aquí usan la distribución `t`, más conservadora con muestras pequeñas; los de la sección 3.2 usan la normal. Por eso difieren (`0.060` frente a `0.050` en México; `0.030` frente a `0.019` en Guatemala).

### 3.4 Análisis municipal de Tabasco

Generado con `analisis_municipal_tabasco.py` (salidas: `resultados_municipal_tabasco.txt`, `data/tabasco_municipal_resultados.csv` y `data/disponibilidad_municipal.csv`). Fuentes: anexos COVID-19 del [3.er](https://informe.tabasco.gob.mx/pdf/informe_gobierno/covid_2021.pdf), [4.º](https://informe.tabasco.gob.mx/pdf/informe_gobierno/covid_2022.pdf) y [5.º](https://informe.tabasco.gob.mx/pdf/informe_gobierno/covid_2023.pdf) informes de gobierno de Tabasco.

| Grupo | Dosis por 100 hab. (sep-2021) | 1.ª dosis + única por 100 de 18+ (sep-2021) | Esquema completo por 100 de 18+ (sep-2021) | Esquemas acumulados por 100 hab. (sep-2023) |
| :--- | ---: | ---: | ---: | ---: |
| HLI de 10% o más (Centla, Nacajuca, Tacotalpa) | `74.4` | `76.7` | `41.1` | `66.6` |
| HLI menor de 10% (14 municipios) | `90.4` | `87.5` | `51.3` | `84.2` |
| Estado | `88.4` | `86.1` | `50.0` | `82.0` |

Correlaciones de Spearman (n = 17):

| Indicador | `ρ` % HLI (`p`) | `ρ` % rural (`p`) |
| :--- | :--- | :--- |
| Dosis por 100 hab. | `-0.29` (`0.264`) | `-0.30` (`0.248`) |
| 1.ª dosis + única por 100 de 18+ | `-0.04` (`0.866`) | `-0.15` (`0.560`) |
| Esquema completo por 100 de 18+ | `-0.25` (`0.338`) | `-0.20` (`0.445`) |
| Esquemas acumulados por 100 hab. (2023) | `-0.40` (`0.115`) | `0.16` (`0.548`) |

- Los tres municipios con más hablantes de lengua indígena quedaron por debajo del conjunto de los demás en los cuatro indicadores, pero ninguna correlación fue estadísticamente distinguible de cero. El resultado se mantiene al excluir Centro, el municipio de la capital.
- El umbral de 10% se eligió para este análisis porque ningún municipio de Tabasco alcanza el 30% usado en Quintana Roo.
- El informe no especifica si las dosis se cuentan por municipio de aplicación o de residencia. El valor de Paraíso (`111.6` por cada 100 personas de 18 años y más) es compatible con un conteo por lugar de aplicación, pero también con diferencias en el denominador.
- El total estatal de 2021 (`2,123,466`) supera en `5.1%` a la serie federal de enero a septiembre (`2,020,081`).
- El informe de 2021 rotula una fila como "Jalpa de Macuspana"; se interpretó como Jalpa de Méndez, el único municipio que falta en el cuadro.
- Los esquemas completos de 2022 (`975,946`) no coinciden con la suma de segundas dosis y dosis únicas del mismo informe (`916,648`), por lo que el acumulado a 2023 es orientativo.
- Las cifras de Tabasco y de Quintana Roo tienen fechas y definiciones distintas y no son comparables entre sí.

**Disponibilidad:** hay cifra propia para `30` de `270` municipios: Quintana Roo `11/11`, Tabasco `17/17`, Chiapas `2/124` (más un dato agregado del Distrito de Salud II), Yucatán `0/106` y Campeche `0/12`.

---

## 4. Figuras verificadas y corregidas

````carousel
![Figura 1. Cobertura nacional de vacunación contra COVID-19](fig/fig1_nacional.png)
<!-- slide -->
![Figura 2. Dosis acumuladas en las entidades de la zona maya de México](fig/fig2_mx_series.png)
<!-- slide -->
![Figura 3. Proporción de población indígena y cobertura por unidad subnacional](fig/fig3_gradiente.png)
<!-- slide -->
![Figura 4. Análisis municipal de Quintana Roo y puntos oficiales de Chiapas](fig/fig4_municipal.png)
<!-- slide -->
![Figura 5. Análisis municipal de Tabasco](fig/fig5_tabasco.png)
````

---

## 5. Estado de publicación y pendientes

**Completado (1-ene-2027):**
- Repositorio público con los scripts auditados, los originales, los datos, las figuras y los resultados.
- Notebooks con enlace directo **Open in Colab** en el `README.md`.
- Fecha de los datos de Guatemala corregida a `10-ago-2026` y análisis de sensibilidad incorporado.
- Licencias definidas: MIT para el código y CC BY 4.0 para el informe, las figuras y las tablas propias.
- Análisis municipal de Tabasco (17 municipios) y tabla de disponibilidad por entidad.

**Pendiente:**
- Adjuntar los archivos fuente de los datos transcritos en el código (sección 2.2, punto 1): cobertura de México al 10-dic-2021, dosis municipales de Quintana Roo y puntos oficiales de Chiapas.
- Completar el análisis municipal de México con Yucatán, Campeche y los 122 municipios de Chiapas sin cifra propia. Se consultaron los informes de gobierno de Yucatán (2021 y 2022) y de Campeche (2021, 2022 y 2023) y solo publican totales estatales de COVID-19. Depende de la respuesta a la solicitud de información enviada a la Secretaría de Salud federal.
