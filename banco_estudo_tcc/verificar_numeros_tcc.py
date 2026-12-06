"""Recalcula, a partir dos CSV do projeto, todos os numeros estatisticos citados nas secoes 4.2 a 4.6.

Alem do OLS com erro-padrao classico (usado ate aqui), reporta erro-padrao robusto a
autocorrelacao e heterocedasticidade (Newey-West, 4 defasagens), porque o IPCA acumulado em 12 meses e as
series de renda sao fortemente autocorrelacionados e o t classico tende a superestimar a significancia.
Tambem testa a inclusao de tendencia linear. Nao requer internet.
"""
import numpy as np, pandas as pd
from math import erf, sqrt

D = pd.read_csv("tipologia_serie_completa_deflacionada.csv", encoding="utf-8-sig")
S = pd.read_csv("renda_secundaria_serie.csv", encoding="utf-8-sig")
D = D.merge(S[["ano", "trimestre", "B_renda_secundaria_nominal"]], on=["ano", "trimestre"])

# deflator: mesma regra do teste_canal_demanda.py (IPCA numero-indice, mes final do trimestre). A renda
# secundaria real e reconstruida com os fatores implicitos na renda real de B ja deflacionada:
# fator = B_renda_real / B_renda_nominal (nao disponivel) -> usa-se o arquivo gerado pelo script de demanda
try:
    X = pd.read_csv("serie_final_regressao.csv", encoding="utf-8-sig")
    D = D.merge(X[["ano", "trimestre", "sec_real"]], on=["ano", "trimestre"])
except FileNotFoundError:
    D["sec_real"] = np.nan


def ols(y, X, hac_lags=4):
    X = np.column_stack([np.ones(len(y)), X]); n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X); b = XtXi @ X.T @ y; e = y - X @ b
    se = np.sqrt(np.diag(XtXi * (e @ e / (n - k))))
    u = X * e[:, None]; S0 = u.T @ u
    for l in range(1, hac_lags + 1):
        G = u[l:].T @ u[:-l]; S0 += (1 - l / (hac_lags + 1)) * (G + G.T)
    se_h = np.sqrt(np.diag(XtXi @ S0 @ XtXi)) * np.sqrt(n / (n - k))
    r2 = 1 - e @ e / ((y - y.mean()) @ (y - y.mean()))
    return b, b / se, b / se_h, r2


def p_norm(t):  # p bilateral aproximado (normal) para o t robusto
    return 2 * (1 - 0.5 * (1 + erf(abs(t) / sqrt(2))))


if __name__ == "__main__":
    ys = ["A_pct", "B_pct", "A_renda_real", "B_renda_real"] + (["sec_real"] if D.sec_real.notna().all() else [])
    D["tend"] = np.arange(len(D)) / 4.0
    print("CORRELACOES com IPCA12 (n=40):")
    for y in ys:
        r = D[y].corr(D.ipca12); r20 = D[D.ano != 2020][y].corr(D[D.ano != 2020].ipca12)
        lags = [round(D[y].corr(D.ipca12.shift(k)), 2) for k in range(5)]
        print(f"  {y:13s} r={r:6.2f}  sem2020={r20:6.2f}  defasagens (ipca defasado 0..4 tri) = {lags}")
    print("  corr(ipca12, desocupacao) =", round(D.ipca12.corr(D.desocupacao), 2))
    print("\nOLS: coef / t classico / t Newey-West(4)  [IPCA12 e desocupacao]; modelo com tendencia na linha seguinte")
    for y in ys:
        for rot, cols in (("", ["ipca12", "desocupacao"]), ("+tend", ["ipca12", "desocupacao", "tend"])):
            d = D.dropna(subset=[y])
            b, t, th, r2 = ols(d[y].values, d[cols].values)
            print(f"  {y:13s}{rot:6s} IPCA {b[1]:9.3f} t={t[1]:6.2f} tHAC={th[1]:6.2f} | desoc {b[2]:9.3f} t={t[2]:6.2f} tHAC={th[2]:6.2f} | R2={r2:.2f}")


def perda_proporcional():
    """Perda por ponto percentual de IPCA como % da renda real media da serie (tese, secao 1.7)."""
    b = {"A_renda_real": ols(D.A_renda_real.values, D[["ipca12", "desocupacao"]].values)[0][1],
         "B_renda_real": ols(D.B_renda_real.values, D[["ipca12", "desocupacao"]].values)[0][1]}
    for k, v in b.items():
        print(f"  {k}: renda media R$ {D[k].mean():.0f} | coef. IPCA {v:.2f} | {abs(v) / D[k].mean() * 100:.2f}% por p.p.")


if __name__ == "__main__":
    print("\nPERDA PROPORCIONAL (tese 1.7):"); perda_proporcional()
