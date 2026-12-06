# -*- coding: utf-8 -*-
"""
Nova analise do TCC (out/2026): renda real, inflacao, juros e comprometimento da renda das familias com dividas, 2016-2025.
Fontes: PNAD Continua (base_testes_tese_ocupados.csv); IPCA e INPC (IBGE/SIDRA 1737 e 1736); IGP-M (FGV, BCB SGS 189) e ICC (FGV, SGS 4393);
Ipea (inflacao por faixa de renda); Banco Central: Selic (SGS 4189), comprometimento total (SGS 29034), comprometimento com juros (SGS 29264),
endividamento (SGS 29037).
Saidas: endiv_series.csv, endiv_anual.csv, resultados_endiv.csv, inflacao_medidas.csv, validacao_renda.csv e as figuras tcc_n1..n4_*.png (na pasta do TCC).
"""
import json
import os
import urllib.request

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(HERE)
rng = np.random.default_rng(20261020)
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
    import time
    for tentativa in range(6):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read().decode("utf-8"))
        except Exception as e:
            if tentativa == 5:
                raise
            time.sleep(5 * (tentativa + 1))


def sgs(c):
    out = []
    for ini, fim in (("01/01/2015", "31/12/2019"), ("01/01/2020", "31/12/2025")):
        d = get(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{c}/dados?formato=json&dataInicial={ini}&dataFinal={fim}")
        out += [(pd.to_datetime(r["data"], dayfirst=True), float(r["valor"])) for r in d]
    s = pd.Series(dict(out)).sort_index()
    s.index = s.index.to_period("M")
    return s


def sidra_m(t, v):
    d = get(f"https://apisidra.ibge.gov.br/values/t/{t}/v/{v}/n1/all/p/201501-202512?formato=json")
    mc = next(k for k, x in d[0].items() if x == "Mês (Código)")
    return pd.Series({pd.Period(r[mc], "M"): float(r["V"]) for r in d[1:] if r["V"] not in ("...", "-")}).sort_index()


def acum12(v):
    i = (1 + v / 100).cumprod()
    return (i / i.shift(12) - 1) * 100


def acum(v, a, b):
    x = v.loc[a:b]
    return (np.prod(1 + x / 100) - 1) * 100


# ---------------------------------------------------------------- dados mensais
ipca, inpc, igpm = sidra_m(1737, 63), sidra_m(1736, 44), sgs(189)
fx = pd.read_csv(os.path.join(HERE, "inflacao_faixa_renda_mensal.csv"))
fx["mes"] = pd.PeriodIndex(fx["mes"], freq="M")
fx = fx.set_index("mes")
M = pd.DataFrame({"ipca12": acum12(ipca), "inpc12": acum12(inpc), "igpm12": acum12(igpm),
                  "selic": sgs(4189), "icc": sgs(4393), "comp_total": sgs(29034), "comp_juros": sgs(29264), "endiv": sgs(29037)})
M = M.loc["2016-01":"2025-12"]
M["ano"], M["tri"] = M.index.year, (M.index.month - 1) // 3 + 1
fim = M[M.index.month.isin([3, 6, 9, 12])][["ano", "tri", "ipca12", "inpc12", "igpm12"]]
med = M.groupby(["ano", "tri"])[["selic", "icc", "comp_total", "comp_juros", "endiv"]].mean().reset_index()
Q = fim.merge(med, on=["ano", "tri"])

B = pd.read_csv(os.path.join(HERE, "base_testes_tese_ocupados.csv")).rename(columns={"trimestre": "tri", "ipca12": "ipca12_base"})
D = B.merge(Q, on=["ano", "tri"])
assert len(D) == 40
D["comp_amort"] = D.comp_total - D.comp_juros
D["t"] = (D.ano - 2016) * 4 + D.tri
for g in ("inf", "for", "tot"):                       # indices da renda real (media de 2016 = 100)
    D[f"idx_{g}"] = 100 * D[f"{g}_rend_real"] / D.loc[D.ano == 2016, f"{g}_rend_real"].mean()
    D[f"nom_{g}_yoy"] = (D[f"{g}_rend_nominal"] / D[f"{g}_rend_nominal"].shift(4) - 1) * 100   # crescimento nominal em 4 trimestres
D.to_csv(os.path.join(HERE, "endiv_series.csv"), index=False)

# ---------------------------------------------------------------- tabela anual
A = D.groupby("ano").agg(ipca12=("ipca12", "last"), selic=("selic", "mean"), idx_tot=("idx_tot", "mean"), idx_inf=("idx_inf", "mean"),
                         idx_for=("idx_for", "mean"), renda_tot=("tot_rend_real", "mean"), renda_inf=("inf_rend_real", "mean"),
                         renda_for=("for_rend_real", "mean"), comp_total=("comp_total", "mean"), comp_juros=("comp_juros", "mean"),
                         comp_amort=("comp_amort", "mean"), endiv=("endiv", "mean"), icc=("icc", "mean"), desocup=("desocupacao", "mean")).round(2)
A.to_csv(os.path.join(HERE, "endiv_anual.csv"))
print(A.round(1).to_string())

# ---------------------------------------------------------------- inflacao por medida
rows = []
per = {"2016–2025": ("2016-01", "2025-12"), "2016–2019": ("2016-01", "2019-12"), "2021–2022": ("2021-01", "2022-12"), "2023–2025": ("2023-01", "2025-12")}
for nome, (a, b) in per.items():
    rows.append(dict(periodo=nome, IPCA=acum(ipca, a, b), INPC=acum(inpc, a, b), IGPM=acum(igpm, a, b),
                     Ipea_baixa=acum(fx["inf1"].dropna(), a, b), Ipea_alta=acum(fx["inf6"].dropna(), a, b)))
IM = pd.DataFrame(rows).round(1)
IM.to_csv(os.path.join(HERE, "inflacao_medidas.csv"), index=False)
print(IM.to_string())

# ---------------------------------------------------------------- validacao da renda real (PNAD micro x SIDRA)
try:
    d = get("https://apisidra.ibge.gov.br/values/t/5436/v/5932/n1/all/p/201601-202504/c2/6794?formato=json")
    pc = next(k for k, x in d[0].items() if x == "Trimestre (Código)")
    s = pd.Series({r[pc]: float(r["V"]) for r in d[1:] if r["V"] not in ("...", "-")})
    s.index = pd.MultiIndex.from_tuples([(int(i[:4]), int(i[4:])) for i in s.index], names=["ano", "tri"])
    V = D.set_index(["ano", "tri"])["tot_rend_real"].to_frame().join(s.rename("sidra")).dropna()
    V["idx_micro"] = 100 * V.tot_rend_real / V.tot_rend_real.iloc[0]
    V["idx_sidra"] = 100 * V.sidra / V.sidra.iloc[0]
    V["dif_idx"] = V.idx_micro - V.idx_sidra
    V.to_csv(os.path.join(HERE, "validacao_renda.csv"))
    print("VALIDACAO renda: n =", len(V), "| corr indices =", round(V.idx_micro.corr(V.idx_sidra), 4),
          "| dif. abs. max (pontos de indice) =", round(V.dif_idx.abs().max(), 2), "| razao micro/SIDRA min-max:",
          round((V.tot_rend_real / V.sidra).min(), 3), round((V.tot_rend_real / V.sidra).max(), 3))
except Exception as e:
    print("validacao renda indisponivel:", str(e)[:100])

# ---------------------------------------------------------------- correlacoes (niveis e variacao em 4 trimestres) com IC por bootstrap de blocos


def corr_ci(x, y, L=4, B=2000):
    ok = (~np.isnan(x)) & (~np.isnan(y))
    x, y = x[ok], y[ok]
    n = len(x)
    r = np.corrcoef(x, y)[0, 1]
    bs = []
    for _ in range(B):
        idx = []
        while len(idx) < n:
            s0 = rng.integers(0, n - L + 1)
            idx += list(range(s0, s0 + L))
        idx = np.array(idx[:n])
        if np.std(x[idx]) > 0 and np.std(y[idx]) > 0:
            bs.append(np.corrcoef(x[idx], y[idx])[0, 1])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return r, lo, hi, n


for c in ("comp_total", "comp_juros", "comp_amort", "endiv", "selic", "ipca12", "tot_rend_real", "desocupacao", "icc"):
    D[c + "_d4"] = D[c].diff(4)
res = []
pares = [("comp_total", "selic"), ("comp_total", "ipca12"), ("comp_total", "tot_rend_real"), ("comp_total", "desocupacao"), ("comp_total", "icc"),
         ("comp_juros", "selic"), ("comp_juros", "ipca12"), ("comp_amort", "selic"), ("endiv", "selic"), ("endiv", "ipca12")]
for a, b in pares:
    for esc, sufixo, sub in (("níveis, 2016–2025", "", D), ("variação em 4 tri", "_d4", D), ("níveis, 2021–2025", "", D[D.ano >= 2021])):
        xb = b + sufixo
        xa = a + sufixo
        r, lo, hi, n = corr_ci(sub[xa].values.astype(float), sub[xb].values.astype(float))
        res.append(dict(y=a, x=b, escala=esc, r=r, ic_lo=lo, ic_hi=hi, n=n))
# defasagem da Selic (0 a 4 trimestres) em niveis
for k in range(0, 5):
    r, lo, hi, n = corr_ci(D.comp_total.values[k:].astype(float), D.selic.values[:len(D) - k].astype(float))
    res.append(dict(y="comp_total", x=f"selic defasada {k} tri", escala="níveis, 2016–2025", r=r, ic_lo=lo, ic_hi=hi, n=n))
R = pd.DataFrame(res)
R.to_csv(os.path.join(HERE, "resultados_endiv.csv"), index=False, encoding="utf-8-sig")
pd.set_option("display.width", 200)
print(R.round(2).to_string())

# ---------------------------------------------------------------- regressoes: Selic, inflacao e desocupacao (Newey-West, 4 defasagens)
import statsmodels.api as sm


def ols_hac(y, X, df):
    return sm.OLS(df[y], sm.add_constant(df[X])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})


for c in ("comp_juros", "endiv"):
    D[c + "_d4"] = D[c].diff(4)
D["selic_d4"], D["ipca12_d4"], D["desocupacao_d4"] = D.selic.diff(4), D.ipca12.diff(4), D.desocupacao.diff(4)
rr = []
for yv in ("comp_total", "comp_juros", "comp_amort", "endiv"):
    D[yv + "_d4"] = D[yv].diff(4)
    for esc, suf, sub in (("níveis, 2016–2025", "", D), ("variação em 4 tri", "_d4", D.dropna(subset=["selic_d4"])),
                          ("níveis, 2016–2019", "", D[D.ano <= 2019]), ("níveis, 2021–2025", "", D[D.ano >= 2021]),
                          ("variação em 4 tri, 2017–2019", "_d4", D[(D.ano >= 2017) & (D.ano <= 2019)]),
                          ("variação em 4 tri, 2022–2025", "_d4", D[D.ano >= 2022])):
        X = ["selic" + suf, "ipca12" + suf, "desocupacao" + suf]
        m = ols_hac(yv + suf, X, sub)
        rr.append(dict(y=yv, escala=esc, n=int(m.nobs), b_selic=m.params[X[0]], t_selic=m.tvalues[X[0]], b_ipca=m.params[X[1]],
                       t_ipca=m.tvalues[X[1]], b_desocup=m.params[X[2]], t_desocup=m.tvalues[X[2]], R2=m.rsquared))
RR = pd.DataFrame(rr)
RR.to_csv(os.path.join(HERE, "resultados_endiv_reg.csv"), index=False, encoding="utf-8-sig")
print(RR.round(3).to_string())
print("corr Selic x desocupacao: niveis", round(D.selic.corr(D.desocupacao), 2), "| var 4 tri", round(D.selic_d4.corr(D.desocupacao_d4), 2))

# repasse nominal (da auditoria)
try:
    aud = pd.read_csv(os.path.join(HERE, "resultados_auditoria.csv"))
    print(aud[aud.bloco.str.startswith("repasse (")][["y", "coef", "ic_lo", "ic_hi", "t"]].round(2).to_string())
except Exception as e:
    print("auditoria:", e)

# ---------------------------------------------------------------- figuras
D["x"] = D.ano + (D.tri - 1) / 4 + 0.125


def sombra(ax):
    ax.axvspan(2020.0, 2022.0, color="#e6e6e6", zorder=0)


# Fig 1: renda real (indice) e IPCA 12m
fig, ax = plt.subplots(figsize=(7.2, 3.6))
sombra(ax)
ax.plot(D.x, D.idx_tot, color=AZUL, lw=2.2, label="Todos os ocupados")
ax.plot(D.x, D.idx_for, color=VERDE, lw=1.6, ls="-.", label="Formais")
ax.plot(D.x, D.idx_inf, color=CINZA, lw=1.6, ls=":", label="Informais")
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
_virgula(fig)
fig.savefig(os.path.join(RAIZ, "tcc_n1_renda.png"), dpi=200, facecolor="white")
plt.close(fig)

# Fig 2: comprometimento total e juros; endividamento
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.4))
for ax in (a1, a2):
    sombra(ax)
a1.plot(D.x, D.comp_total, color=AZUL, lw=2.2, label="Total (serviço da dívida)")
a1.plot(D.x, D.comp_juros, color=VERM, lw=1.8, ls="--", label="Só juros")
a1.set_ylabel("% da renda das famílias")
a1.set_title("Comprometimento da renda", fontsize=10)
a1.set_ylim(0, 32)
a1.legend(frameon=False, fontsize=8, loc="lower right")
a2.plot(D.x, D.endiv, color=AZUL, lw=2.2)
a2.set_ylabel("% da renda dos últimos 12 meses")
a2.set_title("Endividamento", fontsize=10)
a2.set_ylim(30, 55)
fig.tight_layout()
_virgula(fig)
fig.savefig(os.path.join(RAIZ, "tcc_n2_divida.png"), dpi=200, facecolor="white")
plt.close(fig)

# Fig 3: (a) comprometimento com juros x Selic; (b) endividamento x IPCA 12m
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.6, 3.5))
for ax in (a1, a2):
    sombra(ax)
a1.plot(D.x, D.comp_juros, color=AZUL, lw=2.2, label="Juros (% da renda, esq.)")
a1.set_ylabel("Comprometimento com juros (%)")
a1.set_ylim(6, 11)
b1 = a1.twinx()
b1.plot(D.x, D.selic, color=VERM, lw=1.8, ls="--", label="Selic (% a.a., dir.)")
b1.set_ylim(0, 16)
b1.spines["top"].set_visible(False)
b1.grid(False)
h1, l1 = a1.get_legend_handles_labels()
h2, l2 = b1.get_legend_handles_labels()
a1.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, fontsize=7.5)
a1.set_title("(a) Juros e Selic", fontsize=10)
a2.plot(D.x, D.endiv, color=AZUL, lw=2.2, label="Endividamento (%, esq.)")
a2.set_ylabel("Endividamento (% da renda de 12 meses)")
a2.set_ylim(30, 55)
b2 = a2.twinx()
b2.plot(D.x, D.ipca12, color=VERM, lw=1.8, ls="--", label="IPCA 12 meses (%, dir.)")
b2.set_ylim(0, 16)
b2.spines["top"].set_visible(False)
b2.grid(False)
h1, l1 = a2.get_legend_handles_labels()
h2, l2 = b2.get_legend_handles_labels()
a2.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, fontsize=7.5)
a2.set_title("(b) Endividamento e inflação", fontsize=10)
fig.tight_layout()
_virgula(fig)
fig.savefig(os.path.join(RAIZ, "tcc_n3_selic.png"), dpi=200, facecolor="white")
plt.close(fig)

# Fig 4: crescimento nominal da renda em 4 trimestres x IPCA 12m
fig, ax = plt.subplots(figsize=(7.2, 3.6))
sombra(ax)
ax.plot(D.x, D.nom_for_yoy, color=VERDE, lw=1.8, ls="-.", label="Renda nominal, formais")
ax.plot(D.x, D.nom_inf_yoy, color=CINZA, lw=1.8, ls=":", label="Renda nominal, informais")
ax.plot(D.x, D.ipca12, color=VERM, lw=2.0, ls="--", label="IPCA 12 meses")
ax.set_ylabel("Variação em 12 meses (%)")
ax.legend(frameon=False, fontsize=8.5, loc="upper left")
fig.tight_layout()
_virgula(fig)
fig.savefig(os.path.join(RAIZ, "tcc_n4_repasse.png"), dpi=200, facecolor="white")
plt.close(fig)
print("figuras ok")
