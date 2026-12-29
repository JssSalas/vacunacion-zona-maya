"""Análisis municipal exploratorio: Quintana Roo (11 municipios) y Chiapas (puntos oficiales).

Versión auditada y corregida (original preservado en originales/analisis_municipal_original.py):
- Crea automáticamente data/ y fig/ si no existen.
- Compara el acumulado SESA Q. Roo (19-oct-2022) tanto contra el total federal (feb-2024)
  como contra el corte federal equivalente (<= oct-2022).
- Reporta la proporción de población 18+ y la correlación de dosis por adulto vs % HLI.
- Corrige recortes y solapamiento de etiquetas en Figura 4A y el tamaño del marcador de leyenda en Figura 4B.

Fuentes:
- INEGI, Censo 2020, ITER por entidad (04, 07, 23, 31) -> data/municipios_inegi2020_peninsula_chiapas.csv
- SESA Quintana Roo, dosis aplicadas acumuladas por municipio al 19-oct-2022 (Comunicado Técnico Diario
  estatal, reproducido en https://www.mcvnoticias.com/quintana-roo-reporta-8-nuevos-casos-positivos-al-covid-19-y-una-defuncion/)
- IMSS / Secretaría de Salud de Chiapas, coberturas municipales y regionales declaradas (ver lista abajo)
"""
import os
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

os.makedirs("data", exist_ok=True)
os.makedirs("fig", exist_ok=True)

M = pd.read_csv("data/municipios_inegi2020_peninsula_chiapas.csv")
out = []

# ---------------- Quintana Roo ----------------
q = M[M.ENTIDAD == 23].copy()
dosis = {
    'Cozumel': 214012, 'Felipe Carrillo Puerto': 153926, 'Isla Mujeres': 42293,
    'Othón P. Blanco': 482342, 'Benito Juárez': 1702729, 'José María Morelos': 77982,
    'Lázaro Cárdenas': 56790, 'Solidaridad': 613755, 'Tulum': 88959, 'Bacalar': 64920,
    'Puerto Morelos': 52150,
}
q["dosis"] = q.NOM_MUN.map(dosis)
q["dosis_100"] = 100 * q.dosis / q.POBTOT
q["dosis_adulto"] = q.dosis / q.P_18YMAS
q["pct_18mas"] = 100 * q.P_18YMAS / q.POBTOT
q["zona_maya"] = q.pct_hli >= 30   # Felipe Carrillo Puerto, José María Morelos, Lázaro Cárdenas
q.to_csv("data/qroo_municipal_dosis.csv", index=False)

fed = pd.read_excel("data/mxvac.xlsx", sheet_name="DATA_SET")
mes = {
    m: i + 1
    for i, m in enumerate([
        'ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO',
        'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE',
    ])
}
fed["fecha"] = pd.to_datetime(dict(year=fed["Año"], month=fed.MES.map(mes), day=1))
fed_qroo_df = fed[fed.Ent_Inegi.str.contains("QUINTANA")]
fed_qroo_total = fed_qroo_df.DOSIS_TOTAL.sum()
fed_qroo_oct22 = fed_qroo_df[fed_qroo_df.fecha <= "2022-10-01"].DOSIS_TOTAL.sum()

out.append(f"Q.Roo: suma estatal SESA (19-oct-2022) {q.dosis.sum():,} dosis vs federal <= oct-2022 {fed_qroo_oct22:,.0f} ({100*(q.dosis.sum()/fed_qroo_oct22-1):+.2f}%)")
out.append(f"Q.Roo: suma estatal SESA (19-oct-2022) {q.dosis.sum():,} dosis vs federal total (feb-2024) {fed_qroo_total:,.0f} ({100*(q.dosis.sum()/fed_qroo_total-1):+.2f}%)")
out.append(f"Q.Roo: dosis/100 hab estatal {100*q.dosis.sum()/q.POBTOT.sum():.1f}")
for g, s in q.groupby("zona_maya"):
    out.append(
        f"  {'zona maya (HLI>=30%)' if g else 'resto'}: {', '.join(s.NOM_MUN)} -> "
        f"{100*s.dosis.sum()/s.POBTOT.sum():.1f} dosis/100; {s.dosis.sum()/s.P_18YMAS.sum():.2f} dosis por adulto; "
        f"pob 18+: {100*s.P_18YMAS.sum()/s.POBTOT.sum():.1f}%; "
        f"HLI ponderado {100*s.P3YM_HLI.sum()/s.P_3YMAS.sum():.1f}%"
    )
for v in ["pct_hli", "pct_rural", "pct_18mas"]:
    r = stats.spearmanr(q[v], q.dosis_100)
    out.append(f"  Spearman dosis/100 vs {v}: rho={r.statistic:.2f}, p={r.pvalue:.2f}")
r_ad = stats.spearmanr(q.pct_hli, q.dosis_adulto)
out.append(f"  Spearman dosis/adulto (18+) vs pct_hli: rho={r_ad.statistic:.2f}, p={r_ad.pvalue:.2f}")
sin = q[~q.NOM_MUN.isin(["Benito Juárez", "Cozumel"])]
r = stats.spearmanr(sin.pct_hli, sin.dosis_100)
out.append(f"  Sensibilidad sin Benito Juárez y Cozumel: rho HLI={r.statistic:.2f}, p={r.pvalue:.2f}")

# ---------------- Chiapas ----------------
c = M[M.ENTIDAD == 7].copy()
d2 = [
    'Aldama', 'Amatenango del Valle', 'Chalchihuitán', 'Chamula', 'Chanal', 'Chenalhó', 'Huixtán',
    'Larráinzar', 'Mitontic', 'Oxchuc', 'Las Rosas', 'Pantelhó', 'San Cristóbal de las Casas',
    'San Juan Cancuc', 'Santiago el Pinar', 'Tenejapa', 'Teopisca', 'Zinacantán',
]


def agg(df):
    return dict(
        pob=int(df.POBTOT.sum()),
        hli=100 * df.P3YM_HLI.sum() / df.P_3YMAS.sum(),
        rural=100 * (1 - df.pob_urb.sum() / df.POBTOT.sum()),
    )


est = agg(c)
dist = agg(c[c.NOM_MUN.isin(d2)])
ten = agg(c[c.NOM_MUN == "Tenejapa"])
cha = agg(c[c.NOM_MUN == "Chanal"])
oco = agg(c[c.NOM_MUN == "Ocosingo"])
puntos = pd.DataFrame([
    ["Distrito de Salud II (18 municipios, Altos)", "22-jul-2021", 24.7, 29.96, dist,
     "https://www.saludchiapas.gob.mx/noticias/post/gobiernos-federal-y-estatal-definen-estrategias-para-ampliar-cobertura-de-vacunacion-en-region-altos-tsotsil-tseltal"],
    ["Tenejapa", "17-oct-2021", 4.0, 60.0, ten,
     "https://www.gob.mx/imss/prensa/autoridades-de-chanal-y-tenejapa-ponen-el-ejemplo-se-vacunan-contra-covid-19?idiom=es"],
    ["Chanal", "17-oct-2021", 8.0, 60.0, cha,
     "https://www.gob.mx/imss/prensa/autoridades-de-chanal-y-tenejapa-ponen-el-ejemplo-se-vacunan-contra-covid-19?idiom=es"],
    ["Localidades de difícil acceso (estatal)", "30-oct-2021", 31.4, 60.0, None,
     "http://www.imss.gob.mx/prensa/archivo/202110/489"],
    ["Cabeceras municipales con macrocentros (estatal)", "30-oct-2021", 92.4, 60.0, None,
     "http://www.imss.gob.mx/prensa/archivo/202110/489"],
], columns=["unidad", "fecha", "cobertura_18mas", "cobertura_estatal_misma_fecha", "inegi", "fuente"])
puntos["pob2020"] = puntos.inegi.map(lambda x: x["pob"] if x else np.nan)
puntos["pct_hli"] = puntos.inegi.map(lambda x: round(x["hli"], 1) if x else np.nan)
puntos["pct_rural"] = puntos.inegi.map(lambda x: round(x["rural"], 1) if x else np.nan)
puntos.drop(columns="inegi").to_csv("data/chiapas_puntos_oficiales.csv", index=False)

out.append(f"Chiapas estatal: HLI {est['hli']:.1f}%, rural {est['rural']:.1f}%")
out.append(f"Distrito II: pob {dist['pob']:,} ({100*dist['pob']/est['pob']:.1f}% del estado), HLI {dist['hli']:.1f}%, rural {dist['rural']:.1f}%")
out.append(f"Tenejapa HLI {ten['hli']:.1f}% rural {ten['rural']:.1f}%; Chanal HLI {cha['hli']:.1f}% rural {cha['rural']:.1f}%; Ocosingo HLI {oco['hli']:.1f}% rural {oco['rural']:.1f}%")
out.append("77 de 124 municipios con cobertura <65% en 18+ al 29-ene-2022 (IMSS); lista no publicada")

# ---------------- Figura 4 ----------------
fig, ax = plt.subplots(1, 2, figsize=(13.6, 5.4), gridspec_kw=dict(width_ratios=[1.05, 1.15]))

a = ax[0]
col = np.where(q.zona_maya, "#b5651d", "#4a7ab5")
a.scatter(q.pct_hli, q.dosis_100, s=np.sqrt(q.POBTOT) / 3, c=col, alpha=0.82, edgecolor="k", lw=0.6)
off = {
    "Cozumel": (6, 2),
    "Othón P. Blanco": (7, 4),
    "Puerto Morelos": (7, 5),
    "Isla Mujeres": (22, 6),
    "Solidaridad": (26, -6),
    "Benito Juárez": (10, -28),
    "Tulum": (5, -13),
    "Bacalar": (6, 2),
    "Lázaro Cárdenas": (-34, 10),
    "José María Morelos": (-38, 10),
    "Felipe Carrillo Puerto": (-58, -17),
}
for _, r in q.iterrows():
    use_arrow = r.NOM_MUN in ("Benito Juárez", "Isla Mujeres", "Solidaridad", "Felipe Carrillo Puerto", "José María Morelos")
    a.annotate(
        r.NOM_MUN, (r.pct_hli, r.dosis_100), fontsize=7.6,
        xytext=off.get(r.NOM_MUN, (5, 4)), textcoords="offset points",
        arrowprops=dict(arrowstyle="-", lw=0.5, color="gray") if use_arrow else None,
    )
estatal_q = 100 * q.dosis.sum() / q.POBTOT.sum()
a.axhline(estatal_q, ls="--", c="gray", lw=1)
a.text(72, estatal_q + 1.5, f"estatal ({estatal_q:.1f})", fontsize=7.4, color="gray", ha="right")
a.set_xlim(0, 74)
a.set_ylim(148, 250)
a.grid(alpha=0.25)
a.set_xlabel("% de 3+ años que habla lengua indígena (INEGI 2020)")
a.set_ylabel("Dosis aplicadas por 100 habitantes (SESA, 19-oct-2022)")
a.set_title("A. Quintana Roo, 11 municipios (naranja: zona maya)", loc="left", fontsize=10)

b = ax[1]
p = puntos.iloc[::-1].reset_index(drop=True)
y = np.arange(len(p))
colors = ["#b5651d" if u in ("Tenejapa", "Chanal") or "Distrito" in u else "#8c8c8c" for u in p.unidad]
b.barh(y, p.cobertura_18mas, color=colors, alpha=0.85, height=0.58)
b.scatter(p.cobertura_estatal_misma_fecha, y, marker="|", s=420, c="k", lw=2.2, zorder=3)
b.set_yticks(y)
b.set_yticklabels([f"{u}\n({f})" for u, f in zip(p.unidad, p.fecha)], fontsize=7.7)
for yi, v, e in zip(y, p.cobertura_18mas, p.cobertura_estatal_misma_fecha):
    x = max(v, e) + 2 if abs(v - e) < 8 else v + 1.5
    b.text(x, yi, f"{v:.1f}%", va="center", fontsize=8)
b.set_xlim(0, 105)
b.set_ylim(-0.6, len(p) - 0.15)
b.grid(axis="x", alpha=0.25)
b.set_xlabel("% de 18+ con al menos una dosis (cifra oficial declarada)")
b.set_title("B. Chiapas, coberturas declaradas por IMSS y SSA estatal", loc="left", fontsize=10)
handle = Line2D([0], [0], marker="|", color="k", linestyle="None", markersize=11, markeredgewidth=2.0,
                label="Chiapas en la misma fecha")
b.legend(handles=[handle], fontsize=8, loc="upper right", frameon=True, framealpha=0.95)

fig.tight_layout()
fig.savefig("fig/fig4_municipal.png", dpi=200)
plt.close()

with open("resultados_municipal.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
print("\n".join(out))
