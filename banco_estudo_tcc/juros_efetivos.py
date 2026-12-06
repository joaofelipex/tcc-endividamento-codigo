"""Robustez da associacao do comprometimento com juros: taxa media efetiva do credito as pessoas fisicas
(BCB SGS 20716, % a.a.) em vez da Selic. Usa a mesma base trimestral de endiv_series.csv.
Saidas: juros_efetivos_series.csv e juros_efetivos_resultados.csv."""
import json
import os
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd
import statsmodels.api as sm

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0"}


def sgs(code):
    rows = []
    for a, b in (("01/01/2015", "31/12/2019"), ("01/01/2020", "31/12/2025")):
        url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados?" + urllib.parse.urlencode({"formato": "json", "dataInicial": a, "dataFinal": b})
        rows += json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read().decode("utf-8"))
    d = pd.DataFrame(rows)
    d["data"] = pd.to_datetime(d["data"], format="%d/%m/%Y")
    return d.set_index("data")["valor"].astype(float)


taxa = sgs(20716)
q = taxa["2016":"2025"].resample("QE").mean()
D = pd.read_csv(os.path.join(HERE, "endiv_series.csv"))
D["taxa_ef"] = q.values[: len(D)]
D[["ano", "tri", "taxa_ef", "selic", "comp_juros", "comp_total", "ipca12", "desocupacao"]].to_csv(os.path.join(HERE, "juros_efetivos_series.csv"), index=False)


def corr(y, x, d, sl=slice(None)):
    return d[y].loc[sl].corr(d[x].loc[sl])


def reg(y, x, d, sl=slice(None)):
    z = d.loc[sl, [y, x, "ipca12", "desocupacao"]].dropna()
    m = sm.OLS(z[y], sm.add_constant(z[[x, "ipca12", "desocupacao"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    return m.params[x], m.tvalues[x]


d4 = D[["comp_juros", "taxa_ef", "selic", "ipca12", "desocupacao"]].diff(4)
D.index = pd.period_range("2016Q1", periods=len(D), freq="Q")
d4.index = D.index
S2125 = slice("2021Q1", "2025Q4")
res = []
for nome, d in (("níveis, 2016–2025", D), ("variação em 4 tri", d4), ("níveis, 2021–2025", D)):
    sl = S2125 if "2021" in nome else slice(None)
    b, t = reg("comp_juros", "taxa_ef", d, sl)
    bs, ts = reg("comp_juros", "selic", d, sl)
    res.append(dict(escala=nome, r_taxa=corr("comp_juros", "taxa_ef", d, sl), r_selic=corr("comp_juros", "selic", d, sl), r_taxa_selic=corr("taxa_ef", "selic", d, sl),
                    b_taxa=b, t_taxa=t, b_selic=bs, t_selic=ts, n=len(d.loc[sl, "comp_juros"].dropna())))
pd.DataFrame(res).to_csv(os.path.join(HERE, "juros_efetivos_resultados.csv"), index=False, encoding="utf-8-sig")
print(pd.DataFrame(res).round(3).to_string())
print("taxa efetiva media 2016/2019/2022/2025:", [round(float(D.loc[D.ano == a, "taxa_ef"].mean()), 1) for a in (2016, 2019, 2022, 2025)])
