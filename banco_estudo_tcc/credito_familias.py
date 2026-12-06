# -*- coding: utf-8 -*-
"""
Expansao do credito as familias (2016-2025), Banco Central (SGS): saldo da carteira de credito a pessoas fisicas em relacao ao PIB
(20624 total, 20627 recursos livres, 20630 recursos direcionados), saldo do credito pessoal consignado total (20579) e saldo total de
credito a pessoas fisicas em R$ milhoes (20541). Saldos em R$ deflacionados pelo IPCA (SIDRA 1737).
Marcos de consignado (textos oficiais no Planalto): Lei 14.431/2022 (ago/2022) e MP 1.292/2025 (mar/2025). O Desenrola (Lei 14.690/2023) nao e consignado e nao e marcado.
Saidas: credito_series.csv, credito_anual.csv, tcc_n5_credito.png (pasta do TCC).
"""
import json
import os
import time
import urllib.request

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(HERE)
UA = {"User-Agent": "Mozilla/5.0"}
from matplotlib.ticker import FuncFormatter


def _virgula(fig):
    """Eixo y com virgula decimal (padrao do texto)."""
    for ax_ in fig.axes:
        ax_.yaxis.set_major_formatter(FuncFormatter(lambda v, pos: f"{v:g}".replace(".", ",")))


plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"], "font.size": 10,
                     "axes.spines.top": False, "axes.grid": True, "grid.alpha": 0.25})
AZUL, VERM, VERDE, CINZA = "#1f3a5f", "#b03a2e", "#3d6b4f", "#777777"


def get(url):
    for k in range(6):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read().decode("utf-8"))
        except Exception:
            if k == 5:
                raise
            time.sleep(5 * (k + 1))


def sgs(c):
    out = []
    for ini, fim in (("01/01/2015", "31/12/2019"), ("01/01/2020", "31/12/2025")):
        d = get(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{c}/dados?formato=json&dataInicial={ini}&dataFinal={fim}")
        out += [(pd.to_datetime(r["data"], dayfirst=True), float(r["valor"])) for r in d]
    s = pd.Series(dict(out)).sort_index()
    s.index = s.index.to_period("M")
    return s


d = get("https://apisidra.ibge.gov.br/values/t/1737/v/63/n1/all/p/201501-202512?formato=json")
mc = next(k for k, v in d[0].items() if v == "Mês (Código)")
ipca = pd.Series({pd.Period(r[mc], "M"): float(r["V"]) for r in d[1:]}).sort_index()
idx = (1 + ipca / 100).cumprod()
defl = idx.loc[pd.Period("2025-12", "M")] / idx

M = pd.DataFrame({"pf_pib": sgs(20624), "livres_pib": sgs(20627), "dirig_pib": sgs(20630), "consig": sgs(20579), "pf_total": sgs(20541)})
M = M.loc["2016-01":"2025-12"]
M["consig_real"] = M.consig * defl.loc[M.index]
M["pf_real"] = M.pf_total * defl.loc[M.index]
M["consig_part"] = 100 * M.consig / M.pf_total
M.to_csv(os.path.join(HERE, "credito_series.csv"))
M["ano"] = M.index.year
A = M.groupby("ano").agg(pf_pib=("pf_pib", "mean"), livres_pib=("livres_pib", "mean"), dirig_pib=("dirig_pib", "mean"),
                         consig_real=("consig_real", "mean"), pf_real=("pf_real", "mean"), consig_part=("consig_part", "mean"))
A["consig_idx19"] = 100 * A.consig_real / A.loc[2019, "consig_real"]
A["pf_idx19"] = 100 * A.pf_real / A.loc[2019, "pf_real"]
A.round(2).to_csv(os.path.join(HERE, "credito_anual.csv"))
pd.set_option("display.width", 200)
print(A.round(1).to_string())

# figura: (a) credito as familias / PIB; (b) consignado real (2019 = 100); marcos de politica
x = M.index.year + (M.index.month - 1) / 12
marcos = [(2022 + 7 / 12, "Lei 14.431\n(ago/2022)"), (2025 + 2 / 12, "MP 1.292\n(mar/2025)")]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.6, 3.6))
a1.plot(x, M.pf_pib, color=AZUL, lw=2.2, label="Total")
a1.plot(x, M.livres_pib, color=VERM, lw=1.6, ls="--", label="Recursos livres")
a1.plot(x, M.dirig_pib, color=VERDE, lw=1.6, ls="-.", label="Recursos direcionados")
a1.axvspan(2020.0, 2022.0, color="#e6e6e6", zorder=0)
a1.set_ylabel("% do PIB")
a1.set_title("(a) Crédito às famílias", fontsize=10)
a1.set_ylim(8, 38)
a1.legend(frameon=False, fontsize=7.5, loc="upper left")
ci = 100 * M.consig_real / A.loc[2019, "consig_real"]
a2.plot(x, ci, color=AZUL, lw=2.2)
a2.axvspan(2020.0, 2022.0, color="#e6e6e6", zorder=0)
a2.set_ylabel("Saldo real (média de 2019 = 100)")
a2.set_title("(b) Consignado (saldo real)", fontsize=10)
ylo, yhi = a2.get_ylim()
for k, (xm, txt) in enumerate(marcos):
    a2.axvline(xm, color=VERM, lw=1.0, ls=":")
    a2.text(xm + 0.10, ylo + (yhi - ylo) * (0.12 + 0.10 * (len(marcos) - 1 - k)), txt.replace(chr(10), " "), rotation=0, ha="left", va="center", fontsize=6.5, color=VERM)
fig.tight_layout()
_virgula(fig)
fig.savefig(os.path.join(RAIZ, "tcc_n5_credito.png"), dpi=200, facecolor="white")
plt.close(fig)
print("figura ok")
