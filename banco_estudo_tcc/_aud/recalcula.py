import pandas as pd, numpy as np
import statsmodels.api as sm
D = pd.read_csv('bcb_bruto.csv', index_col=0, parse_dates=True)
M = pd.read_csv('../endiv_series.csv')   # so para desocupacao
out = []


def chk(nome, texto, calc, tol=0.06):
    ok = abs(texto - calc) <= tol
    out.append((nome, texto, round(float(calc), 3), 'OK' if ok else 'DIVERGE'))


# ---- inflacao
ipca = D.ipca_m / 100
i12 = ((1 + ipca).rolling(12).apply(np.prod, raw=True) - 1) * 100
qend = i12[i12.index.month.isin([3, 6, 9, 12])]
q = qend['2016':'2025']
chk('IPCA12 min (2T2020)', 2.1, q.min())
chk('IPCA12 max (2T2022)', 11.9, q.max())
print('min em', q.idxmin().date(), 'max em', q.idxmax().date())


def per(s, a, b):
    return ((1 + s[str(a):str(b)] / 100).prod() - 1) * 100


for nome, col, vals in [('IPCA', 'ipca_m', (64.8, 18.4, 16.4, 14.4)), ('INPC', 'inpc_m', (63.3, 17.6, 16.7, 12.9)), ('IGP-M', 'igpm_m', (92.2, 23.1, 24.2, 2.1))]:
    for lab, (a, b), v in zip(['2016-25', '2016-19', '2021-22', '2023-25'], [(2016, 2025), (2016, 2019), (2021, 2022), (2023, 2025)], vals):
        chk(f'Tab2 {nome} {lab}', v, per(D[col], a, b))
for y, v in zip(range(2016, 2026), [6.3, 3.0, 3.8, 4.3, 4.5, 10.1, 5.8, 4.6, 4.8, 4.3]):
    chk(f'IPCA fim {y}', v, i12[f'{y}-12'].iloc[0])

# ---- Tabela 6
A = D['2016':'2025'].groupby(lambda d: d.year).mean()
t6 = {'comp_total': [23.7, 22.6, 22.3, 23.6, 21.5, 23.5, 26.4, 27.2, 26.3, 27.4],
      'comp_juros': [8.6, 8.2, 7.7, 8.1, 7.1, 7.5, 8.7, 9.5, 9.2, 9.9],
      'endiv': [38.9, 37.5, 37.9, 40.5, 40.5, 45.3, 49.6, 48.4, 48.0, 49.0],
      'selic': [14.1, 10.1, 6.5, 5.9, 2.8, 4.4, 12.4, 13.2, 10.8, 14.3]}
for k, v in t6.items():
    for y, x in zip(range(2016, 2026), v):
        chk(f'Tab6 {k} {y}', x, A.loc[y, k])
Q = D['2016':'2025'].resample('QE').mean()
chk('comp min trimestral (3T2020)', 19.9, Q.comp_total.min())
print('min comp em', Q.comp_total.idxmin().date())
print('endiv: min 2018 =', D.endiv['2018'].min(), '; jan-mar 2020 =', D.endiv['2020-01':'2020-03'].values, '; 2022-2025 min/max anual:', A.loc[2022:2025, 'endiv'].min(), A.loc[2022:2025, 'endiv'].max())

# ---- credito (Tabela 5)
cred = {('pf_pib', 2016): 25.1, ('pf_pib', 2017): 25.0, ('pf_pib', 2018): 25.2, ('pf_pib', 2019): 26.4, ('pf_pib', 2020): 28.0, ('pf_pib', 2022): 30.9, ('pf_pib', 2025): 34.1,
        ('livres_pib', 2019): 14.3, ('livres_pib', 2025): 18.7, ('dirig_pib', 2019): 12.1, ('dirig_pib', 2025): 15.3}
for (k, y), x in cred.items():
    chk(f'Cred {k} {y}', x, A.loc[y, k])
idx = (1 + ipca).cumprod()
defl = idx.iloc[-1] / idx
pf_real = D.pf_total * defl
co_real = D.consig * defl
Ar = pd.DataFrame({'pf': pf_real, 'co': co_real})['2016':'2025'].groupby(lambda d: d.year).mean()
chk('pf real 2025/2019 (%)', 58, (Ar.pf[2025] / Ar.pf[2019] - 1) * 100, 1.0)
chk('consignado % da expansao real', 13, (Ar.co[2025] - Ar.co[2019]) / (Ar.pf[2025] - Ar.pf[2019]) * 100, 1.0)
share = (D.consig / D.pf_total * 100)['2016':'2025'].groupby(lambda d: d.year).mean()
chk('consig share 2019', 19.0, share[2019])
chk('consig share 2025', 16.9, share[2025])


def g(s, a, b):
    return (s[b] / s[a] - 1) * 100


print('consig 12m ate jul22 / seguintes:', round(g(co_real, '2021-07-01', '2022-07-01'), 1), round(g(co_real, '2022-07-01', '2023-07-01'), 1), '(texto 4,2 e 5,7)')
print('total idem:', round(g(pf_real, '2021-07-01', '2022-07-01'), 1), round(g(pf_real, '2022-07-01', '2023-07-01'), 1), '(texto 10,0 e 8,5)')
print('consig 12m ate fev25 / mar-dez25:', round(g(co_real, '2024-02-01', '2025-02-01'), 1), round(g(co_real, '2025-02-01', '2025-12-01'), 1), '(texto 3,0 e 2,9)')
print('total idem:', round(g(pf_real, '2024-02-01', '2025-02-01'), 1), round(g(pf_real, '2025-02-01', '2025-12-01'), 1), '(texto 7,2 e 6,4)')

# ---- correlacoes
Qd = pd.DataFrame({'comp_total': Q.comp_total, 'comp_juros': Q.comp_juros, 'endiv': Q.endiv, 'selic': Q.selic,
                   'icc': D.icc['2016':'2025'].resample('QE').mean()})
Qd['ipca12'] = qend['2016':'2025'].values
Qd['desoc'] = M['desocupacao'].values[:len(Qd)]
d4 = Qd.diff(4)


def r(a, b, df, sl=slice(None)):
    return df[a].loc[sl].corr(df[b].loc[sl])


S2125 = slice('2021', '2025')
tests = [('juros x selic niv', 0.86, r('comp_juros', 'selic', Qd)), ('juros x selic d4', 0.88, r('comp_juros', 'selic', d4)), ('juros x selic 21-25', 0.92, r('comp_juros', 'selic', Qd, S2125)),
         ('juros x ipca niv', 0.01, r('comp_juros', 'ipca12', Qd)), ('juros x ipca d4', 0.02, r('comp_juros', 'ipca12', d4)), ('juros x ipca 21-25', -0.66, r('comp_juros', 'ipca12', Qd, S2125)),
         ('total x selic niv', 0.74, r('comp_total', 'selic', Qd)), ('total x selic d4', 0.81, r('comp_total', 'selic', d4)), ('total x desoc niv', -0.91, r('comp_total', 'desoc', Qd)),
         ('total x desoc d4', -0.76, r('comp_total', 'desoc', d4)), ('selic x desoc niv', -0.71, r('selic', 'desoc', Qd)), ('selic x desoc d4', -0.74, r('selic', 'desoc', d4)),
         ('total x icc niv', 0.45, r('comp_total', 'icc', Qd)), ('total x icc d4', 0.09, r('comp_total', 'icc', d4)), ('endiv x ipca niv', 0.34, r('endiv', 'ipca12', Qd)),
         ('endiv x ipca d4', 0.70, r('endiv', 'ipca12', d4)), ('endiv x ipca 21-25', -0.02, r('endiv', 'ipca12', Qd, S2125)), ('endiv x selic d4', 0.65, r('endiv', 'selic', d4)),
         ('endiv x selic 21-25', 0.86, r('endiv', 'selic', Qd, S2125)), ('total x ipca niv', 0.19, r('comp_total', 'ipca12', Qd)), ('total x selic 21-25', 0.96, r('comp_total', 'selic', Qd, S2125))]
for n, t, cv in tests:
    chk('Corr ' + n, t, cv, 0.03)


def reg(y, df, sl=slice(None)):
    d = df.loc[sl, [y, 'selic', 'ipca12', 'desoc']].dropna()
    return sm.OLS(d[y], sm.add_constant(d[['selic', 'ipca12', 'desoc']])).fit(cov_type='HAC', cov_kwds={'maxlags': 4})


regs = [('comp_juros', 'selic', slice(None), Qd, 0.118, 12.4), ('comp_juros', 'selic', slice(None), d4, 0.142, 7.3), ('endiv', 'ipca12', slice(None), Qd, 0.801, 4.2),
        ('endiv', 'ipca12', slice(None), d4, 0.419, 6.1), ('endiv', 'ipca12', slice('2016', '2019'), Qd, 0.254, 1.6), ('endiv', 'ipca12', slice('2021', '2025'), Qd, 0.373, 4.1),
        ('comp_total', 'selic', slice(None), Qd, 0.064, 1.1), ('comp_total', 'selic', slice(None), d4, 0.245, 3.8)]
for y, col, sl, df, t, tt in regs:
    m = reg(y, df, sl)
    chk(f'Reg {y} b_{col} {sl.start}', t, m.params[col], 0.01)
    chk(f'Reg {y} t_{col} {sl.start}', tt, m.tvalues[col], 0.25)
res = pd.DataFrame(out, columns=['item', 'texto', 'recalculado', 'status'])
res.to_csv('recalculo_independente.csv', index=False, encoding='utf-8-sig')
print(res.status.value_counts())
print(res[res.status != 'OK'].to_string())
