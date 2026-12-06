# -*- coding: utf-8 -*-
"""Renda nominal x inflacao para o total dos ocupados (sem separar informais e formais).
Le endiv_series.csv (ja gerado; nao baixa dados). Saidas: repasse_total.csv (regressao e defasagens)
e as figuras tcc_n1_renda.png e tcc_n4_repasse.png (apenas total dos ocupados)."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from matplotlib.ticker import FuncFormatter

HERE = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(HERE)
D = pd.read_csv(os.path.join(HERE, "endiv_series.csv"))
D["x"] = D.ano + (D.tri - 1) / 4 + 0.125

# regressao: crescimento nominal (log, 4 tri) ~ IPCA 12m + desocupacao; erro-padrao Newey-West (4 defasagens)
y = np.log(D.tot_rend_nominal).diff(4)
z = pd.concat([y.rename("y"), D[["ipca12", "desocupacao"]]], axis=1).dropna()
m = sm.OLS(z.y, sm.add_constant(z[["ipca12", "desocupacao"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
lo, hi = m.conf_int().loc["ipca12"]
lag = {k: D.nom_tot_yoy.iloc[k:].corr(D.ipca12.shift(k).iloc[k:]) for k in range(0, 9)}
out = [dict(item="coef_ipca", valor=100 * m.params["ipca12"]), dict(item="ic_lo", valor=100 * lo), dict(item="ic_hi", valor=100 * hi),
       dict(item="t", valor=m.tvalues["ipca12"]), dict(item="n", valor=int(m.nobs))]
out += [dict(item=f"lag{k}", valor=v) for k, v in lag.items()]
pd.DataFrame(out).to_csv(os.path.join(HERE, "repasse_total.csv"), index=False, encoding="utf-8-sig")
print(pd.DataFrame(out).round(3).to_string())
i = D.nom_tot_yoy.idxmin()
print("min nominal tot:", D.nom_tot_yoy[i], D.ano[i], D.tri[i], "ipca12 nesse tri:", D.ipca12[i])

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"], "font.size": 10,
                     "axes.spines.top": False, "axes.grid": True, "grid.alpha": 0.25})
AZUL, VERM = "#1f3a5f", "#b03a2e"


def virgula(fig):
    for a in fig.axes:
        a.yaxis.set_major_formatter(FuncFormatter(lambda v, pos: f"{v:g}".replace(".", ",")))


def sombra(ax):
    ax.axvspan(2020.0, 2022.0, color="#e6e6e6", zorder=0)


fig, ax = plt.subplots(figsize=(7.2, 3.6))
sombra(ax)
ax.plot(D.x, D.idx_tot, color=AZUL, lw=2.2, label="Renda real, todos os ocupados")
ax.set_ylabel("Renda real do trabalho (média de 2016 = 100)")
ax.set_ylim(90, 135)
ax2 = ax.twinx()
ax2.plot(D.x, D.ipca12, color=VERM, lw=1.8, ls="--", label="IPCA 12 meses (%, dir.)")
ax2.set_ylabel("IPCA 12 meses (%)")
ax2.set_ylim(0, 16)
ax2.spines["top"].set_visible(False)
ax2.grid(False)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, fontsize=8.5, ncol=2)
fig.tight_layout()
virgula(fig)
fig.savefig(os.path.join(RAIZ, "tcc_n1_renda.png"), dpi=200, facecolor="white")
plt.close(fig)

fig, ax = plt.subplots(figsize=(7.2, 3.6))
sombra(ax)
ax.plot(D.x, D.nom_tot_yoy, color=AZUL, lw=2.0, label="Renda nominal, todos os ocupados")
ax.plot(D.x, D.ipca12, color=VERM, lw=2.0, ls="--", label="IPCA 12 meses")
ax.set_ylabel("Variação em 12 meses (%)")
ax.legend(frameon=False, fontsize=8.5, loc="upper left")
fig.tight_layout()
virgula(fig)
fig.savefig(os.path.join(RAIZ, "tcc_n4_repasse.png"), dpi=200, facecolor="white")
plt.close(fig)
print("figuras ok")
