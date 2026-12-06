# -*- coding: utf-8 -*-
"""
Auditoria (out/2026) de dois pontos do argumento:
 (1) REPASSE: crescimento nominal anual da renda (log) ~ IPCA 12m + desocupacao  -> a renda nominal acompanha os precos?
 (2) SALARIO MINIMO COMO "CANAL": a queda do coeficiente ao controlar pelo SM REAL e artefato do deflator comum?
     Compara controles: SM real (como no texto antigo), SM nominal, e so o nivel de precos (ln P).
Saida: resultados_auditoria.csv
"""
import os
import numpy as np
import pandas as pd
import statsmodels.api as sm

HERE = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(HERE, "base_testes_tese_ocupados.csv"))
mw = pd.read_csv(os.path.join(HERE, "bcb_sgs_1619.csv"))
mw["data"] = pd.to_datetime(mw.data, dayfirst=True)
mw = mw[mw.data.dt.month.isin([3, 6, 9, 12])].assign(ano=lambda x: x.data.dt.year, trimestre=lambda x: x.data.dt.month // 3)
d = d.merge(mw[["ano", "trimestre", "valor"]].rename(columns={"valor": "sm_nom"}), on=["ano", "trimestre"])
d["ln_P"] = np.log(d.defl)                        # defl = fator para reais de dez/2025 (inverso do nivel de precos)
d["ln_sm_real"] = np.log(d.sm_nom * d.defl)
d["ln_sm_nom"] = np.log(d.sm_nom)
d["ln_inf_nom"] = np.log(d.inf_rend_nominal)
d["ln_for_nom"] = np.log(d.for_rend_nominal)
d["g_inf_nom"] = d.ln_inf_nom.diff(4)
d["g_for_nom"] = d.ln_for_nom.diff(4)
d["g_sm_nom"] = d.ln_sm_nom.diff(4)
out = []


def hac(y, X, df, L):
    return sm.OLS(df[y], sm.add_constant(df[X])).fit(cov_type="HAC", cov_kwds={"maxlags": L})


def add(bloco, y, x, m, k, esc=1.0, extra=""):
    lo, hi = m.conf_int().loc[k]
    out.append(dict(bloco=bloco, y=y, x=k, coef=esc * m.params[k], ic_lo=esc * lo, ic_hi=esc * hi, t=m.tvalues[k], n=int(m.nobs), obs=extra))


dd = d.dropna(subset=["g_inf_nom", "g_sm_nom"])
for y, nome in (("g_inf_nom", "informais"), ("g_for_nom", "formais")):
    m = hac(y, ["ipca12", "desocupacao"], dd, 4)
    add("repasse (cresc. nominal anual, p.p. por p.p. de IPCA)", nome, "ipca12", m, "ipca12", 100)
    m = hac(y, ["ipca12", "desocupacao", "g_sm_nom"], dd, 4)
    add("repasse + cresc. do SM nominal", nome, "ipca12", m, "ipca12", 100)
    add("repasse + cresc. do SM nominal", nome, "g_sm_nom (elasticidade)", m, "g_sm_nom", 1)
for ctrl, nome in ((None, "sem controle"), ("ln_sm_real", "SM real"), ("ln_sm_nom", "SM nominal"), ("ln_P", "so ln(nivel de precos)")):
    X = ["ipca12", "desocupacao"] + ([ctrl] if ctrl else [])
    m = hac("ln_inf_rend", X, d, 8)
    add("renda real dos informais (x100)", f"controle: {nome}", "ipca12", m, "ipca12", 100)
out.append(dict(bloco="correlacoes", y="ln renda real inf x ln SM real", x="", coef=d.ln_inf_rend.corr(d.ln_sm_real)))
out.append(dict(bloco="correlacoes", y="ln renda nominal inf x ln SM nominal", x="", coef=d.ln_inf_nom.corr(d.ln_sm_nom)))
out.append(dict(bloco="correlacoes", y="ln nivel de precos x ln SM real", x="", coef=np.corrcoef(d.ln_P, d.ln_sm_real)[0, 1]))
R = pd.DataFrame(out)
R.to_csv(os.path.join(HERE, "resultados_auditoria.csv"), index=False, encoding="utf-8-sig")
pd.set_option("display.width", 200, "display.max_colwidth", 55)
print(R.round(3).to_string())
