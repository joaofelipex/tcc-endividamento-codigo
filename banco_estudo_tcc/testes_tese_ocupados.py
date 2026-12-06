# -*- coding: utf-8 -*-
"""
Testes da tese nova (opcoes A+B), usando so variaveis diretas da PNAD Continua (serie_ocupados_ibge_nominal.csv).

REGRAS DE DECISAO FIXADAS ANTES DE VER OS RESULTADOS (modelo base: y ~ IPCA12 + desocupacao, 40 trimestres,
t com erro-padrao Newey-West de 4 defasagens; "significativo" = |t HAC| > 2,0):
  T1  Renda real cai com a inflacao  -> coef. de ln(renda real) negativo e significativo (total, informais, formais).
  T2  Sensibilidade difere           -> coef. de ln(renda informal / renda formal) significativo; caso contrario, "igual".
  T3  Inflacao nao aumenta a pluriatividade -> coef. de plur_pct NAO e positivo e significativo (tambem com IPCA defasado 1 a 4 tri).
  T4  Inflacao nao aumenta as horas / subocupacao -> idem para horas medias e taxa de subocupacao.
  T5  (informacao) Inflacao e participacao informal.
Verificacoes de robustez para todos: com tendencia linear; sem 2020-2021; erro-padrao classico ao lado do HAC.
Nada aqui e ajustado depois: o relatorio apresenta o que sair, a favor ou contra.
"""
import numpy as np, pandas as pd
from verificar_numeros_tcc import ols, D as DD

S = pd.read_csv("serie_ocupados_ibge_nominal.csv", encoding="utf-8-sig")
N = pd.read_csv("tipologia_serie_completa_40tri.csv", encoding="utf-8-sig")
# deflator implicito (IPCA, reais de dez/2025), o mesmo ja usado e conferido nas series do TCC
base = DD[["ano", "trimestre", "ipca12", "desocupacao", "A_renda_real"]].merge(
    N[["ano", "trimestre", "A_renda_nominal_media"]], on=["ano", "trimestre"])
base["defl"] = base.A_renda_real / base.A_renda_nominal_media
Z = S.merge(base[["ano", "trimestre", "ipca12", "desocupacao", "defl"]], on=["ano", "trimestre"]).sort_values(["ano", "trimestre"])
assert len(Z) == 40, len(Z)
for k in ("inf", "for", "tot"):
    Z[f"{k}_rend_real"] = Z[f"{k}_rend_nominal"] * Z.defl
    Z[f"ln_{k}_rend"] = np.log(Z[f"{k}_rend_real"])
Z["ln_razao_inf_for"] = Z.ln_inf_rend - Z.ln_for_rend
Z["tend"] = np.arange(len(Z)) / 4.0
Z.to_csv("base_testes_tese_ocupados.csv", index=False)


def rodar(y, d=Z, extra=(), lag=0):
    d = d.copy()
    d["ipca"] = d.ipca12.shift(lag)
    d = d.dropna(subset=[y, "ipca"])
    b, t, th, r2 = ols(d[y].values, d[["ipca", "desocupacao", *extra]].values)
    return b[1], t[1], th[1], len(d)


def linha(rot, y, esc=1.0, **kw):
    out = []
    for nome, dd, ex in (("base", Z, ()), ("+tend", Z, ("tend",)), ("sem2020-21", Z[~Z.ano.isin([2020, 2021])], ())):
        b, t, th, n = rodar(y, dd, ex, **kw)
        out.append(dict(teste=rot, y=y, modelo=nome, coef=b * esc, t=t, t_hac=th, n=n))
    return out


rows = []
for g, nome in (("tot", "todos"), ("inf", "informais"), ("for", "formais")):
    rows += linha(f"T1 renda real ({nome}): %/p.p.", f"ln_{g}_rend", 100)
rows += linha("T2 razao renda informal/formal: %/p.p.", "ln_razao_inf_for", 100)
for g, nome in (("tot", "todos"), ("inf", "informais"), ("for", "formais")):
    for lag in range(0, 5):
        rows += linha(f"T3 pluriatividade ({nome}) IPCA defasado {lag} tri: p.p./p.p.", f"{g}_plur_pct", lag=lag)
rows += linha("T4 horas habituais (todos): horas/p.p.", "tot_horas")
rows += linha("T4 subocupacao por horas (todos): p.p./p.p.", "tot_subocup_pct")
rows += linha("T5 participacao informal (IBGE): p.p./p.p.", "inf_pct")
R = pd.DataFrame(rows); R.to_csv("testes_tese_ocupados_resultado.csv", index=False)
pd.set_option("display.width", 220, "display.max_colwidth", 70)
print(R.round(3).to_string(index=False))
