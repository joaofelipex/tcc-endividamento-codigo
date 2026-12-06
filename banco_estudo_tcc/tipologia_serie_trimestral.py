# -*- coding: utf-8 -*-
"""
Serie temporal (priorizada) da tipologia A-D do TCC.

Baixa, processa e descarta (para economizar disco) os microdados da PNAD
Continua para um conjunto priorizado de trimestres: pico inflacionario
2021-2022 completo + controles 2016, 2019, 2023 e 2025 (pre/pos-choque).

Reaproveita a logica de classificacao de banco_estudo_tcc/parser_pnad_tipologia.py.
Layout de colunas (dicionario_e_input_20221031) e estavel desde 2012; a
atualizacao de 15/08/2025 no FTP do IBGE foi so reponderacao via Censo 2022,
nao mudou posicoes de variaveis (conferido no LEIA-ME/historico do FTP).

Saida: banco_estudo_tcc/tipologia_serie_trimestral.csv (uma linha por trimestre,
populacao ponderada e renda nominal media por perfil A-D).
"""
import csv
import os
import time
import urllib.request
import zipfile
from collections import defaultdict

BASE_URL = ("https://ftp.ibge.gov.br/Trabalho_e_Rendimento/"
            "Pesquisa_Nacional_por_Amostra_de_Domicilios_continua/"
            "Trimestral/Microdados")
import os as _os
MICRO_DIR = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'microdados')
import os as _os
OUT_CSV = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'tipologia_serie_completa_40tri.csv')
import os as _os
CACHE_CSV = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'tipologia_serie_trimestral.csv')

QUARTERS = [
    (2016, 1, "PNADC_012016_20250815.zip"),
    (2016, 2, "PNADC_022016_20250815.zip"),
    (2016, 3, "PNADC_032016_20250815.zip"),
    (2016, 4, "PNADC_042016_20250815.zip"),
    (2017, 1, "PNADC_012017_20250815.zip"),
    (2017, 2, "PNADC_022017_20250815.zip"),
    (2017, 3, "PNADC_032017_20250815.zip"),
    (2017, 4, "PNADC_042017_20250815.zip"),
    (2018, 1, "PNADC_012018_20250815.zip"),
    (2018, 2, "PNADC_022018_20250815.zip"),
    (2018, 3, "PNADC_032018_20250815.zip"),
    (2018, 4, "PNADC_042018_20250815.zip"),
    (2019, 1, "PNADC_012019_20250815.zip"),
    (2019, 2, "PNADC_022019_20260324.zip"),
    (2019, 3, "PNADC_032019_20250815.zip"),
    (2019, 4, "PNADC_042019_20250815.zip"),
    (2020, 1, "PNADC_012020_20250815.zip"),
    (2020, 2, "PNADC_022020_20260324.zip"),
    (2020, 3, "PNADC_032020_20250815.zip"),
    (2020, 4, "PNADC_042020_20250815.zip"),
    (2021, 1, "PNADC_012021_20250815.zip"),
    (2021, 2, "PNADC_022021_20250815.zip"),
    (2021, 3, "PNADC_032021_20250815.zip"),
    (2021, 4, "PNADC_042021_20250815.zip"),
    (2022, 1, "PNADC_012022_20250815.zip"),
    (2022, 2, "PNADC_022022_20250815.zip"),
    (2022, 3, "PNADC_032022_20250815.zip"),
    (2022, 4, "PNADC_042022_20250815.zip"),
    (2023, 1, "PNADC_012023_20250815.zip"),
    (2023, 2, "PNADC_022023_20250815.zip"),
    (2023, 3, "PNADC_032023_20250815.zip"),
    (2023, 4, "PNADC_042023_20250815.zip"),
    (2024, 1, "PNADC_012024_20250815.zip"),
    (2024, 2, "PNADC_022024_20260324.zip"),
    (2024, 3, "PNADC_032024_20250815.zip"),
    (2024, 4, "PNADC_042024_20250815.zip"),
    (2025, 1, "PNADC_012025.zip"),
    (2025, 2, "PNADC_022025.zip"),
    (2025, 3, "PNADC_032025.zip"),
    (2025, 4, "PNADC_042025.zip"),
]

FORMAL = {"01", "03", "05", "07", "08"}
INFORMAL = {"02", "04", "06", "09", "10"}

PERFIS = ["A", "B", "C", "D", "fora_formal_unico",
          "fora_formal_sec_formal", "fora_inf_sec_formal", "indeterminado"]


def classificar_e_agregar(txt_path):
    pop = defaultdict(float)
    rend_wsum = defaultdict(float)
    rend_peso = defaultdict(float)
    n_total = 0
    with open(txt_path, "r", encoding="latin-1") as f:
        for line in f:
            if len(line) < 420:
                continue
            if line[409] != "1":          # VD4002 != ocupado
                continue
            try:
                peso = float(line[49:64])
            except ValueError:
                continue
            vd4009 = line[416:418].strip()
            sec_existe = line[253:257].strip() != ""
            v4043 = line[257:258].strip()
            v4048 = line[267:268].strip()
            v4049 = line[268:269].strip()
            v4032 = line[195:196].strip()
            try:
                rend = float(line[443:451])
                if rend <= 0 or rend >= 999999:
                    rend = None
            except ValueError:
                rend = None

            if vd4009 in INFORMAL:
                pos_princ = "informal"
            elif vd4009 in FORMAL:
                pos_princ = "formal"
            else:
                pos_princ = ""

            if sec_existe:
                if v4043 in ("1", "3"):
                    sec_formal = v4048 == "1"
                elif v4043 in ("4", "5"):
                    sec_formal = v4049 == "1"
                else:
                    sec_formal = False
                sec_informal = not sec_formal
            else:
                sec_informal = False

            if pos_princ == "informal":
                if not sec_existe:
                    perfil = "D" if v4032 == "1" else "A"
                elif sec_informal:
                    perfil = "C"
                else:
                    perfil = "fora_inf_sec_formal"
            elif pos_princ == "formal":
                if sec_existe:
                    perfil = "B" if sec_informal else "fora_formal_sec_formal"
                else:
                    perfil = "fora_formal_unico"
            else:
                perfil = "indeterminado"

            n_total += 1
            pop[perfil] += peso
            if rend is not None:
                rend_wsum[perfil] += peso * rend
                rend_peso[perfil] += peso
    return pop, rend_wsum, rend_peso, n_total


def processar_trimestre(ano, tri, nome_zip):
    zip_path = os.path.join(MICRO_DIR, nome_zip)
    txt_path = os.path.join(MICRO_DIR, f"PNADC_0{tri}{ano}.txt")

    if not os.path.exists(txt_path):
        if not os.path.exists(zip_path):
            url = f"{BASE_URL}/{ano}/{nome_zip}"
            print(f"  baixando {url} ...")
            t0 = time.time()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=180) as r, open(zip_path, "wb") as out:
                out.write(r.read())
            print(f"  download: {time.time()-t0:.0f}s")
        print("  descompactando...")
        with zipfile.ZipFile(zip_path) as zf:
            membro = next(n for n in zf.namelist() if n.upper().endswith(".TXT"))
            zf.extract(membro, MICRO_DIR)
            extraido = os.path.join(MICRO_DIR, membro)
            if extraido != txt_path:
                os.replace(extraido, txt_path)

    print("  processando...")
    t0 = time.time()
    pop, rend_wsum, rend_peso, n_total = classificar_e_agregar(txt_path)
    print(f"  {n_total:,} ocupados lidos em {time.time()-t0:.0f}s")

    # Preserva o piloto 1T2025 (ja auditado; LEIA-ME documenta como guardado
    # para auditoria), remove os demais para economizar disco.
    if (ano, tri) != (2025, 1):
        for p in (txt_path, zip_path):
            try:
                os.remove(p)
            except OSError:
                pass

    total_pop = sum(pop.values())
    row = {"ano": ano, "trimestre": tri}
    for p in PERFIS:
        row[f"{p}_milhoes"] = round(pop.get(p, 0.0) / 1e6, 3)
        row[f"{p}_pct"] = round(100 * pop.get(p, 0.0) / total_pop, 2) if total_pop else None
        row[f"{p}_renda_nominal_media"] = (
            round(rend_wsum[p] / rend_peso[p], 0) if rend_peso.get(p, 0.0) > 0 else None
        )
    row["total_ocupados_milhoes"] = round(total_pop / 1e6, 2)
    return row


def carregar_cache():
    cache = {}
    if os.path.exists(CACHE_CSV):
        with open(CACHE_CSV, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                cache[(int(r["ano"]), int(r["trimestre"]))] = r
    return cache


def main():
    cache = carregar_cache()
    rows = []
    for ano, tri, nome in QUARTERS:
        chave = (ano, tri)
        if chave in cache:
            print(f"=== {tri}T{ano} === (reaproveitado do cache)")
            rows.append(cache[chave])
            continue
        print(f"=== {tri}T{ano} ===")
        try:
            rows.append(processar_trimestre(ano, tri, nome))
        except Exception as e:
            print(f"  ERRO em {tri}T{ano}: {e}")

    if rows:
        campos = list(rows[0].keys())
        rows.sort(key=lambda r: (int(r["ano"]), int(r["trimestre"])))
        with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            w.writerows(rows)
        print(f"\nGravado: {OUT_CSV} ({len(rows)} trimestres)")


if __name__ == "__main__":
    main()
