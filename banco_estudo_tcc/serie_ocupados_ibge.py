# -*- coding: utf-8 -*-
"""
Serie dos 40 trimestres (2016-2025) com variaveis DIRETAS da PNAD Continua, sem tipologia de motivacao.

Por trimestre, entre os ocupados (VD4002 = 1), ponderado por V1028:
  informalidade pelo criterio do IBGE: empregado sem carteira (VD4009 02, 04; o 06 e formal no criterio do IBGE), familiar auxiliar (10) e
  empregador/conta-propria SEM CNPJ (V4019 = 2); formais: 01, 03, 05, 06, 07 e empregador/conta-propria COM CNPJ.
  - participacao informal; renda habitual real (VD4016 principal, deflacionada) e horas (VD4031) por grupo
  - pluriatividade: ocupados com trabalho secundario (V4041 preenchido), total e por grupo
  - subocupacao por insuficiencia de horas habituais (VD4004A = 1)
Baixa, processa e descarta cada arquivo (preserva 1T2025). Retoma de onde parou (checkpoint no CSV).
Saida: serie_ocupados_ibge_nominal.csv  (a deflacao e feita em testes_tese_ocupados.py)
"""
import csv, os, sys, time, urllib.request, zipfile
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tipologia_serie_trimestral import QUARTERS, BASE_URL  # lista de arquivos e URL do FTP do IBGE

HERE = os.path.dirname(os.path.abspath(__file__))
MICRO_DIR = os.path.join(HERE, "microdados")
OUT = os.path.join(HERE, "serie_ocupados_ibge_nominal.csv")
INF_SEMPRE = {"02", "04", "10"}
FORMAL_SEMPRE = {"01", "03", "05", "06", "07"}


def processar_txt(path):
    w = defaultdict(float)          # pesos
    ws = defaultdict(float)         # soma ponderada (renda, horas)
    wr = defaultdict(float)         # peso com renda valida
    wh = defaultdict(float)         # peso com horas validas
    n = 0
    cnpj_branco = 0.0
    with open(path, encoding="latin-1") as f:
        for l in f:
            if len(l) < 480 or l[409] != "1":
                continue
            try:
                peso = float(l[49:64])
            except ValueError:
                continue
            pos = l[416:418].strip()
            cnpj = l[185:186].strip()
            if pos in INF_SEMPRE:
                g = "inf"
            elif pos in FORMAL_SEMPRE:
                g = "for"
            elif pos in ("08", "09"):
                if cnpj == "1":
                    g = "for"
                elif cnpj == "2":
                    g = "inf"
                else:
                    g = "inf"; cnpj_branco += peso
            else:
                continue
            n += 1
            plur = l[253:257].strip() != ""
            sub = l[412:413] == "1"
            try:
                rend = float(l[426:434]); rend = rend if 0 < rend < 999999 else None
            except ValueError:
                rend = None
            try:
                hrs = float(l[461:464]); hrs = hrs if 0 < hrs <= 168 else None
            except ValueError:
                hrs = None
            for k in (g, "tot"):
                w[k] += peso
                w[k + "_plur"] += peso if plur else 0.0
                w[k + "_sub"] += peso if sub else 0.0
                if rend is not None:
                    ws[k + "_rend"] += peso * rend; wr[k] += peso
                if hrs is not None:
                    ws[k + "_hrs"] += peso * hrs; wh[k] += peso
    r = {"n_ocupados": n, "ocupados_mi": round(w["tot"] / 1e6, 3), "cnpj_branco_mi": round(cnpj_branco / 1e6, 3)}
    for k in ("inf", "for", "tot"):
        r[f"{k}_mi"] = round(w[k] / 1e6, 3)
        r[f"{k}_pct"] = round(100 * w[k] / w["tot"], 3) if k != "tot" else 100.0
        r[f"{k}_rend_nominal"] = round(ws[k + "_rend"] / wr[k], 2) if wr[k] else None
        r[f"{k}_horas"] = round(ws[k + "_hrs"] / wh[k], 3) if wh[k] else None
        r[f"{k}_plur_pct"] = round(100 * w[k + "_plur"] / w[k], 3) if w[k] else None
        r[f"{k}_subocup_pct"] = round(100 * w[k + "_sub"] / w[k], 3) if w[k] else None
    return r


def baixar(ano, tri, nome):
    zp = os.path.join(MICRO_DIR, nome); tp = os.path.join(MICRO_DIR, f"PNADC_0{tri}{ano}.txt")
    if os.path.exists(tp):
        return tp, zp
    if not os.path.exists(zp):
        req = urllib.request.Request(f"{BASE_URL}/{ano}/{nome}", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=300) as r, open(zp, "wb") as o:
            while chunk := r.read(1 << 20):
                o.write(chunk)
    with zipfile.ZipFile(zp) as zf:
        m = next(x for x in zf.namelist() if x.upper().endswith(".TXT")); zf.extract(m, MICRO_DIR)
        ex = os.path.join(MICRO_DIR, m)
        if ex != tp: os.replace(ex, tp)
    return tp, zp


def main():
    feitos = {}
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT, encoding="utf-8-sig")):
            feitos[(int(r["ano"]), int(r["trimestre"]))] = r
    rows = list(feitos.values())
    for ano, tri, nome in QUARTERS:
        if (ano, tri) in feitos:
            continue
        t0 = time.time()
        for tentativa in range(3):
            try:
                tp, zp = baixar(ano, tri, nome); break
            except Exception as e:
                print(f"  falha {ano}T{tri} (tentativa {tentativa + 1}): {e}", flush=True); time.sleep(10)
        else:
            continue
        r = {"ano": ano, "trimestre": tri, **processar_txt(tp)}
        if (ano, tri) != (2025, 1):
            for q in (tp, zp):
                try: os.remove(q)
                except OSError: pass
        rows.append(r)
        rows.sort(key=lambda x: (int(x["ano"]), int(x["trimestre"])))
        with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
            wri = csv.DictWriter(f, fieldnames=list(rows[0])); wri.writeheader(); wri.writerows(rows)
        print(f"{ano}T{tri} ok {time.time() - t0:.0f}s | informal {r['inf_pct']:.1f}% | plur {r['tot_plur_pct']:.2f}%", flush=True)
    print("FIM", len(rows), "trimestres", flush=True)


if __name__ == "__main__":
    main()
