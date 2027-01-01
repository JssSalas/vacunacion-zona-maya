"""Análisis municipal exploratorio: Tabasco (17 municipios) y disponibilidad de datos municipales por entidad.

Fuentes:
- Gobierno de Tabasco, 3.er Informe de Gobierno, anexo COVID-19, p. 47: dosis aplicadas por municipio,
  13-ene a 30-sep-2021. https://informe.tabasco.gob.mx/pdf/informe_gobierno/covid_2021.pdf
- Gobierno de Tabasco, 4.º Informe, anexo COVID-19, pp. 21-22: esquemas completos, 1-oct-2021 a 30-sep-2022.
  https://informe.tabasco.gob.mx/pdf/informe_gobierno/covid_2022.pdf
- Gobierno de Tabasco, 5.º Informe, anexo COVID-19, pp. 22-23: esquemas completos, 1-oct-2022 a 30-sep-2023.
  https://informe.tabasco.gob.mx/pdf/informe_gobierno/covid_2023.pdf
- INEGI, Censo 2020, ITER entidad 27 -> data/municipios_inegi2020_tabasco.csv (rural: localidades < 2,500 hab.)

Notas:
- El informe de 2021 rotula una fila "Jalpa de Macuspana". Macuspana aparece en otra fila y Jalpa de Méndez
  falta, por lo que se interpreta como Jalpa de Méndez.
- Las dosis se registran por lugar de aplicación, no de residencia. "Al menos una dosis" se aproxima con
  primera dosis + dosis única; el denominador son las personas de 18 años y más del censo de 2020.
- Los "esquemas completos" de 2022 (975,946) no coinciden con la suma de segundas dosis y dosis únicas del mismo
  informe (916,648). El acumulado a 2023 es, por tanto, orientativo.
- Diseño ecológico y exploratorio (n = 17): las correlaciones son descriptivas.
"""
import os
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

os.makedirs("fig", exist_ok=True)
out = []

d = pd.read_csv("data/tabasco_municipal_dosis_fuente.csv")
# Comprobación contra los totales impresos en los informes
assert (d.dosis_1 + d.dosis_2 + d.dosis_unica == d.dosis_total_2021).all()
tot = dict(dosis_1=1312815, dosis_2=727727, dosis_unica=82924, dosis_total_2021=2123466,
           esquemas_2022=975946, esquemas_2023=182388)
for k, v in tot.items():
    assert d[k].sum() == v, k

m = pd.read_csv("data/municipios_inegi2020_tabasco.csv")
t = m.merge(d, on="NOM_MUN", how="outer", validate="1:1", indicator=True)
assert len(t) == 17 and (t._merge == "both").all()
t = t.drop(columns="_merge").sort_values("MUN").reset_index(drop=True)
t["dosis_100"] = 100 * t.dosis_total_2021 / t.POBTOT
t["al_menos_1_18mas"] = 100 * (t.dosis_1 + t.dosis_unica) / t.P_18YMAS
t["completo_18mas"] = 100 * (t.dosis_2 + t.dosis_unica) / t.P_18YMAS
t["completos_acum"] = t.dosis_2 + t.dosis_unica + t.esquemas_2022 + t.esquemas_2023
t["completos_acum_100"] = 100 * t.completos_acum / t.POBTOT
t["hli_10mas"] = t.pct_hli >= 10
t.to_csv("data/tabasco_municipal_resultados.csv", index=False, float_format="%.4f")

fed = pd.read_excel("data/mxvac.xlsx", sheet_name="DATA_SET")
meses = ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE"]
f21 = fed[fed.Ent_Inegi.str.contains("TABASCO") & (fed["Año"] == 2021) & fed.MES.isin(meses)].DOSIS_TOTAL.sum()
e = t.sum(numeric_only=True)
out.append(f"Tabasco: {e.dosis_total_2021:,.0f} dosis (informe estatal, 13-ene a 30-sep-2021) vs serie federal ene-sep 2021 {f21:,.0f} ({100*(e.dosis_total_2021/f21-1):+.1f}%)")
out.append(f"Estatal: {100*e.dosis_total_2021/e.POBTOT:.1f} dosis/100 hab.; al menos 1 dosis {100*(e.dosis_1+e.dosis_unica)/e.P_18YMAS:.1f}% y esquema completo {100*(e.dosis_2+e.dosis_unica)/e.P_18YMAS:.1f}% respecto a 18+; HLI {100*e.P3YM_HLI/e.P_3YMAS:.1f}%")
out.append(f"Estatal: esquemas completos acumulados a 30-sep-2023, {100*e.completos_acum/e.POBTOT:.1f} por 100 hab.")
out.append("Agrupación descriptiva (umbral de 10% HLI elegido para este análisis; ningún municipio llega a 30%):")
for g, s in t.groupby("hli_10mas"):
    x = s.sum(numeric_only=True)
    nom = ", ".join(s.NOM_MUN) if g else f"{len(s)} municipios"
    out.append(f"  {'HLI >= 10%' if g else 'HLI < 10%'} ({nom}): {100*x.dosis_total_2021/x.POBTOT:.1f} dosis/100; al menos 1 dosis {100*(x.dosis_1+x.dosis_unica)/x.P_18YMAS:.1f}% y completo {100*(x.dosis_2+x.dosis_unica)/x.P_18YMAS:.1f}% respecto a 18+; completos acum. 2023 {100*x.completos_acum/x.POBTOT:.1f}/100")
et = {"dosis_100": "dosis/100 hab. (sep-2021)", "al_menos_1_18mas": "al menos 1 dosis, % 18+ (sep-2021)",
      "completo_18mas": "esquema completo, % 18+ (sep-2021)", "completos_acum_100": "esquemas completos acum./100 hab. (sep-2023)"}
for titulo, s in [("17 municipios", t), ("sin Centro (capital)", t[t.NOM_MUN != "Centro"])]:
    out.append(f"Spearman, {titulo}:")
    for y, lab in et.items():
        r1, r2 = stats.spearmanr(s.pct_hli, s[y]), stats.spearmanr(s.pct_rural, s[y])
        out.append(f"  {lab}: % HLI rho={r1.statistic:.2f} (p={r1.pvalue:.3f}); % rural rho={r2.statistic:.2f} (p={r2.pvalue:.3f})")
out.append("Por municipio (% HLI, % rural, dosis/100, al menos 1 dosis % 18+, completo % 18+, completos acum. 2023/100):")
for _, r in t.sort_values("pct_hli", ascending=False).iterrows():
    out.append(f"  {r.NOM_MUN}: {r.pct_hli:.1f}, {r.pct_rural:.1f}, {r.dosis_100:.1f}, {r.al_menos_1_18mas:.1f}, {r.completo_18mas:.1f}, {r.completos_acum_100:.1f}")

# ---------------- Disponibilidad ----------------
disp = pd.DataFrame([
    ["Campeche", 12, 0, "Informes de gobierno de 2021, 2022 y 2023: solo totales estatales de COVID-19"],
    ["Chiapas", 124, 2, "Coberturas declaradas de Tenejapa y Chanal y una cifra agregada del Distrito de Salud II"],
    ["Quintana Roo", 11, 11, "SESA, dosis acumuladas al 19-oct-2022"],
    ["Tabasco", 17, 17, "Informes de gobierno, 2021-2023"],
    ["Yucatán", 106, 0, "Informes de gobierno 3.º (2021) y 4.º (2022): solo totales estatales de COVID-19"],
], columns=["entidad", "municipios_censo2020", "municipios_con_cifra_oficial", "detalle"])
disp.to_csv("data/disponibilidad_municipal.csv", index=False)
out.append(f"Cobertura del análisis municipal: {disp.municipios_con_cifra_oficial.sum()} de {disp.municipios_censo2020.sum()} municipios con cifra propia ({disp.municipios_con_cifra_oficial.isin([0]).sum()} entidades sin ninguna)")

# ---------------- Figura 5 ----------------
fig, ax = plt.subplots(1, 2, figsize=(13.6, 5.8))
col = np.where(t.hli_10mas, "#b5651d", "#4a7ab5")
for a, x, xl, tt in [(ax[0], "pct_hli", "% de 3+ años que habla lengua indígena (INEGI 2020)", "A. Según lengua indígena"),
                     (ax[1], "pct_rural", "% de población en localidades de menos de 2,500 hab.", "B. Según ruralidad")]:
    a.scatter(t[x], t.al_menos_1_18mas, s=np.sqrt(t.POBTOT) / 3, c=col, alpha=0.85, edgecolor="k", lw=0.6)
    a.set_xlabel(xl)
    a.set_ylabel("Primera dosis + dosis única por 100 personas de 18+")
    a.set_title(tt + " (naranja: HLI de 10% o más)", loc="left", fontsize=10)
    a.grid(alpha=0.25)
    est = 100 * (e.dosis_1 + e.dosis_unica) / e.P_18YMAS
    a.axhline(est, ls="--", c="gray", lw=1)
    a.text(0.995, est + 0.5, f"estatal ({est:.1f})", transform=a.get_yaxis_transform(), ha="right", fontsize=7.6, color="gray")
a = ax[1]
OFF = {"Tenosique": (-7, 5, "right"), "Jalpa de Méndez": (6, 7, "left"), "Centla": (0, -15, "center")}
for _, r in t.iterrows():
    dx, dy, ha = OFF.get(r.NOM_MUN, (7, 4, "left"))
    a.annotate(r.NOM_MUN, (r.pct_rural, r.al_menos_1_18mas), xytext=(dx, dy), textcoords="offset points", fontsize=7.6, ha=ha)
for _, r in t[t.pct_hli >= 3].iterrows():
    ax[0].annotate(r.NOM_MUN, (r.pct_hli, r.al_menos_1_18mas), textcoords="offset points", fontsize=7.6,
                   xytext=(7, -11) if r.NOM_MUN == "Jonuta" else (10, 6))
ax[0].set_xlim(-0.8, 25.5)
ax[1].set_xlim(10, 96)
fig.suptitle("Tabasco, 17 municipios, 13-ene a 30-sep-2021 (dosis por lugar de aplicación)", fontsize=11, x=0.01, ha="left")
fig.tight_layout()
fig.savefig("fig/fig5_tabasco.png", dpi=200)
plt.close()

with open("resultados_municipal_tabasco.txt", "w", encoding="utf-8") as fh:
    fh.write("\n".join(out) + "\n")
print("\n".join(out))
