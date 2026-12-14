# Código e dados derivados: renda do trabalho, inflação, juros e dívidas das famílias no Brasil (2016–2025)

Código em Python e séries trimestrais derivadas que sustentam o artigo de conclusão de curso
*Renda do trabalho, inflação, juros e dívidas das famílias no Brasil (2016–2025): uma análise do
comprometimento da renda e do endividamento* (Ciências Econômicas, Centro Universitário IBMR).

O repositório reúne o que permite refazer as séries, as estatísticas e as verificações do artigo.
O texto do artigo não está aqui.

## O que há em `banco_estudo_tcc/`

| Arquivo(s) | Função |
|---|---|
| `serie_ocupados_ibge.py`, `tipologia_serie_trimestral.py`, `extrair_renda_secundaria.py` | Constroem, a partir dos microdados trimestrais da PNAD Contínua (ocupados, ponderados por V1028), as séries trimestrais de 2016 a 2025 de rendimento e de informalidade e formalidade, e o rendimento do trabalho secundário |
| `endividamento_analise.py`, `credito_familias.py`, `juros_efetivos.py` | Baixam as séries do Banco Central (SGS) e do IPCA (SIDRA) e calculam correlações (bootstrap de blocos), regressões com erro-padrão Newey-West e a verificação com a taxa média do crédito |
| `repasse_total.py`, `testes_tese_ocupados.py`, `testes_series.py` | Renda nominal contra inflação; testes com regras de decisão fixadas antes de ver os resultados; testes ADF e KPSS e robustez à pandemia |
| `medidas_ajuste.py` | R², R² ajustado e número de observações das regressões do Apêndice A e da seção 4.3 |
| `auditoria_deflator_sm.py` | Auditoria do deflator (IPCA do último mês do trimestre contra a média trimestral) |
| `verificar_numeros_tcc.py`, `_aud/` | Recalculam, de forma independente, os números citados no artigo |
| `*.csv` | Séries trimestrais e resultados derivados (agregados; não há dados individuais) |

## Dados de origem (públicos)

- **PNAD Contínua, microdados trimestrais (IBGE):** não estão neste repositório por causa do tamanho
  (cerca de 1,7 GB). Baixe os arquivos `.zip` trimestrais de 2016 a 2025 no portal do IBGE
  (Estatísticas > Sociais > Trabalho > PNAD Contínua > Microdados) e coloque-os em
  `banco_estudo_tcc/microdados/`, com os nomes esperados em `extrair_renda_secundaria.py`.
- **IPCA e tabelas SIDRA 1737, 4093 e 5436 (IBGE):** consultadas pela API do SIDRA.
- **Selic, comprometimento da renda, endividamento, crédito e taxas de juros (Banco Central do Brasil):**
  Sistema Gerenciador de Séries Temporais, séries 4189, 20541, 20579, 20624, 20627, 20630, 20716,
  29034, 29037 e 29264.

As séries do Banco Central são revisadas a cada divulgação; os valores usados no artigo são os
disponíveis na data da coleta, e uma nova coleta pode diferir um pouco.

## Como executar

Python 3.13 com `numpy`, `pandas`, `statsmodels` e `matplotlib` (`pip install -r requirements.txt`).
Os scripts leem e gravam os `.csv` na própria pasta `banco_estudo_tcc/`.

```
cd banco_estudo_tcc
python endividamento_analise.py
python testes_series.py
python verificar_numeros_tcc.py
```

Os scripts que usam os microdados só funcionam depois de baixá-los (item acima).

## Limites

As associações calculadas são estatísticas e não devem ser lidas como efeitos causais (40 observações
trimestrais); ver as seções 3 e 5 do artigo.

## Licença

MIT. Veja `LICENSE`.

