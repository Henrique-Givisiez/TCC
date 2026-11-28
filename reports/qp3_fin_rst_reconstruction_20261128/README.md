# FIN/RST sem carga útil — procedimento reconstruído

O comando ou script que produziu `qp3_fin_rst_por_execucao.csv` não foi localizado
nos scripts e documentos do repositório. Este procedimento foi **reconstruído**
a partir do CSV de referência, das capturas existentes, do inventário TEST e dos
períodos definidos em `tex/5_Resultados.tex` no ZIP da monografia.

## Comando e dependências

Executar da raiz do repositório:

```bash
python3 -B reports/qp3_fin_rst_reconstruction_20261128/reconstruct.py
```

Dependências: Python 3 (somente biblioteca padrão) e `tshark` no `PATH`.
Conferido com Python 3.12.3 e TShark 4.2.2. O script não executa a campanha,
não usa rede e não modifica as capturas nem o CSV de referência.

## Entradas e regra

- `reports/scientific_campaign_visualization_20261112/inventario_execucoes.csv`:
  seleciona exatamente as 60 execuções `TEST` concluídas (20 L2, 20 A3, 20 F96).
- Para cada execução, lê uma única captura
  `experiment_results/scientific-energy-powersaver-20261109/collection/<entry_id>/attempt-1/raw/source_artifacts/traffic_capture.pcap`.
  A cópia em `dataset/raw/traffic/` não é lida nem somada.
- `raw/run_status.json` da mesma execução fornece
  `experiment_start_timestamp` e o IP da vítima no filtro de captura registrado.
- Conta segmentos TCP destinados ao IP da vítima e à porta 80, por instante
  `frame.time_epoch - experiment_start_timestamp`, nos intervalos semiabertos
  Anterior `[30,150)`, Emissão `[150,270)` e Posterior `[270,390)` segundos.
  `tcp_ingressante` conta cada segmento capturado nessa direção uma vez.
  `fin_ou_rst_sem_payload` conta cada segmento com `tcp.len == 0` e FIN **ou**
  RST ativo uma vez, inclusive se ambas as flags estiverem ativas.

## Saída e conferência

O script grava `qp3_fin_rst_por_execucao_reconstruido.csv` nesta pasta, em
separado do original na raiz. Antes de gravar, compara as 180 chaves
execução × cenário × período e ambos os campos de contagem com o original;
uma divergência interrompe a execução. A média por cenário é calculada a
partir de `(FIN_RST_Emissão - FIN_RST_Anterior) / 120` em cada uma das 20
execuções, seguida da média aritmética das 20 taxas.

Resultado observado: **180/180 linhas idênticas**, inclusive a ordem e os
bytes do CSV. SHA-256 de ambos os CSVs:
`3b46602735ea7ab06b3654968ab76618d513c2539005b2f5945fc880877fd448`.

| Cenário | Diferença média (segmentos/s) | Valor da monografia |
|---|---:|---:|
| L2, legítimo | 0,000 | 0,000 |
| A3, assimetria | 38,363 | 38,363 |
| F96, inundação HTTP | 78,103 | 78,103 |

Não houve divergência nos 180 registros. A leitura das flags exige as PCAP:
`raw/traffic_capture.csv` não contém flags TCP e não substitui essa entrada.
