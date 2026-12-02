# Caracterização Experimental de Ataques HTTP por Assimetria Computacional e Inundação: Impacto Operacional e Observabilidade

**Autor:** Henrique Givisiez dos Santos

**Orientador:** Prof. Dr. Jacir Luiz Bordim

**Instituição:** Universidade de Brasília (UnB) — Engenharia de Computação

**Trabalho de Conclusão de Curso**

Este repositório reúne o simulador, a aplicação HTTP, os detectores estatísticos
e os artefatos experimentais que sustentam a monografia. O objetivo é caracterizar
o impacto operacional de ataques por assimetria computacional e inundação HTTP,
observando atendimento legítimo, recursos, filas e sinais disponíveis à detecção.

A campanha definitiva `energy-powersaver-20261109` contém **80 execuções**:
4 BASELINE, 8 CAL_A, 8 CAL_B e **60 TEST**. BASELINE ajusta os modelos; CAL_A
calibra limiares; CAL_B verifica elegibilidade. A avaliação usa somente TEST,
em **20 blocos pareados**, cada um com L2 (legítimo), A3 (assimetria) e F96
(inundação). São 20 execuções por cenário, com uma vítima e dois workers.
A emissão ofensiva ocorre em `[150,270)` s; a análise temporal cobre `[30,390)` s.
As fontes desta contagem são o [plano da campanha](experiments/protocols/energy-powersaver-20261109/plan.json)
e o [inventário das execuções concluídas](reports/scientific_campaign_visualization_20261112/inventario_execucoes.csv).
Pilotos e ensaios de preparação não integram essas 80 execuções.

O tráfego legítimo nominal é de 16 RPS em `/medium`. A3 acrescenta 8 RPS em
`/expensive`; F96 acrescenta 64 RPS em `/medium`, com orçamento de concorrência
96 (o nome F96 não significa 96 RPS). Os detectores observam inícios HTTP,
pacotes TCP ingressantes, bytes de payload TCP e duração média HTTP; CPU é
um indicador operacional, não uma característica da matriz final de detecção.

Na fase de emissão, o sucesso HTTP 2xx legítimo médio foi **100% em L2,
9,24% em A3 e 35,06% em F96**; os timeouts foram 0%, 90,76% e 64,94%.
A CPU média da vítima, por snapshots nativos, foi 51,23%, 212,03% e 235,66%
(100% corresponde aproximadamente a um processador lógico). Esses valores vêm da
[T5.2-A em CSV](reports/capitulo5_figuras/consolidacao_final/tables/t52a_indicadores_operacionais.csv):
indicador por execução, resumido por média e desvio-padrão amostral entre 20 execuções.
O sucesso é **eventual da coorte de inícios HTTP**, não atendimento dentro de um prazo;
o denominador difere do indicador operacional oficial em 22 execuções.

Na [T5.3-A em CSV](reports/capitulo5_figuras/consolidacao_final/tables/t53a_desempenho_detectores.csv),
Z-Score, EWMA e CUSUM com congelamento detectaram eventos em 20/20 execuções
ofensivas em cada característica, com recall por janela variável. O CoV detectou
somente 2/20, 3/20 e 7/20 execuções A3 em inícios HTTP, pacotes e payload TCP;
em F96 detectou 20/20 nesses sinais, mas com recall de aproximadamente 2,58%.
Detecção do evento e recall temporal são medidas distintas. As comparações se
referem às configurações selecionadas, que diferem em taxa, endpoint e concorrência;
não isolam o efeito de uma única variável.

## Onde encontrar os resultados

Comece pelo **[inventário final do Capítulo 5](reports/capitulo5_figuras/consolidacao_final/inventario.csv)**.
Ele relaciona cada figura/tabela à campanha, amostra, estatística, gerador e status
editorial. A [auditoria](reports/capitulo5_figuras/consolidacao_final/auditoria.md)
detalha definições e limites; o [manifesto de cópias](reports/capitulo5_figuras/consolidacao_final/manifesto_copias.csv)
registra os hashes. A consolidação reúne 11 figuras (PDF/PNG) e duas tabelas
(TeX/CSV). Há itens `Revisar` e `Pendente`, inclusive a escolha de diagramação dos
mapas de alarmes; a presença na pasta não significa aprovação editorial final.
Nesta revisão, as 26 cópias conferiram com os hashes do manifesto, mas 14
diferem dos arquivos atuais dos lotes: a consolidação preserva uma seleção,
não uma sincronização automática. Na T5.3-A, os valores numéricos coincidem;
o lote usa o nome “CUSUM com congelamento” onde a cópia usa “CUSUM-freeze”.

| Etapa e pergunta | Artefatos para consulta | Scripts e insumos para regeneração |
| --- | --- | --- |
| **Pilotos exploratórios A2/B1/B2:** custo dos endpoints, limite de geração e atendimento combinado | [Figuras F5.1-B/D/E e definições](reports/capitulo5_figuras/lote1_exploratoria/README.md) | [Gerador do lote 1](reports/capitulo5_figuras/lote1_exploratoria/scripts/generate.py). Os nove CSVs/manifests de entrada de A2/B1/B2 e os derivados do lote estão versionados; bastam para redesenhar as três figuras. Reprocessar a coleta original exige os logs brutos referidos nos manifests dos pilotos. |
| **Preparação da campanha:** ambiente, pilotos e contrato científico | [Protocolo de ambiente e operação](docs/energy_powersaver_campaign_20261109.md), [protocolo C1.3.5/O3](docs/scientific_protocol_direct_c135_o3_20261108.json) e [bundle de configurações](experiments/protocols/energy-powersaver-20261109/) | São registros de preparação, não evidências finais de desempenho. O documento de ambiente conserva o estado histórico “preparação”; o inventário de execuções e os relatórios posteriores registram a campanha concluída. Nova coleta exige o ambiente, imagens e referências ambientais originais. |
| **TEST definitivo:** atendimento legítimo | [F5.2-A — duração e timeouts](reports/capitulo5_figuras/consolidacao_final/figures/f52a_duracao_http_timeouts_alternativa.pdf), [F5.2-C — sucesso e timeouts](reports/capitulo5_figuras/consolidacao_final/figures/f52c_sucesso_timeouts.pdf), [dados e definições do lote 2](reports/capitulo5_figuras/lote2_atendimento_legitimo/README.md) | [Gerador do lote 2](reports/capitulo5_figuras/lote2_atendimento_legitimo/scripts/generate.py). CSVs HTTP/temporais, plano, inventário e manifests derivados acompanham o clone; o script completo também exige os 60 `dataset/metadata/effective_config.json` da coleta TEST, não versionados. A duração 2xx é condicionada à resposta: a cobertura em A3/F96 durante a emissão é baixa. |
| **TEST definitivo:** CPU, memória e filas | [F5.2-D — recursos](reports/capitulo5_figuras/consolidacao_final/figures/f52d_cpu_memoria.pdf), [F5.2-E — fila](reports/capitulo5_figuras/consolidacao_final/figures/f52e_filas_espera.pdf), [T5.2-A em TeX](reports/capitulo5_figuras/consolidacao_final/tables/t52a_indicadores_operacionais.tex), [definições do lote 3](reports/capitulo5_figuras/lote3_operacional/README.md) | [Gerador do lote 3](reports/capitulo5_figuras/lote3_operacional/scripts/generate.py). Snapshots Docker, memória, operações, séries temporais e tabelas derivadas estão versionados. O fluxo completo também reconstrói filas das fontes e exige, para cada TEST, `raw/diagnostics/metadata.json`, `raw/source_inventory.json` e `events.jsonl`/`events.summary.json` das duas fontes legítimas, ausentes no clone. |
| **TEST definitivo:** desempenho dos 16 pares detector × característica | [T5.3-A em TeX](reports/capitulo5_figuras/consolidacao_final/tables/t53a_desempenho_detectores.tex), [F5.3-B — recall](reports/capitulo5_figuras/consolidacao_final/figures/f53b_recall_heatmap.pdf), [contrastes pareados e IC](reports/capitulo5_figuras/lote4_detectores/processed/contrastes_pareados.csv), [métricas complementares](reports/capitulo5_figuras/lote4_detectores/tables/metricas_complementares.csv) | [Gerador do lote 4](reports/capitulo5_figuras/lote4_detectores/scripts/generate.py) e [mapa de recall](reports/capitulo5_figuras/lote4_detectores/scripts/heatmap.py). Tabelas e métricas por execução estão versionadas. Ambos exigem o resumo oficial `analysis/summary/manifest.json`, oito manifests CAL_A/CAL_B e 240 manifests de avaliação TEST da campanha, não versionados. Há caminhos absolutos e hashes de proveniência a conferir na restauração. |
| **TEST definitivo:** persistência dos alarmes | [F5.3-C1 — A3](reports/capitulo5_figuras/consolidacao_final/figures/f53c_alarmes_binarios_assimetrico.pdf), [F5.3-C2 — F96](reports/capitulo5_figuras/consolidacao_final/figures/f53c_alarmes_binarios_flooding.pdf), [F5.3-D — pós-emissão](reports/capitulo5_figuras/consolidacao_final/figures/f53d_alarmes_post.pdf), [dados e definições do lote 5](reports/capitulo5_figuras/lote5_alarmes/README.md) | [Mapas binários](reports/capitulo5_figuras/lote5_alarmes/scripts/binary_maps.py) e [gerador POST](reports/capitulo5_figuras/lote5_alarmes/scripts/build.py). `processed/detectors.csv` da auditoria, proporções e tabelas POST estão versionados; os scripts também exigem os manifests oficiais descritos no lote 4 e as decisões TEST oficiais. Alarme após a emissão não é automaticamente falso positivo: pode haver trabalho ainda pendente. |

Todos os destinos dos links acima são versionados e acompanham o clone. As
entradas não versionadas da campanha ficam sob
`experiment_results/scientific-energy-powersaver-20261109/`, ignorado pelo Git.
Elas existem no ambiente local de pesquisa, mas **não são distribuídas pelo clone**.
Os manifests dos lotes registram as entradas e seus hashes; consultar resultados
prontos é possível offline, enquanto executar integralmente os geradores dos
lotes 2–5 requer restaurar essas entradas. Os geradores escrevem nas pastas dos
lotes; a consolidação final é uma cópia editorial separada.

Como material complementar, a [reconstrução de FIN/RST](reports/qp3_fin_rst_reconstruction_20261128/README.md)
documenta um procedimento reconstruído, distinto do gerador original não localizado.
O CSV reconstruído acompanha o clone; reproduzir a contagem exige TShark e as
60 PCAPs originais mais `raw/run_status.json`, não versionados. O CSV de tráfego
sem flags TCP não substitui as capturas.

## Como executar localmente

Execute os comandos a partir da raiz. A verificação desta documentação foi feita
em **Ubuntu 24.04.5 LTS, Linux x86_64, Python 3.12.3**, em um ambiente virtual novo,
sem pacotes externos. Não é necessário instalar Docker ou capturar tráfego para
consultar os resultados ou executar os testes seletivos abaixo.

### Percurso offline: resultados e detectores

Pré-requisitos: Python 3 com o módulo `venv` disponível e os arquivos do clone.
A criação do ambiente e os testes usam apenas a biblioteca padrão, sem downloads:

```bash
python3 -m venv /tmp/tcc-readme-offline-venv
source /tmp/tcc-readme-offline-venv/bin/activate
python -B -m unittest tests.test_detection_framework tests.test_statistical_scores tests.test_ewma_cusum tests.test_cusum_freeze
```

Saída verificada: **`Ran 99 tests` e `OK`**. Esses testes usam séries sintéticas
e diretórios temporários para verificar contratos, Z-Score, CoV, EWMA, CUSUM
e CUSUM com congelamento. Não substituem a avaliação científica das 60 TEST.
A suíte inteira contém testes com requisitos adicionais; este é o recorte offline
validado para a banca.

Para conferir a distribuição da campanha e ler os indicadores consolidados sem
instalar pandas:

```bash
python -B - <<'PY'
import csv
import json
from collections import Counter
from pathlib import Path

plan = json.loads(Path('experiments/protocols/energy-powersaver-20261109/plan.json').read_text())
print(dict(Counter(e['partition'] for e in plan['entries'])))
base = Path('reports/capitulo5_figuras/consolidacao_final/tables')
with (base / 't52a_indicadores_operacionais.csv').open(newline='') as f:
    for row in csv.DictReader(f):
        print(row['indicador'], row['unidade'],
              *(f"{s}={float(row[s + '_mean']):.2f}" if row[s + '_mean'] else f'{s}=NA'
                for s in ('L2', 'A3', 'F96')))
PY
```

A saída começa com `{'BASELINE': 4, 'CAL_A': 8, 'CAL_B': 8, 'TEST': 60}`.
A linha de sucesso mostra `L2=100.00 A3=9.24 F96=35.06`. Os PDFs, PNGs e CSVs
linkados também podem ser abertos diretamente em um leitor local.

### Demonstração curta da aplicação com tráfego legítimo

Requer o mesmo Python e, para os comandos do cliente, `curl`. Com a porta 8080
livre, no primeiro terminal, a partir da raiz e com o ambiente virtual ativo:

```bash
APP_PORT=8080 INSTANCE_MAX_CONCURRENT_REQUESTS=2 python -B -m simulator.app.simple_server
```

O servidor anuncia `Simple app server running on port 8080` e `pool_size=2`.
No segundo terminal:

```bash
curl --fail --silent --show-error --max-time 5 http://127.0.0.1:8080/light
curl --fail --silent --show-error --max-time 5 http://127.0.0.1:8080/medium
```

Ambas as requisições foram verificadas com HTTP 200. O corpo contém `host=...`,
`work=10000` ou `work=100000`, `sleep=0.0000s` e `elapsed=...s`; hostname e tempo
variam. Encerre com `Ctrl+C` no terminal do servidor. A aplicação abre a porta em
todas as interfaces do host; os comandos do cliente usam loopback. Esse percurso
exercita somente a aplicação e seu pool, sem reproduzir a topologia experimental,
a carga da campanha ou gerar os relatórios científicos.

### Análise completa e simulador

O [requirements.txt](requirements.txt) lista `docker` e `requests` para o simulador,
e `numpy`, `pandas`, `scipy`, `matplotlib`, `openpyxl` para análise, gráficos e XLSX.
Não lista pytest: o recorte acima usa `unittest`. As versões não estão fixadas,
portanto esse arquivo não garante o ambiente exato da coleta. Instalar essas
dependências requer rede ou um repositório local de pacotes; elas não são
necessárias para os dois percursos curtos verificados.

A coleta integral também requer Docker Engine acessível, imagens/configurações
correspondentes, `tcpdump` com permissão de captura e os controles ambientais do
protocolo. O entrypoint é [simulator/main_orchestrator.py](simulator/main_orchestrator.py);
a configuração está em [experiments/configs/](experiments/configs/).
Os runners criam e limpam contêineres e compartilham nomes de arquivos transitórios
na raiz: execute-os sequencialmente. A coleta completa e a regeneração integral
das figuras não foram executadas nesta revisão documental.

## Mapa do repositório

| Diretório | O que consultar |
| --- | --- |
| [simulator/](simulator/) | Orquestração, fontes de tráfego, instrumentação e captura. O injetor ativo é `traffic_injectorV0.py`. |
| [simulator/app/](simulator/app/) | Aplicação HTTP e operações `/light`, `/medium`, `/expensive`. |
| [analysis/detection/](analysis/detection/) | Detectores, contratos, calibração e avaliação; veja o [guia do framework](docs/detection_framework.md). |
| [tests/](tests/) | Testes sintéticos, de contratos e de integração; o recorte offline está acima. |
| [experiments/](experiments/) | Runners, exportação/validação de datasets, features, configurações e protocolos. |
| [reports/capitulo5_figuras/](reports/capitulo5_figuras/) | Lotes, scripts, dados derivados e consolidação editorial do Capítulo 5. |
| [reports/](reports/) | Auditorias, pilotos e séries derivadas; o inventário final orienta a seleção para a monografia. |
| [results/](results/) | Artefatos de análises anteriores; não confundir com a campanha definitiva identificada acima. |
| `experiment_results/` | Destino local dos runners e da coleta original. A campanha definitiva neste caminho não acompanha o clone. |
| [docs/](docs/) e [legacy/](legacy/README.md) | Documentação técnica e histórico. Roadmaps e etapas registram o estado da época; o legado preserva orquestradores/injetores anteriores. Veja as [notas de organização](docs/project_organization.md) para localizar caminhos antigos. |
