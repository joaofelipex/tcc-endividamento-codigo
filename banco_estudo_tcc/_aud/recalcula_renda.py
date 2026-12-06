import pandas as pd, numpy as np
M = pd.read_csv('../endiv_series.csv')
O = pd.read_csv('../base_testes_tese_ocupados.csv')
res = []


def chk(n, t, c, tol=0.06):
    res.append((n, t, round(float(c), 3), 'OK' if abs(t - c) <= tol else 'DIVERGE'))


M['per'] = M.ano.astype(str) + 'T' + M.tri.astype(str)
for lab, col in [('tot', 'tot_rend_real'), ('inf', 'inf_rend_real'), ('for', 'for_rend_real')]:
    base = M.loc[M.ano == 2016, col].mean()
    M['i_' + lab] = M[col] / base * 100
    a19 = M.loc[M.ano == 2019, 'i_' + lab].mean()
    sub = M[(M.ano >= 2021) & (M.ano <= 2022)]
    v = sub.loc[sub['i_' + lab].idxmin()]
    print(lab, 'vale', v.per, round(v['i_' + lab], 1), 'vs2019', round((v['i_' + lab] / a19 - 1) * 100, 1))
    # volta ao nivel 2019
    post = M[(M.ano >= 2022) | ((M.ano == 2021) & (M.tri == 4))]
    rec = post[post['i_' + lab] >= a19].iloc[0]
    print(lab, 'volta a 2019 em', rec.per)
    print(lab, '2025 vs 2016', round(M.loc[M.ano == 2025, 'i_' + lab].mean() - 100, 1), '| 2019 media', round(a19, 1))
    ann = M.groupby('ano')['i_' + lab].mean().round(1)
    print(lab, 'anual', list(ann.values))
print('pico 2020 (tot):', round(M.loc[M.ano == 2020, 'i_tot'].max(), 1))
print('desocup 2016/2025:', round(M.loc[M.ano == 2016, 'desocupacao'].mean(), 1), round(M.loc[M.ano == 2025, 'desocupacao'].mean(), 1))
print('desocup anual:', list(M.groupby('ano').desocupacao.mean().round(1).values))
print(O.columns.tolist()[:12])
oc = O.set_index(['ano', 'trimestre']).ocupados_mi
print('ocupados 1T20, 2T20, 4T21:', oc[(2020, 1)], oc[(2020, 2)], oc[(2021, 4)])
# nominal yoy
for lab in ['inf', 'for']:
    n = M['%s_rend_nominal' % lab]
    yoy = (n / n.shift(4) - 1) * 100
    M['yoy_' + lab] = yoy
    print(lab, 'yoy min 2021:', M.loc[M.ano == 2021, ['per', 'yoy_' + lab]].round(2).values.tolist())
    print(lab, 'yoy 4T2022:', round(yoy[(M.ano == 2022) & (M.tri == 4)].iloc[0], 1))
ip = M.ipca12_base
for lab in ['inf', 'for']:
    cs = []
    for k in range(0, 9):
        d = pd.concat([M['yoy_' + lab], ip.shift(k)], axis=1).dropna()
        cs.append(round(d.iloc[:, 0].corr(d.iloc[:, 1]), 2))
    print(lab, 'lags corr', cs, 'argmax', int(np.argmax(cs)))
