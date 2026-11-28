# Consolidação das quatro características temporais — TEST

## Escopo e fontes

Campanha definitiva `energy-powersaver-20261109`, exclusivamente TEST: 60 execuções, 20 blocos completos, 20 execuções de L2, A3 e F96. Inventário: `reports/scientific_campaign_visualization_20261112/inventario_execucoes.csv`. Fontes primárias: `experiment_results/scientific-energy-powersaver-20261109/collection/<entry_id>/attempt-1/features/timeseries/{service,network}.csv`, e `raw/request_log.csv` da mesma execução. O extrato `reports/scientific_campaign_visualization_20261112/processed/signals.csv` foi conferido valor a valor contra as quatro séries primárias em todas as 86.400 observações TEST de [30,390) s (60 × 4 × 360). O script `reports/scientific_campaign_visualization_20261112/scripts/audit.py` (linhas 95–105) gera esse extrato diretamente das tabelas de características. Os manifestos dos detectores em `experiment_results/scientific-energy-powersaver-20261109/analysis/<feature>/TEST/<entry_id>/manifest.json` apontam para as mesmas tabelas, com SHA-256 do observável. `analysis/detection/scientific/data.py` (linhas 89–117) valida janela, coluna, versão, proveniência e hash antes de carregar as séries. Nenhuma série operacional de respostas 2xx foi usada.

## Definições e procedimento

Cada janela `window_index=i` cobre [i,i+1) s desde o início da execução. PRE=[30,150), ACTIVE=[150,270), POST=[270,390), 120 janelas em cada período. `request_starts` conta tentativas HTTP pelo instante de início, em requisições/s. `ingress_packet_count` conta registros TCP ingressantes da captura no sentido fonte→serviço, incluindo pacotes sem payload e retransmissões observadas, em pacotes/s. `ingress_tcp_payload_length_sum_bytes` soma o campo `packet_length` do resumo TCP ingressante, em bytes/s; não mede bytes de quadro Ethernet, bytes HTTP únicos nem tráfego de resposta. Essas três características são somadas dentro da fase e divididas por 120 s em cada execução. Zeros das contagens são observações da série oficial, sem inferir ausência física de tráfego.

`mean_duration_ms` é a média por segundo de `duration_ms` das tentativas com encerramento registrado naquele segundo, sem restringir status HTTP. Para cada execução e fase, o estimador da tabela é a média de **todas as durações observadas com término na fase**: soma das durações dividida pelo número de tentativas concluídas. É equivalente à média das `mean_duration_ms` por segundo ponderada por `request_completions`, conferida com `raw/request_log.csv` e com as séries oficiais. Assim, cada tentativa concluída tem peso igual; segundos com mais conclusões têm maior peso. A coluna `time_mean_of_valid_windows_ms` no CSV por execução registra, para comparação, a média aritmética das médias por segundo disponíveis: nesse estimador cada janela válida tem peso igual, independentemente do número de conclusões. Ela não é o estimador da tabela. A diferença é especialmente material no POST de F96 (287,18 versus 188,72 ms, médias entre execuções) e de A3 (677,59 versus 656,28 ms). `mean_duration_ms` é uma característica dos detectores e não é RTT de TCP.

O valor ausente da duração significa nenhum encerramento observado na janela. Janelas ausentes são excluídas apenas da média temporal auxiliar; não recebem zero. Tentativas sem encerramento não entram na duração nem em `request_completions`. Todas as 120 janelas de cada fase são válidas nas 60 execuções para as quatro características; em cada combinação há 20 médias válidas. A execução é a unidade de análise: a tabela resume a média das 20 estimativas por execução e o desvio-padrão **amostral** entre elas (`ddof=1`), sem reunir tentativas de execuções distintas em uma única média global.

## Proposta de tabela compacta para a Seção 5.2

Valores: média ± desvio-padrão amostral entre execuções; `n=20` por célula. Valores arredondados apenas para apresentação; os CSVs mantêm maior precisão.

| Cenário | Período | HTTP (req/s) | TCP ingressante (pacotes/s) | Payload TCP ingressante (bytes/s) | Duração HTTP (ms) |
|:--|:--|--:|--:|--:|--:|
| L2 | PRE | 15.91 ± 0.42 | 47.75 ± 1.26 | 4 820.23 ± 126.52 | 44.07 ± 0.41 |
| L2 | ACTIVE | 15.80 ± 0.39 | 47.39 ± 1.18 | 4 786.52 ± 119.01 | 43.29 ± 0.78 |
| L2 | POST | 15.88 ± 0.36 | 47.64 ± 1.09 | 4 810.63 ± 109.70 | 43.52 ± 0.61 |
| A3 | PRE | 15.91 ± 0.42 | 47.77 ± 1.26 | 4 821.61 ± 126.93 | 44.32 ± 0.58 |
| A3 | ACTIVE | 23.81 ± 0.44 | 109.72 ± 2.80 | 7 861.05 ± 146.76 | 1 908.32 ± 58.22 |
| A3 | POST | 15.88 ± 0.36 | 61.48 ± 2.35 | 4 812.52 ± 110.42 | 677.59 ± 105.01 |
| F96 | PRE | 15.91 ± 0.42 | 47.77 ± 1.26 | 4 821.23 ± 127.82 | 44.33 ± 0.53 |
| F96 | ACTIVE | 66.19 ± 0.56 | 277.51 ± 10.52 | 23 885.43 ± 192.36 | 1 801.16 ± 41.41 |
| F96 | POST | 15.89 ± 0.36 | 52.91 ± 1.20 | 4 814.77 ± 110.18 | 287.18 ± 40.82 |

## Verificação do timeout

Nos arquivos de configuração TEST (`experiments/protocols/energy-powersaver-20261109/configs/ps_direct80_*_{L2,A3,F96}.json`), `request_timeout_seconds=2.0` tanto para tráfego legítimo como para ataque. `simulator/normal_traffic.py` (linhas 73–99) e `simulator/traffic_injectorV0.py` (linhas 75–103) passam esse valor a `requests.Session.get`, capturam `RequestException` e chamam `RequestLogger.finish` também no bloco `finally`. O relógio amostrado é monotônico (`simulator/ground_truth.py`, linhas 19–25). `simulator/request_logger.py` (linhas 79–91) grava o tipo da exceção em `error_type`, classifica erro de transporte em `outcome=transport_error` e calcula `duration_ms=(end_elapsed_seconds-elapsed_seconds)×1000` usando os instantes observados. Não atribui artificialmente 2000 ms. Os registros com `Timeout` em `error_type` nas 60 execuções tiveram durações observadas de 2001,70 a 2023,83 ms em A3 e de 2002,20 a 2045,28 ms em F96; houve 63.203 e 100.689 registros, respectivamente, e nenhum em L2. O timeout de 2 s é parâmetro de espera da chamada HTTP, não um valor substituto da duração medida. `experiments/extract_features.py` (linhas 241–266) inclui toda tentativa com término conhecido na média do segundo de conclusão, inclusive falhas por timeout. `RequestLogger.finalize` (linhas 110–118) marca pendentes como `incomplete` sem fabricar tempo final; a extração as exclui da duração (linhas 244–245). Foram encontradas zero tentativas incompletas nos logs das 60 execuções TEST.

**Redação objetiva sugerida:** “As chamadas HTTP usaram timeout configurado de 2 s. Quando uma chamada terminou por timeout, o log registrou o tipo da exceção e a duração observada entre início e encerramento, medida em relógio monotônico; não foi atribuído um valor fixo de 2.000 ms. Essas tentativas compõem a média da duração HTTP no segundo do encerramento. Tentativas sem encerramento registrado permanecem sem duração e são excluídas dessa média.”

## Limitações de interpretação

As médias de duração descrevem tentativas concluídas na fase, inclusive falhas; o conjunto de tentativas pode ter começado na fase anterior. O timeout configurado não implica corte exato em 2.000 ms, pois o encerramento observado inclui a latência de processamento da exceção. As contagens de pacotes e bytes refletem os registros capturados e sua semântica instrumental. PRE, ACTIVE e POST são intervalos de análise definidos pelo protocolo; as diferenças descritivas não estabelecem causalidade nem superioridade de mecanismo. Não foram executadas novas campanhas, recalibrações ou alterações nos resultados oficiais.
