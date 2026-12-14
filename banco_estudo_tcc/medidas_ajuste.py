# -*- coding: utf-8 -*-
"""Medidas de ajuste (R², R² ajustado e número de observações) das regressões do Apêndice A.
Lê os .csv já gerados nesta pasta; não baixa dados. As regressões da Tabela A2 têm R² e n em
resultados_endiv_reg.csv; aqui se calculam o R² ajustado e as medidas das Tabelas A3 e A5 e da seção 4.3."""
import os

import numpy as np
import pandas as pd
import statsmodels.api as sm

HERE = os.path.dirname(os.path.abspath(__file__))


def ler(nome):
    return pd.read_csv(os.path.join(HERE, nome), encoding="utf-8-sig")


def ajuste(z, y, x):
    z = z[[y] + x].dropna()
    m = sm.OLS(z[y], sm.add_constant(z[x])).fit()
    return f"n={int(m.nobs)}  R2={m.rsquared:.3f}  R2aj={m.rsquared_adj:.3f}"


print("Tabela A2")
for r in ler("resultados_endiv_reg.csv").itertuples():
    print(f"  {r.y:11s} {r.escala:30s} n={r.n}  R2={r.R2:.3f}  R2aj={1 - (1 - r.R2) * (r.n - 1) / (r.n - 4):.3f}")

print("Tabela A3 (taxa média do crédito)")
Q = ler("juros_efetivos_series.csv")
cols = ["comp_juros", "taxa_ef", "ipca12", "desocupacao"]
for nome, z in (("níveis, 2016–2025", Q), ("variação em 4 tri", Q[cols].diff(4)), ("níveis, 2021–2025", Q[Q.ano >= 2021])):
    print(f"  {nome:30s}", ajuste(z, "comp_juros", ["taxa_ef", "ipca12", "desocupacao"]))

print("Tabela A5 (variável binária da pandemia)")
D = ler("endiv_series.csv")
k = D.ano * 10 + D.tri
cols = ["comp_total", "comp_juros", "endiv", "selic", "ipca12", "desocupacao"]
for escala, fim in (("níveis", 20214), ("variação em 4 trimestres", 20223)):
    z = D[cols].copy() if escala == "níveis" else D[cols].diff(4)
    z["pand"] = ((k >= 20202) & (k <= fim)).astype(int)
    for y in ("comp_juros", "endiv", "comp_total"):
        print(f"  {y:11s} {escala:26s}", ajuste(z, y, ["selic", "ipca12", "desocupacao", "pand"]))

print("Seção 4.3 (crescimento nominal da renda)")
z = D[["ipca12", "desocupacao"]].copy()
z["y"] = np.log(D.tot_rend_nominal).diff(4)
print("  ", ajuste(z, "y", ["ipca12", "desocupacao"]))
