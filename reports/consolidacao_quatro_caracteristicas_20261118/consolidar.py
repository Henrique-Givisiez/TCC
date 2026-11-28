#!/usr/bin/env python3
"""Consolidação descritiva TEST; lê apenas artefatos científicos existentes."""
from pathlib import Path
import csv
import math
import statistics
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
VIS = ROOT / 'reports/scientific_campaign_visualization_20261112'
COL = ROOT / 'experiment_results/scientific-energy-powersaver-20261109/collection'
FEATURES = {
    'request_starts': ('service', 'requisições/s'),
    'ingress_packet_count': ('network', 'pacotes/s'),
    'ingress_tcp_payload_length_sum_bytes': ('network', 'bytes/s'),
    'mean_duration_ms': ('service', 'ms'),
}
PHASES = {'PRE': (30, 150), 'ACTIVE': (150, 270), 'POST': (270, 390)}

def value(x):
    return float(x) if x != '' else math.nan

def main():
    inv = pd.read_csv(VIS / 'inventario_execucoes.csv')
    inv = inv[inv.partition == 'TEST']
    assert len(inv) == 60 and inv.scenario.value_counts().to_dict() == {'L2':20,'A3':20,'F96':20}
    assert inv.block.nunique() == 20 and inv.groupby('block').scenario.nunique().eq(3).all()
    sig = pd.read_csv(VIS / 'processed/signals.csv')
    sig = sig[sig.entry_id.isin(inv.entry_id) & sig.feature.isin(FEATURES) & sig.window_index.between(30,389)]
    assert len(sig) == 60*4*360 and not sig.duplicated(['entry_id','feature','window_index']).any()
    lookup = {(r.entry_id,r.feature,int(r.window_index)):r.value for r in sig.itertuples(index=False)}
    rows=[]
    timeout_count={s:0 for s in ('L2','A3','F96')}
    incomplete_count={s:0 for s in timeout_count}
    timeout_min={s:math.inf for s in timeout_count}
    timeout_max={s:-math.inf for s in timeout_count}
    for e in inv.itertuples(index=False):
        base = COL / e.path.split('collection/',1)[1] if 'collection/' in e.path else ROOT/e.path
        raw = base/'raw/request_log.csv'
        data={}
        for family in ('service','network'):
            with (base/'features/timeseries'/f'{family}.csv').open(newline='') as f:
                data[family]={int(r['window_index']):r for r in csv.DictReader(f)}
            assert all(i in data[family] for i in range(30,390))
        for feature,(family,unit) in FEATURES.items():
            for i in range(30,390):
                x=value(data[family][i][feature]); y=lookup[(e.entry_id,feature,i)]
                assert (math.isnan(x) and math.isnan(y)) or math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-8),(e.entry_id,feature,i,x,y)
        observed={p:[] for p in PHASES}
        with raw.open(newline='') as f:
            for r in csv.DictReader(f):
                if not r['end_elapsed_seconds']:
                    incomplete_count[e.scenario]+=1
                    assert not r['duration_ms']
                    continue
                d=value(r['duration_ms'])
                assert math.isfinite(d) and d>=0
                if 'Timeout' in r['error_type']:
                    timeout_count[e.scenario]+=1
                    timeout_min[e.scenario]=min(timeout_min[e.scenario],d)
                    timeout_max[e.scenario]=max(timeout_max[e.scenario],d)
                t=float(r['end_elapsed_seconds'])
                for p,(a,b) in PHASES.items():
                    if a <= t < b:
                        observed[p].append(d)
                        break
        for p,(a,b) in PHASES.items():
            subset=list(range(a,b))
            completions=sum(int(data['service'][i]['request_completions']) for i in subset)
            assert completions == len(observed[p]),(e.entry_id,p,completions,len(observed[p]))
            weighted=sum(int(data['service'][i]['request_completions'])*value(data['service'][i]['mean_duration_ms'])
                         for i in subset if int(data['service'][i]['request_completions']))
            if completions:
                assert math.isclose(weighted/completions,statistics.fmean(observed[p]),rel_tol=1e-10,abs_tol=1e-8)
            for feature,(family,unit) in FEATURES.items():
                vals=[value(data[family][i][feature]) for i in subset]
                valid=[v for v in vals if math.isfinite(v)]
                assert len(valid)==120 or feature=='mean_duration_ms'
                if feature=='mean_duration_ms':
                    estimate=statistics.fmean(observed[p]) if observed[p] else math.nan
                    time_mean=statistics.fmean(valid) if valid else math.nan
                else:
                    estimate=statistics.fmean(valid) if valid else math.nan
                    time_mean=math.nan
                rows.append(dict(entry_id=e.entry_id,block=int(e.block),scenario=e.scenario,
                                 period=p,feature=feature,unit=unit,value=estimate,
                                 valid_windows=len(valid),missing_windows=120-len(valid),
                                 completed_attempts=completions if feature=='mean_duration_ms' else '',
                                 time_mean_of_valid_windows_ms=time_mean))
    run=pd.DataFrame(rows)
    assert len(run)==720
    summary=run.groupby(['scenario','period','feature','unit'],sort=False).agg(
        mean=('value','mean'),sd=('value','std'),n_valid_runs=('value','count'),
        n_runs=('entry_id','count'),valid_windows=('valid_windows','sum'),
        missing_windows=('missing_windows','sum'),completed_attempts=('completed_attempts',lambda v:sum(int(x) for x in v if x!='')),
        mean_of_time_means_ms=('time_mean_of_valid_windows_ms','mean')).reset_index()
    assert len(summary)==36 and summary.n_runs.eq(20).all()
    run.to_csv(OUT/'valores_por_execucao.csv',index=False,float_format='%.12g')
    summary.to_csv(OUT/'resumo_cenario_periodo.csv',index=False,float_format='%.12g')
    labels={'request_starts':'HTTP (req/s)','ingress_packet_count':'TCP ingressante (pacotes/s)',
            'ingress_tcp_payload_length_sum_bytes':'Payload TCP ingressante (bytes/s)',
            'mean_duration_ms':'Duração HTTP (ms)'}
    order=list(FEATURES)
    table=['| Cenário | Período | '+ ' | '.join(labels[f] for f in order)+' |',
           '|:--|:--|'+'|'.join(['--:']*4)+'|']
    for sc in ('L2','A3','F96'):
        for p in PHASES:
            cells=[]
            for feat in order:
                r=summary[(summary.scenario==sc)&(summary.period==p)&(summary.feature==feat)].iloc[0]
                cells.append(f'{r["mean"]:,.2f} ± {r["sd"]:,.2f}'.replace(',',' '))
            table.append('| '+sc+' | '+p+' | '+' | '.join(cells)+' |')
    report='''# Consolidação das quatro características temporais — TEST

## Escopo e fontes

Campanha definitiva `energy-powersaver-20261109`, exclusivamente TEST: 60 execuções, 20 blocos completos, 20 execuções de L2, A3 e F96. Inventário: `reports/scientific_campaign_visualization_20261112/inventario_execucoes.csv`. Fontes primárias: `experiment_results/scientific-energy-powersaver-20261109/collection/<entry_id>/attempt-1/features/timeseries/{service,network}.csv`, e `raw/request_log.csv` da mesma execução. O extrato `reports/scientific_campaign_visualization_20261112/processed/signals.csv` foi conferido valor a valor contra as quatro séries primárias em todas as 86.400 observações TEST de [30,390) s (60 × 4 × 360). O script `reports/scientific_campaign_visualization_20261112/scripts/audit.py` (linhas 95–105) gera esse extrato diretamente das tabelas de características. Os manifestos dos detectores em `experiment_results/scientific-energy-powersaver-20261109/analysis/<feature>/TEST/<entry_id>/manifest.json` apontam para as mesmas tabelas, com SHA-256 do observável. `analysis/detection/scientific/data.py` (linhas 89–117) valida janela, coluna, versão, proveniência e hash antes de carregar as séries. Nenhuma série operacional de respostas 2xx foi usada.

## Definições e procedimento

Cada janela `window_index=i` cobre [i,i+1) s desde o início da execução. PRE=[30,150), ACTIVE=[150,270), POST=[270,390), 120 janelas em cada período. `request_starts` conta tentativas HTTP pelo instante de início, em requisições/s. `ingress_packet_count` conta registros TCP ingressantes da captura no sentido fonte→serviço, incluindo pacotes sem payload e retransmissões observadas, em pacotes/s. `ingress_tcp_payload_length_sum_bytes` soma o campo `packet_length` do resumo TCP ingressante, em bytes/s; não mede bytes de quadro Ethernet, bytes HTTP únicos nem tráfego de resposta. Essas três características são somadas dentro da fase e divididas por 120 s em cada execução. Zeros das contagens são observações da série oficial, sem inferir ausência física de tráfego.

`mean_duration_ms` é a média por segundo de `duration_ms` das tentativas com encerramento registrado naquele segundo, sem restringir status HTTP. Para cada execução e fase, o estimador da tabela é a média de **todas as durações observadas com término na fase**: soma das durações dividida pelo número de tentativas concluídas. É equivalente à média das `mean_duration_ms` por segundo ponderada por `request_completions`, conferida com `raw/request_log.csv` e com as séries oficiais. Assim, cada tentativa concluída tem peso igual; segundos com mais conclusões têm maior peso. A coluna `time_mean_of_valid_windows_ms` no CSV por execução registra, para comparação, a média aritmética das médias por segundo disponíveis: nesse estimador cada janela válida tem peso igual, independentemente do número de conclusões. Ela não é o estimador da tabela. A diferença é especialmente material no POST de F96 (287,18 versus 188,72 ms, médias entre execuções) e de A3 (677,59 versus 656,28 ms). `mean_duration_ms` é uma característica dos detectores e não é RTT de TCP.

O valor ausente da duração significa nenhum encerramento observado na janela. Janelas ausentes são excluídas apenas da média temporal auxiliar; não recebem zero. Tentativas sem encerramento não entram na duração nem em `request_completions`. Todas as 120 janelas de cada fase são válidas nas 60 execuções para as quatro características; em cada combinação há 20 médias válidas. A execução é a unidade de análise: a tabela resume a média das 20 estimativas por execução e o desvio-padrão **amostral** entre elas (`ddof=1`), sem reunir tentativas de execuções distintas em uma única média global.

## Proposta de tabela compacta para a Seção 5.2

Valores: média ± desvio-padrão amostral entre execuções; `n=20` por célula. Valores arredondados apenas para apresentação; os CSVs mantêm maior precisão.

TABLE

## Verificação do timeout

Nos arquivos de configuração TEST (`experiments/protocols/energy-powersaver-20261109/configs/ps_direct80_*_{L2,A3,F96}.json`), `request_timeout_seconds=2.0` tanto para tráfego legítimo como para ataque. `simulator/normal_traffic.py` (linhas 73–99) e `simulator/traffic_injectorV0.py` (linhas 75–103) passam esse valor a `requests.Session.get`, capturam `RequestException` e chamam `RequestLogger.finish` também no bloco `finally`. O relógio amostrado é monotônico (`simulator/ground_truth.py`, linhas 19–25). `simulator/request_logger.py` (linhas 79–91) grava o tipo da exceção em `error_type`, classifica erro de transporte em `outcome=transport_error` e calcula `duration_ms=(end_elapsed_seconds-elapsed_seconds)×1000` usando os instantes observados. Não atribui artificialmente 2000 ms. Os registros com `Timeout` em `error_type` nas 60 execuções tiveram durações observadas de 2001,70 a 2023,83 ms em A3 e de 2002,20 a 2045,28 ms em F96; houve 63.203 e 100.689 registros, respectivamente, e nenhum em L2. O timeout de 2 s é parâmetro de espera da chamada HTTP, não um valor substituto da duração medida. `experiments/extract_features.py` (linhas 241–266) inclui toda tentativa com término conhecido na média do segundo de conclusão, inclusive falhas por timeout. `RequestLogger.finalize` (linhas 110–118) marca pendentes como `incomplete` sem fabricar tempo final; a extração as exclui da duração (linhas 244–245). Foram encontradas zero tentativas incompletas nos logs das 60 execuções TEST.

**Redação objetiva sugerida:** “As chamadas HTTP usaram timeout configurado de 2 s. Quando uma chamada terminou por timeout, o log registrou o tipo da exceção e a duração observada entre início e encerramento, medida em relógio monotônico; não foi atribuído um valor fixo de 2.000 ms. Essas tentativas compõem a média da duração HTTP no segundo do encerramento. Tentativas sem encerramento registrado permanecem sem duração e são excluídas dessa média.”

## Limitações de interpretação

As médias de duração descrevem tentativas concluídas na fase, inclusive falhas; o conjunto de tentativas pode ter começado na fase anterior. O timeout configurado não implica corte exato em 2.000 ms, pois o encerramento observado inclui a latência de processamento da exceção. As contagens de pacotes e bytes refletem os registros capturados e sua semântica instrumental. PRE, ACTIVE e POST são intervalos de análise definidos pelo protocolo; as diferenças descritivas não estabelecem causalidade nem superioridade de mecanismo. Não foram executadas novas campanhas, recalibrações ou alterações nos resultados oficiais.
'''.replace('TABLE','\n'.join(table))
    (OUT/'relatorio.md').write_text(report,encoding='utf-8')
    print(summary[['scenario','period','feature','mean','sd','n_valid_runs','missing_windows','completed_attempts','mean_of_time_means_ms']].to_string(index=False))
    print('Timeouts:',timeout_count,'min_ms:',timeout_min,'max_ms:',timeout_max,'incompletas:',incomplete_count)

if __name__=='__main__': main()
