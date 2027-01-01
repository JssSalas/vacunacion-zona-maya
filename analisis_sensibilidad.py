"""Análisis de sensibilidad: influencia de las capitales y de Chiapas, errores robustos y serie nacional del MSPAS.

Ejecutar después de analisis.py, desde la raíz del repositorio:
    python analisis_sensibilidad.py

Insumos: data/mexico_entidades.csv, data/guatemala_departamentos.csv, data/mspas_municipal_raw.csv
         y data/mspas_dosis_por_fecha_nacional.csv.
Salidas: resultados_sensibilidad.txt y data/sensibilidad_brechas.csv.

Nota: los valores p HC3 usan la distribución t (use_t=True), más conservadora con muestras pequeñas.
analisis.py usa la distribución normal, por lo que sus valores p HC3 son algo menores.
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

mx = pd.read_csv('data/mexico_entidades.csv')
gt = pd.read_csv('data/guatemala_departamentos.csv')
out = []


def P(*a):
    out.append(' '.join(str(x) for x in a))


def wavg(d, c):
    """Media ponderada por población."""
    return np.average(d[c], weights=d['pob'])


def ci(d, y, r):
    """Índice de concentración; positivo = cobertura concentrada en unidades menos indígenas."""
    d = d.sort_values(r, ascending=False)
    w = d['pob'] / d['pob'].sum()
    rango = w.cumsum() - w / 2
    mu = np.average(d[y], weights=w)
    return 2 * np.sum(w * (d[y] - mu) * (rango - 0.5)) / mu


MX = ('cob1_dic21', 'd100_abr23', 'pct_hli')
GT = ('d1', 'd100', 'pct_maya')
escenarios = [
    ('México', 'Todas las entidades', mx, MX),
    ('México', 'Sin Ciudad de México', mx[mx.ent != 'CIUDAD DE MEXICO'], MX),
    ('México', 'Sin Ciudad de México ni Estado de México', mx[~mx.ent.isin(['CIUDAD DE MEXICO', 'MEXICO'])], MX),
    ('México', 'Sin Chiapas', mx[mx.ent != 'CHIAPAS'], MX),
    ('Guatemala', 'Todos los departamentos', gt, GT),
    ('Guatemala', 'Sin el departamento de Guatemala', gt[gt.depto != 'Guatemala'], GT),
]

filas = []
for pais, nombre, d, (cob, dosis, ind) in escenarios:
    maya, resto = d[d.zona_maya], d[~d.zona_maya]
    a, b = wavg(maya, cob), wavg(resto, cob)
    a2, b2 = wavg(maya, dosis), wavg(resto, dosis)
    rho_i, p_i = stats.spearmanr(d[ind], d[cob])
    rho_r, p_r = stats.spearmanr(d.pct_rural, d[cob])
    rho_ir, p_ir = stats.spearmanr(d[ind], d.pct_rural)
    modelo = smf.wls(f'{cob} ~ {ind} + pct_rural', data=d, weights=d['pob'])
    m, h = modelo.fit(), modelo.fit(cov_type='HC3', use_t=True)
    ic = m.conf_int()
    filas.append({
        'pais': pais, 'escenario': nombre, 'n': len(d),
        'maya': a, 'resto': b, 'dif': a - b, 'razon': a / b,
        'd100_maya': a2, 'd100_resto': b2, 'razon_d100': a2 / b2,
        'indice_conc': ci(d, cob, ind),
        'rho_ind': rho_i, 'p_ind': p_i, 'rho_rural': rho_r, 'p_rural': p_r,
        'rho_ind_rural': rho_ir, 'p_ind_rural': p_ir,
        'b_ind': m.params[ind], 'li_ind': ic.loc[ind, 0], 'ls_ind': ic.loc[ind, 1], 'pw_ind': m.pvalues[ind],
        'b_rur': m.params['pct_rural'], 'li_rur': ic.loc['pct_rural', 0], 'ls_rur': ic.loc['pct_rural', 1],
        'pw_rur': m.pvalues['pct_rural'],
        'phc3_ind': h.pvalues[ind], 'phc3_rur': h.pvalues['pct_rural'], 'r2': m.rsquared,
    })

T = pd.DataFrame(filas)
T.to_csv('data/sensibilidad_brechas.csv', index=False, float_format='%.6f')
for fila in filas:
    P(f"\n=== {fila['pais']} | {fila['escenario']} (n = {fila['n']}) ===")
    for k, v in fila.items():
        if k not in ('pais', 'escenario', 'n'):
            P(f'  {k:14s} {v:9.4f}')

# ---- Guatemala sin la capital
g = gt[gt.depto != 'Guatemala']
P('\n=== Guatemala: detalle sin el departamento de Guatemala ===')
for etq, d in [('Con capital', gt), ('Sin capital', g)]:
    P(f'  Esquema completo, {etq.lower()}: zona maya {wavg(d[d.zona_maya], "esq"):.1f}% | resto {wavg(d[~d.zona_maya], "esq"):.1f}%')
P(f'  Primera dosis: >85% maya {wavg(g[g.pct_maya > 85], "d1"):.1f}%'
  f' | otros cuatro de la zona maya {wavg(g[(g.pct_maya <= 85) & g.zona_maya], "d1"):.1f}%'
  f' | resto {wavg(g[~g.zona_maya], "d1"):.1f}%')

# ---- Serie nacional del tablero MSPAS por fecha de administración
s = pd.read_csv('data/mspas_dosis_por_fecha_nacional.csv', parse_dates=['fecha'])
muni = pd.read_csv('data/mspas_municipal_raw.csv')
pob = muni.poblacion.sum()
# La serie y la base municipal corresponden al mismo acumulado del tablero.
P('\n=== Serie nacional MSPAS por fecha de administración ===')
P(f'  Primera fecha: {s.fecha.min().date()} | última: {s.fecha.max().date()} | dosis: {s.n.sum():,} | población: {pob:,}')
P(f'  Suma de la base municipal: {int(muni[["d1", "esq", "r1", "r2", "r3"]].sum().sum()):,} dosis | primeras dosis: {int(muni.d1.sum()):,}'
  f' (serie: {s[s.dosis == 1].n.sum():,})')
for f in ['2021-12-10', '2022-11-30', '2023-05-01']:
    x = s[s.fecha <= f]
    d1, d2 = x[x.dosis == 1].n.sum(), x[x.dosis == 2].n.sum()
    P(f'  Hasta {f}: 1.ª dosis {d1:,} ({100 * d1 / pob:.1f}% de la población) | 2.ª dosis {d2:,} ({100 * d2 / pob:.1f}%)'
      f' | dosis totales {x.n.sum():,} ({100 * x.n.sum() / s.n.sum():.2f}% del acumulado)')
post = s[s.fecha > '2023-05-01']
P(f'  Posteriores al 2023-05-01: {post.n.sum():,} dosis, de ellas {post[post.dosis == 1].n.sum():,} primeras dosis')

texto = '\n'.join(out).strip() + '\n'
with open('resultados_sensibilidad.txt', 'w', encoding='utf-8') as fh:
    fh.write(texto)
print(texto)
