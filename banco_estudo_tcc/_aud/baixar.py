import urllib.request, urllib.parse, json, pandas as pd, time, io, os
OUT=os.path.dirname(os.path.abspath(__file__))
def sgs(code, ini="01/01/2015", fim="31/12/2025"):
    url=f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados"
    rows=[]
    for (a,b) in [("01/01/2015","31/12/2019"),("01/01/2020","31/12/2025")]:
        for k in range(6):
            try:
                u=url+"?"+urllib.parse.urlencode({"formato":"json","dataInicial":a,"dataFinal":b})
                rows+=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60).read().decode()); break
            except Exception as e:
                err=e; time.sleep(3)
        else: raise SystemExit(f"falha {code} {err}")
    d=pd.DataFrame(rows); d["data"]=pd.to_datetime(d["data"],format="%d/%m/%Y"); d["valor"]=d["valor"].astype(float)
    return d.set_index("data")["valor"]
codes={"comp_total":29034,"comp_juros":29264,"endiv":29037,"selic":4189,"pf_pib":20624,"livres_pib":20627,"dirig_pib":20630,"pf_total":20541,"consig":20579,"ipca_m":433,"inpc_m":188,"igpm_m":189,"icc":4393}
D=pd.DataFrame({k:sgs(v) for k,v in codes.items()})
D.to_csv(os.path.join(OUT,"bcb_bruto.csv"))
print(D.shape, D.index.min(), D.index.max()); print(D.tail(3))
