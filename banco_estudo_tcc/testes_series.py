"""Testes de estacionariedade (ADF e KPSS) e robustez a pandemia das associacoes principais.
Base: endiv_series.csv (trimestral, 2016-2025). Saidas: testes_estacionariedade.csv e robustez_pandemia.csv."""
import os
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller, kpss

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
D = pd.read_csv(os.path.join(HERE, "endiv_series.csv"))
D.index = pd.period_range("2016Q1", periods=len(D), freq="Q")
D = D.rename(columns={"desocupacao": "desoc"})
NOMES = {"comp_total": "Comprometimento total", "comp_juros": "Comprometimento com juros", "endiv": "Endividamento", "selic": "Selic", "ipca12": "IPCA em 12 meses", "desoc": "Desocupação"}

# ---------------------------------------------------------------- estacionariedade
linhas = []
for c, nome in NOMES.items():
    for escala, x in (("nível", D[c]), ("variação em 4 trimestres", D[c].diff(4))):
        x = x.dropna()
        adf_p = adfuller(x, regression="c", autolag="AIC")[1]
        kp_stat, kp_p, _, _ = kpss(x, regression="c", nlags="auto")
        linhas.append(dict(serie=nome, escala=escala, n=len(x), adf_p=adf_p, kpss_stat=kp_stat, kpss_p=kp_p))
pd.DataFrame(linhas).to_csv(os.path.join(HERE, "testes_estacionariedade.csv"), index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- robustez: dummy da pandemia
D["pand_n"] = ((D.index >= pd.Period("2020Q2")) & (D.index <= pd.Period("2021Q4"))).astype(int)
D["pand_d"] = ((D.index >= pd.Period("2020Q2")) & (D.index <= pd.Period("2022Q3"))).astype(int)
d4 = D[["comp_total", "comp_juros", "endiv", "selic", "ipca12", "desoc"]].diff(4)
d4["pand"] = D["pand_d"]
D["pand"] = D["pand_n"]


def reg(y, x, df):
    z = df[[y, "selic", "ipca12", "desoc", "pand"]].dropna()
    m = sm.OLS(z[y], sm.add_constant(z[["selic", "ipca12", "desoc", "pand"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    return m.params[x], m.tvalues[x]


res = []
for rot, y, x in (("Juros: coeficiente da Selic", "comp_juros", "selic"), ("Endividamento: coeficiente do IPCA", "endiv", "ipca12"), ("Total: coeficiente da Selic", "comp_total", "selic")):
    for escala, df in (("níveis", D), ("variação em 4 trimestres", d4)):
        b, t = reg(y, x, df)
        res.append(dict(relacao=rot, escala=escala, coef=b, t=t))
pd.DataFrame(res).to_csv(os.path.join(HERE, "robustez_pandemia.csv"), index=False, encoding="utf-8-sig")
print(pd.DataFrame(linhas).round(3).to_string())
print(pd.DataFrame(res).round(3).to_string())
