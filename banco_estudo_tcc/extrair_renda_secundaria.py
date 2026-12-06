# -*- coding: utf-8 -*-
"""
Extrai o rendimento habitual em dinheiro do trabalho secundario (V405012,
@0273, 8 digitos) para o perfil B (formal + secundario informal) e o perfil
C (informal multiplo), nos 40 trimestres de 2016-2025.

Isola a parcela de renda trazida especificamente pela atividade informal,
que a VD4019 (rendimento de TODOS os trabalhos, ja usada na tipologia) nao
discrimina - lacuna identificada na seção 4.1 do TCC.

Reaproveita a logica de classificacao de parser_pnad_tipologia.py /
tipologia_serie_trimestral.py. Baixa, processa e descarta cada trimestre
(exceto o piloto 1T2025, preservado).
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
OUT_CSV = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'renda_secundaria_serie.csv')

QUARTERS = [
    (2016, 1, "PNADC_012016_20250815.zip"), (2016, 2, "PNADC_022016_20250815.zip"),
    (2016, 3, "PNADC_032016_20250815.zip"), (2016, 4, "PNADC_042016_20250815.zip"),
    (2017, 1, "PNADC_012017_20250815.zip"), (2017, 2, "PNADC_022017_20250815.zip"),
    (2017, 3, "PNADC_032017_20250815.zip"), (2017, 4, "PNADC_042017_20250815.zip"),
    (2018, 1, "PNADC_012018_20250815.zip"), (2018, 2, "PNADC_022018_20250815.zip"),
    (2018, 3, "PNADC_032018_20250815.zip"), (2018, 4, "PNADC_042018_20250815.zip"),
    (2019, 1, "PNADC_012019_20250815.zip"), (2019, 2, "PNADC_022019_20260324.zip"),
    (2019, 3, "PNADC_032019_20250815.zip"), (2019, 4, "PNADC_042019_20250815.zip"),
    (2020, 1, "PNADC_012020_20250815.zip"), (2020, 2, "PNADC_022020_20260324.zip"),
    (2020, 3, "PNADC_032020_20250815.zip"), (2020, 4, "PNADC_042020_20250815.zip"),
    (2021, 1, "PNADC_012021_20250815.zip"), (2021, 2, "PNADC_022021_20250815.zip"),
    (2021, 3, "PNADC_032021_20250815.zip"), (2021, 4, "PNADC_042021_20250815.zip"),
    (2022, 1, "PNADC_012022_20250815.zip"), (2022, 2, "PNADC_022022_20250815.zip"),
    (2022, 3, "PNADC_032022_20250815.zip"), (2022, 4, "PNADC_042022_20250815.zip"),
    (2023, 1, "PNADC_012023_20250815.zip"), (2023, 2, "PNADC_022023_20250815.zip"),
    (2023, 3, "PNADC_032023_20250815.zip"), (2023, 4, "PNADC_042023_20250815.zip"),
    (2024, 1, "PNADC_012024_20250815.zip"), (2024, 2, "PNADC_022024_20260324.zip"),
    (2024, 3, "PNADC_032024_20250815.zip"), (2024, 4, "PNADC_042024_20250815.zip"),
    (2025, 1, "PNADC_012025.zip"), (2025, 2, "PNADC_022025.zip"),
    (2025, 3, "PNADC_032025.zip"), (2025, 4, "PNADC_042025.zip"),
]

FORMAL = {"01", "03", "05", "07", "08"}
INFORMAL = {"02", "04", "06", "09", "10"}


def processar(txt_path):
    pop = defaultdict(float)          # populacao por perfil (B, C)
    rend_wsum = defaultdict(float)    # soma ponderada da renda secundaria
    rend_peso = defaultdict(float)    # peso dos que declararam renda secundaria
    n_total = 0
    with open(txt_path, "r", encoding="latin-1") as f:
        for line in f:
            if len(line) < 420:
                continue
            if line[409] != "1":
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

            perfil = None
            if pos_princ == "informal" and sec_existe and sec_informal:
                perfil = "C"
            elif pos_princ == "formal" and sec_existe and sec_informal:
                perfil = "B"

            n_total += 1
            if perfil is not None:
                pop[perfil] += peso
                raw = line[272:280]
                if raw.strip() != "":
                    try:
                        v = int(raw)
                        rend_wsum[perfil] += peso * v
                        rend_peso[perfil] += peso
                    except ValueError:
                        pass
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
    pop, rend_wsum, rend_peso, n_total = processar(txt_path)
    print(f"  {n_total:,} ocupados lidos em {time.time()-t0:.0f}s")

    if (ano, tri) != (2025, 1):
        for p in (txt_path, zip_path):
            try:
                os.remove(p)
            except OSError:
                pass

    row = {"ano": ano, "trimestre": tri}
    for p in ("B", "C"):
        row[f"{p}_milhoes"] = round(pop.get(p, 0.0) / 1e6, 3)
        row[f"{p}_renda_secundaria_nominal"] = (
            round(rend_wsum[p] / rend_peso[p], 0) if rend_peso.get(p, 0.0) > 0 else None
        )
        row[f"{p}_pct_com_renda_declarada"] = (
            round(100 * rend_peso.get(p, 0.0) / pop[p], 1) if pop.get(p, 0.0) > 0 else None
        )
    return row


def main():
    rows = []
    for ano, tri, nome in QUARTERS:
        print(f"=== {tri}T{ano} ===")
        try:
            rows.append(processar_trimestre(ano, tri, nome))
        except Exception as e:
            print(f"  ERRO em {tri}T{ano}: {e}")

    if rows:
        rows.sort(key=lambda r: (r["ano"], r["trimestre"]))
        campos = list(rows[0].keys())
        with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            w.writerows(rows)
        print(f"\nGravado: {OUT_CSV} ({len(rows)} trimestres)")


if __name__ == "__main__":
    main()
