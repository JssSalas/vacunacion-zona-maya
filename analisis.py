"""Análisis subnacional de vacunación contra COVID-19: México (32 entidades) y Guatemala (22 departamentos).

Versión auditada y corregida (original preservado en originales/analisis_original.py):
- Crea automáticamente data/ y fig/ si no existen.
- Corrige advertencias de pandas 3/4 (sum(axis=1)).
- Corrige el comentario invertido del índice de concentración (ci).
- Calcula d100 de Guatemala sin redondeo intermedio y conserva r3, d100_con_r3 y pob_mspas para auditoría.
- Reporta errores estándar robustos HC3, VIF y sensibilidad con pesos MSPAS en las regresiones WLS.
- Corrige etiquetas de rango temporal en Figura 1 (México hasta oct-2022; Guatemala hasta dic-2023) y
  Figura 2 (dic-2020 a feb-2024), y rotula en Figura 3 la fecha de actualización del tablero MSPAS (10-ago-2026).
- Evita solapamientos y recortes de etiquetas en Figura 3.
- Evita el arrastre silencioso de fechas en el resumen tabular de Our World in Data.
"""
import os
import re
import unicodedata
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

os.makedirs('data', exist_ok=True)
os.makedirs('fig', exist_ok=True)


def norm(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper()
    return re.sub(r'^\d+\s+', '', s).strip()


# ---- México (INEGI Censo 2020 + SSA dic-2021 + solicitud transparencia dic-2020 a feb-2024)
e = pd.read_excel('data/etn.xlsx', '02', header=None, skiprows=8)
e = e[(e[1] == 'Total') & (e[2] == 'Total') & (e[0] != 'Estados Unidos Mexicanos')]
e = pd.DataFrame({'ent': e[0].map(norm), 'p3': e[3].astype(float), 'hli': e[4].astype(float)})

p = pd.read_excel('data/pob.xlsx', '01', header=None)
p = p[(p[1] == 'Población') & (p[0] != 'Estados Unidos Mexicanos')]
p = pd.DataFrame({
    'ent': p[0].map(norm),
    'pob': p[2].astype(float),
    'rural': p[[3, 4, 5, 6]].astype(float).sum(axis=1),
})

mx = e.merge(p, on='ent')
mx['pct_hli'] = 100 * mx.hli / mx.p3
mx['pct_rural'] = 100 * mx.rural / mx.pob
fix = {
    'COAHUILA DE ZARAGOZA': 'COAHUILA',
    'MICHOACAN DE OCAMPO': 'MICHOACAN',
    'VERACRUZ DE IGNACIO DE LA LLAVE': 'VERACRUZ',
}
mx['ent'] = mx.ent.replace(fix)

# Nota de auditoría: diccionario transcrito de SSA (corte 10-dic-2021); sin archivo crudo adjunto.
cov = {
    'AGUASCALIENTES': 91, 'BAJA CALIFORNIA': 91, 'BAJA CALIFORNIA SUR': 91, 'CAMPECHE': 84,
    'CHIAPAS': 61, 'CHIHUAHUA': 85, 'CIUDAD DE MEXICO': 100, 'COAHUILA': 85, 'COLIMA': 78,
    'DURANGO': 87, 'MEXICO': 92, 'GUANAJUATO': 89, 'GUERRERO': 72, 'HIDALGO': 89, 'JALISCO': 79,
    'MICHOACAN': 83, 'MORELOS': 83, 'NAYARIT': 78, 'NUEVO LEON': 91, 'OAXACA': 70, 'PUEBLA': 87,
    'QUERETARO': 96, 'QUINTANA ROO': 98, 'SAN LUIS POTOSI': 94, 'SINALOA': 90, 'SONORA': 82,
    'TABASCO': 91, 'TAMAULIPAS': 86, 'TLAXCALA': 85, 'VERACRUZ': 76, 'YUCATAN': 87, 'ZACATECAS': 90,
}
mx['cob1_dic21'] = mx.ent.map(cov)

v = pd.read_excel('data/mxvac.xlsx', 'DATA_SET')
v['ent'] = v.Ent_Inegi.map(norm)
mes = {
    m: i + 1
    for i, m in enumerate([
        'ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO',
        'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE',
    ])
}
v['fecha'] = pd.to_datetime(dict(year=v['Año'], month=v.MES.map(mes), day=1))
assert v.fecha.notna().all(), 'Existen meses no mapeados en mxvac.xlsx'

tot = v.groupby('ent').DOSIS_TOTAL.sum()
hasta = v[v.fecha <= '2023-04-01'].groupby('ent').DOSIS_TOTAL.sum()
mx['dosis_total'] = mx.ent.map(tot)
mx['dosis_abr23'] = mx.ent.map(hasta)
mx['d100_total'] = 100 * mx.dosis_total / mx.pob
mx['d100_abr23'] = 100 * mx.dosis_abr23 / mx.pob
maya_mx = ['YUCATAN', 'CAMPECHE', 'QUINTANA ROO', 'CHIAPAS', 'TABASCO']
mx['zona_maya'] = mx.ent.isin(maya_mx)
assert mx.cob1_dic21.notna().all() and mx.dosis_total.notna().all(), mx[mx.isna().any(axis=1)]

# Serie mensual acumulada por 100 habitantes
s = v[v.ent.isin(maya_mx)].groupby(['ent', 'fecha']).DOSIS_TOTAL.sum().unstack(0).fillna(0).cumsum()
s = s.div(mx.set_index('ent').pob[maya_mx]) * 100
nac = v.groupby('fecha').DOSIS_TOTAL.sum().cumsum() / mx.pob.sum() * 100

# ---- Guatemala (INE Censo 2018 + tablero MSPAS, 340 municipios en mspas_municipal_raw.csv)
# Nota de auditoría: los valores iniciales (d1, esq, r1, r2) se sustituyen abajo por los agregados
# municipales de data/mspas_municipal_raw.csv (sin columna de fecha en el archivo).
gt = pd.DataFrame([
    ('Guatemala', 3015081, 13.3, 264116, 87, 73, 43, 8),
    ('El Progreso', 176632, 1.5, 85216, 62, 50, 23, 3),
    ('Sacatepéquez', 330469, 40.2, 38103, 74, 64, 38, 7),
    ('Chimaltenango', 615776, 78.2, 282476, 71, 58, 29, 4),
    ('Escuintla', 733181, 5.1, 284650, 64, 48, 25, 3),
    ('Santa Rosa', 396607, 2.0, 212395, 53, 40, 18, 2),
    ('Sololá', 421583, 96.4, 162050, 43, 34, 16, 2),
    ('Totonicapán', 418569, 98.0, 213631, 49, 39, 18, 2),
    ('Quetzaltenango', 799101, 50.9, 307267, 66, 55, 29, 5),
    ('Suchitepéquez', 554695, 38.1, 288506, 55, 44, 24, 3),
    ('Retalhuleu', 326828, 15.0, 139427, 56, 46, 26, 5),
    ('San Marcos', 1032277, 30.8, 770244, 55, 42, 19, 2),
    ('Huehuetenango', 1170669, 65.0, 843372, 50, 37, 17, 2),
    ('Quiché', 949261, 89.2, 642692, 43, 32, 16, 3),
    ('Baja Verapaz', 299476, 60.0, 179195, 54, 44, 22, 2),
    ('Alta Verapaz', 1215038, 92.9, 835330, 40, 25, 11, 1),
    ('Petén', 545600, 30.2, 324803, 51, 38, 21, 5),
    ('Izabal', 408688, 28.2, 241035, 39, 29, 12, 1),
    ('Zacapa', 245374, 1.9, 136889, 53, 41, 20, 2),
    ('Chiquimula', 415063, 26.8, 259892, 53, 43, 21, 2),
    ('Jalapa', 342923, 7.3, 126848, 44, 36, 15, 1),
    ('Jutiapa', 488395, 1.0, 238641, 55, 45, 20, 2),
], columns=['depto', 'pob', 'pct_maya', 'rural', 'd1', 'esq', 'r1', 'r2'])

_m = pd.read_csv('data/mspas_municipal_raw.csv')
_g = _m.groupby('departamento')[['poblacion', 'd1', 'esq', 'r1', 'r2', 'r3']].sum()
_g.index = _g.index.map(norm)
gt_key = gt.depto.map(norm)
gt['pob_mspas'] = gt_key.map(_g['poblacion'])
for _c in ['d1', 'esq', 'r1', 'r2', 'r3']:
    gt[_c] = gt_key.map(100 * _g[_c] / _g['poblacion'])
assert gt[['d1', 'esq', 'r1', 'r2', 'r3', 'pob_mspas']].notna().all().all()

gt['pct_rural'] = 100 * gt.rural / gt.pob
# Suma sin redondeo intermedio (además se guarda d100_con_r3 y versión redondeada original)
gt['d100'] = gt[['d1', 'esq', 'r1', 'r2']].sum(axis=1)
gt['d100_con_r3'] = gt[['d1', 'esq', 'r1', 'r2', 'r3']].sum(axis=1)
gt['zona_maya'] = gt.pct_maya >= 50

# ---- Estadística
def spear(x, y):
    r, pv = stats.spearmanr(x, y)
    return float(r), float(pv)


res = {
    'mx_hli_cob': spear(mx.pct_hli, mx.cob1_dic21),
    'mx_hli_d100': spear(mx.pct_hli, mx.d100_abr23),
    'mx_rural_cob': spear(mx.pct_rural, mx.cob1_dic21),
    'gt_maya_d1': spear(gt.pct_maya, gt.d1),
    'gt_maya_esq': spear(gt.pct_maya, gt.esq),
    'gt_rural_d1': spear(gt.pct_rural, gt.d1),
    'gt_maya_d100': spear(gt.pct_maya, gt.d100),
    'gt_maya_d100_con_r3': spear(gt.pct_maya, gt.d100_con_r3),
}

mm = smf.wls('cob1_dic21 ~ pct_hli + pct_rural', data=mx, weights=mx.pob).fit()
mm_hc3 = smf.wls('cob1_dic21 ~ pct_hli + pct_rural', data=mx, weights=mx.pob).fit(cov_type='HC3')
gm = smf.wls('d1 ~ pct_maya + pct_rural', data=gt, weights=gt.pob).fit()
gm_hc3 = smf.wls('d1 ~ pct_maya + pct_rural', data=gt, weights=gt.pob).fit(cov_type='HC3')
gm_mspas_w = smf.wls('d1 ~ pct_maya + pct_rural', data=gt, weights=gt.pob_mspas).fit()

vif_mx = 1.0 / (1.0 - mx.pct_hli.corr(mx.pct_rural) ** 2)
vif_gt = 1.0 / (1.0 - gt.pct_maya.corr(gt.pct_rural) ** 2)


def wavg(df, c, wcol='pob'):
    return float(np.average(df[c], weights=df[wcol]))


br = {
    'mx_maya_cob': wavg(mx[mx.zona_maya], 'cob1_dic21'),
    'mx_resto_cob': wavg(mx[~mx.zona_maya], 'cob1_dic21'),
    'mx_maya_d100': wavg(mx[mx.zona_maya], 'd100_abr23'),
    'mx_resto_d100': wavg(mx[~mx.zona_maya], 'd100_abr23'),
    'gt_maya_d1': wavg(gt[gt.zona_maya], 'd1'),
    'gt_resto_d1': wavg(gt[~gt.zona_maya], 'd1'),
    'gt_maya_d1_pesos_mspas': wavg(gt[gt.zona_maya], 'd1', 'pob_mspas'),
    'gt_resto_d1_pesos_mspas': wavg(gt[~gt.zona_maya], 'd1', 'pob_mspas'),
    'gt_maya_esq': wavg(gt[gt.zona_maya], 'esq'),
    'gt_resto_esq': wavg(gt[~gt.zona_maya], 'esq'),
    'gt_maya_d100': wavg(gt[gt.zona_maya], 'd100'),
    'gt_resto_d100': wavg(gt[~gt.zona_maya], 'd100'),
}


# Índice de concentración: ordenado de mayor a menor % indígena (r~0 = más indígena, r~1 = menos indígena)
# => CI POSITIVO significa mayor cobertura en áreas menos indígenas (desigualdad en contra de áreas indígenas)
# => CI NEGATIVO significa mayor cobertura en áreas más indígenas.
def ci(df, y, rankvar):
    d = df.sort_values(rankvar, ascending=False).copy()
    w = d.pob / d.pob.sum()
    d['r'] = w.cumsum() - w / 2
    mu = np.average(d[y], weights=w)
    return float(2 * np.sum(w * (d[y] - mu) * (d.r - 0.5)) / mu)


br['ci_mx'] = ci(mx, 'cob1_dic21', 'pct_hli')
br['ci_gt'] = ci(gt, 'd1', 'pct_maya')

with open('resultados.txt', 'w', encoding='utf-8') as f:
    f.write('=== CORRELACIONES DE SPEARMAN ===\n')
    for k, (r, pv) in res.items():
        f.write(f'{k}: rho={r:.3f} p={pv:.4f}\n')
    f.write('\n=== PROMEDIOS PONDERADOS E ÍNDICE DE CONCENTRACIÓN ===\n')
    for k, x in br.items():
        f.write(f'{k}: {x:.3f}\n')
    f.write(f'\nVIF México (pct_hli, pct_rural): {vif_mx:.2f}\n')
    f.write(f'VIF Guatemala (pct_maya, pct_rural): {vif_gt:.2f}\n')
    f.write('\n=== WLS MÉXICO (errores convencionales) ===\n')
    f.write(mm.summary().as_text() + '\n')
    f.write('\n=== WLS MÉXICO (errores robustos HC3) ===\n')
    f.write(mm_hc3.summary().as_text() + '\n')
    f.write('\n=== WLS GUATEMALA (pesos INE 2018, errores convencionales) ===\n')
    f.write(gm.summary().as_text() + '\n')
    f.write('\n=== WLS GUATEMALA (pesos INE 2018, errores robustos HC3) ===\n')
    f.write(gm_hc3.summary().as_text() + '\n')
    f.write('\n=== WLS GUATEMALA (sensibilidad: pesos MSPAS, errores convencionales) ===\n')
    f.write(gm_mspas_w.summary().as_text() + '\n')

mx.sort_values('pct_hli', ascending=False).to_csv('data/mexico_entidades.csv', index=False)
gt_export = gt.copy()
for _c in ['d1', 'esq', 'r1', 'r2', 'r3', 'd100', 'd100_con_r3']:
    gt_export[_c] = gt_export[_c].round(2)
gt_export.sort_values('pct_maya', ascending=False).to_csv('data/guatemala_departamentos.csv', index=False)

# ---- Figuras
plt.rcParams.update({'font.size': 10, 'font.family': 'DejaVu Sans'})

# Figura 1: Cobertura nacional (OWID) — rango completo sin truncar Guatemala
o1 = pd.read_csv('data/owid1.csv', parse_dates=['day'])
o2 = pd.read_csv('data/owid2.csv', parse_dates=['day'])
fig, ax = plt.subplots(figsize=(8.6, 4.4))
for c, col in [('Mexico', '#1f5f8b'), ('Guatemala', '#c0504d')]:
    a = o1[o1.entity == c]
    b = o2[o2.entity == c]
    nm = 'México' if c == 'Mexico' else c
    ax.plot(a.day, a.iloc[:, 3], color=col, lw=2, label=f'{nm}: al menos 1 dosis')
    ax.plot(b.day, b.iloc[:, 3], color=col, lw=2, ls='--', label=f'{nm}: esquema completo')
ax.axvline(pd.Timestamp('2022-10-07'), color='#1f5f8b', ls=':', lw=1, alpha=0.6)
ax.text(pd.Timestamp('2022-10-12'), 82, 'Fin serie MX\n(7-oct-2022)', fontsize=7.5, color='#1f5f8b', va='top')
ax.set_ylabel('Personas por cada 100 habitantes')
ax.set_xlim(pd.Timestamp('2020-12-01'), pd.Timestamp('2024-01-15'))
ax.set_ylim(0, 100)
ax.grid(alpha=0.3)
ax.legend(frameon=False, fontsize=8.5, loc='upper left')
ax.set_title('Figura 1. Cobertura nacional de vacunación contra COVID-19 (MX: 2020–oct 2022; GT: 2021–dic 2023)',
             loc='left', fontsize=10.2)
fig.text(0.01, 0.01, 'Fuente: Our World in Data (Mathieu et al., 2021), a partir de datos oficiales. '
                     'Último dato: México 7-oct-2022; Guatemala 29-dic-2023.', fontsize=7.3)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig('fig/fig1_nacional.png', dpi=200)
plt.close()

# Figura 2: Serie acumulada entidades zona maya (México)
fig, ax = plt.subplots(figsize=(8.6, 4.4))
nm_mx = {'YUCATAN': 'Yucatán', 'CAMPECHE': 'Campeche', 'QUINTANA ROO': 'Quintana Roo',
         'CHIAPAS': 'Chiapas', 'TABASCO': 'Tabasco'}
for c in maya_mx:
    ax.plot(s.index, s[c], lw=1.8, label=nm_mx[c])
ax.plot(nac.index, nac, color='k', lw=2, ls=':', label='Nacional')
ax.annotate('Abr-2022: +309 mil dosis\nAstraZeneca (Campeche)',
            xy=(pd.Timestamp('2022-04-01'), s.loc['2022-04-01', 'CAMPECHE']),
            xytext=(pd.Timestamp('2022-06-15'), 108),
            fontsize=7.3, color='#d95f02',
            arrowprops=dict(arrowstyle='->', lw=0.7, color='#d95f02'))
ax.set_ylabel('Dosis acumuladas por cada 100 habitantes')
ax.grid(alpha=0.3)
ax.legend(frameon=False, fontsize=8.5, loc='upper left')
ax.set_title('Figura 2. Dosis acumuladas en las entidades de la zona maya de México (dic-2020 a feb-2024)',
             loc='left', fontsize=10.5)
fig.text(0.01, 0.01, 'Fuente: Secretaría de Salud (solicitud de transparencia, Comisión Independiente COVID-19 México); '
                     'población: INEGI, Censo 2020.', fontsize=7.3)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig('fig/fig2_mx_series.png', dpi=200)
plt.close()

# Figura 3: Gradiente indígena vs cobertura (etiquetas sin solapamiento ni recorte)
fig, axs = plt.subplots(1, 2, figsize=(11.2, 4.8))

ax = axs[0]
ax.scatter(mx.pct_hli, mx.cob1_dic21, s=mx.pob / 1e5 + 10,
           c=np.where(mx.zona_maya, '#1f5f8b', '#bbbbbb'), edgecolor='k', lw=0.4)
off_mx = {
    'CHIAPAS': (-4, 8), 'OAXACA': (-34, -14), 'YUCATAN': (5, 4),
    'QUINTANA ROO': (6, -3), 'CAMPECHE': (5, -10), 'TABASCO': (6, -3), 'GUERRERO': (5, -4),
}
lbl_mx = {'YUCATAN': 'Yucatán'}
for _, r in mx[mx.zona_maya | (mx.ent.isin(['OAXACA', 'GUERRERO']))].iterrows():
    txt = lbl_mx.get(r.ent, r.ent.title())
    ax.annotate(txt, (r.pct_hli, r.cob1_dic21), fontsize=7.5,
                xytext=off_mx.get(r.ent, (4, -3)), textcoords='offset points')
ax.set_xlim(-1.2, 36.0)
ax.set_ylim(57, 104)
ax.set_xlabel('% de población de 3+ años hablante de lengua indígena')
ax.set_ylabel('% de adultos con al menos 1 dosis (10-dic-2021)')
ax.set_title(f'A. México, 32 entidades (ρ={res["mx_hli_cob"][0]:.2f}, p={res["mx_hli_cob"][1]:.3f})',
             loc='left', fontsize=9.8)
ax.grid(alpha=0.3)

ax = axs[1]
ax.scatter(gt.pct_maya, gt.d1, s=gt.pob / 2e4 + 10,
           c=np.where(gt.zona_maya, '#c0504d', '#bbbbbb'), edgecolor='k', lw=0.4)
off_gt = {
    'Guatemala': (7, -3),
    'Izabal': (6, -3),
    'Quetzaltenango': (6, 4),
    'Chimaltenango': (-20, 9),
    'Baja Verapaz': (6, 2),
    'Huehuetenango': (6, -4),
    'Totonicapán': (-38, 11),
    'Sololá': (7, -3),
    'Quiché': (-40, 3),
    'Alta Verapaz': (-60, -16),
}
for _, r in gt[gt.zona_maya | (gt.depto.isin(['Guatemala', 'Izabal']))].iterrows():
    ox, oy = off_gt.get(r.depto, (5, -3))
    arrow = dict(arrowstyle='-', lw=0.5, color='gray') if r.depto in ('Sololá', 'Totonicapán', 'Quiché', 'Alta Verapaz') else None
    ax.annotate(r.depto, (r.pct_maya, r.d1), fontsize=7.5,
                xytext=(ox, oy), textcoords='offset points', arrowprops=arrow)
ax.set_xlim(-3, 110)
ax.set_ylim(34, 92)
ax.set_xlabel('% de población que se autoidentifica maya')
ax.set_ylabel('% con primera dosis (MSPAS, 10-ago-2026)')
ax.set_title(f'B. Guatemala, 22 departamentos (ρ={res["gt_maya_d1"][0]:.2f}, p={res["gt_maya_d1"][1]:.3f})',
             loc='left', fontsize=9.8)
ax.grid(alpha=0.3)

fig.suptitle('Figura 3. Proporción de población indígena y cobertura de vacunación por unidad subnacional',
             x=0.01, ha='left', fontsize=11)
fig.text(0.01, 0.01,
         'Color: unidades de la zona maya. Tamaño: población. Fuentes: SSA (2021); INEGI (2020); '
         'MSPAS, tablero COVID-19 (actualizado al 10-ago-2026); INE (2018).',
         fontsize=7.2)
fig.tight_layout(rect=(0, 0.04, 1, 0.94))
fig.savefig('fig/fig3_gradiente.png', dpi=200)
plt.close()

# ---- Salida de verificación
print(open('resultados.txt', encoding='utf-8').read())
print('\n=== ENTIDADES ZONA MAYA (MÉXICO) ===')
print(mx[mx.zona_maya][['ent', 'pob', 'pct_hli', 'pct_rural', 'cob1_dic21', 'd100_abr23', 'd100_total']].round(1).to_string(index=False))
print('\n=== GUATEMALA (22 DEPARTAMENTOS) ===')
print(gt.sort_values('pct_maya', ascending=False)[['depto', 'pct_maya', 'pct_rural', 'd1', 'esq', 'r3', 'd100', 'd100_con_r3']].round(1).to_string(index=False))
print(f'\nNacional MX d100 abr-2023: {100 * mx.dosis_abr23.sum() / mx.pob.sum():.2f} | cob dic-2021 ponderada: {np.average(mx.cob1_dic21, weights=mx.pob):.2f}%')
print('\n=== SERIES NACIONALES OWID (mostrando fecha real del último dato <= corte) ===')
for c in ['Mexico', 'Guatemala']:
    for d in ['2021-06-30', '2021-12-31', '2022-06-30', '2022-12-31', '2023-04-30', '2023-12-31']:
        a = o1[(o1.entity == c) & (o1.day <= d)].iloc[-1]
        b = o2[(o2.entity == c) & (o2.day <= d)].iloc[-1]
        nota = ' [dato rezagado]' if (pd.Timestamp(d) - a.day).days > 14 else ''
        print(f'{c:9s} corte={d} dato_real={a.day.date()} d1={a.iloc[3]:5.1f} esq={b.iloc[3]:5.1f}{nota}')
