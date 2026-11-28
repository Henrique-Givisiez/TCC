#!/usr/bin/env python3
"""Reconstrução offline de qp3_fin_rst_por_execucao.csv.

Executar da raiz do repositório:

    python3 -B reports/qp3_fin_rst_reconstruction_20261128/reconstruct.py

Dependências: Python 3 (biblioteca padrão) e TShark disponível no PATH.
O script lê somente as 60 PCAP TEST em raw/source_artifacts, uma por execução.
O CSV original é usado apenas para comparação e nunca é sobrescrito.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CAMPAIGN = ROOT / "experiment_results/scientific-energy-powersaver-20261109"
INVENTORY = ROOT / "reports/scientific_campaign_visualization_20261112/inventario_execucoes.csv"
REFERENCE = ROOT / "qp3_fin_rst_por_execucao.csv"
DEFAULT_OUTPUT = Path(__file__).with_name("qp3_fin_rst_por_execucao_reconstruido.csv")
PERIODS = ("Anterior", "Emissão", "Posterior")
FIELDS = ("execucao", "cenario", "periodo", "tcp_ingressante", "fin_ou_rst_sem_payload")


def test_runs() -> list[dict[str, str]]:
    with INVENTORY.open(newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["partition"] == "TEST"]
    ids = [row["entry_id"] for row in rows]
    if len(rows) != 60 or len(set(ids)) != 60:
        raise ValueError(f"Inventário TEST inesperado: {len(rows)} linhas, {len(set(ids))} IDs")
    if any(row["status"] != "completed" for row in rows):
        raise ValueError("Há execução TEST não concluída")
    if sorted(row["scenario"] for row in rows).count("L2") != 20 or any(
        sum(row["scenario"] == scenario for row in rows) != 20 for scenario in ("A3", "F96")
    ):
        raise ValueError("Cobertura dos cenários TEST diferente de 20/20/20")
    return rows


def capture_context(run: dict[str, str]) -> tuple[Path, float, str]:
    attempt = ROOT / run["path"]
    status = json.loads((attempt / "raw/run_status.json").read_text())
    if status["experiment_id"] != run["entry_id"] or status["status"] != "completed":
        raise ValueError(f"Status inconsistente: {run['entry_id']}")
    argv = status["capture_results"]["pcap"]["command_argv"]
    capture_filter = argv[-1]
    match = re.search(r"dst host (\d+\.\d+\.\d+\.\d+) and dst port 80", capture_filter)
    if not match or "src host " + match.group(1) + " and src port 80" not in capture_filter:
        raise ValueError(f"Filtro de captura inesperado: {run['entry_id']}")
    pcap = attempt / "raw/source_artifacts/traffic_capture.pcap"
    if not pcap.is_file():
        raise FileNotFoundError(pcap)
    return pcap, float(status["experiment_start_timestamp"]), match.group(1)


def count_capture(pcap: Path, start: float, victim_ip: str) -> list[list[int]]:
    # A direção ingressante é a dos segmentos TCP destinados à porta 80 da vítima.
    # Cada linha TShark é um segmento capturado. FIN e RST são unidos por OR.
    command = [
        "tshark", "-n", "-r", str(pcap), "-Y",
        f"ip.dst == {victim_ip} && tcp.dstport == 80", "-T", "fields",
        "-e", "frame.time_epoch", "-e", "tcp.len",
        "-e", "tcp.flags.fin", "-e", "tcp.flags.reset",
    ]
    counts = [[0, 0] for _ in PERIODS]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
        assert process.stdout is not None and process.stderr is not None
        for line in process.stdout:
            fields = line.rstrip("\n").split("\t")
            if len(fields) != 4 or not fields[0] or not fields[1]:
                process.kill()
                raise ValueError(f"Campo TCP ausente em {pcap}: {line!r}")
            elapsed = float(fields[0]) - start
            if not 30 <= elapsed < 390:
                continue
            period_index = int((elapsed - 30) // 120)
            counts[period_index][0] += 1
            if fields[1] == "0" and (fields[2] in ("True", "1") or fields[3] in ("True", "1")):
                counts[period_index][1] += 1
        error = process.stderr.read()
        code = process.wait()
    if code:
        raise RuntimeError(f"TShark falhou em {pcap} (código {code}): {error.strip()}")
    return counts


def compare(rows: list[dict[str, str]]) -> None:
    with REFERENCE.open(newline="") as handle:
        reference = list(csv.DictReader(handle))
    key = lambda row: (row["execucao"], row["cenario"], row["periodo"])
    expected = {key(row): row for row in reference}
    observed = {key(row): row for row in rows}
    if len(reference) != 180 or len(rows) != 180 or len(expected) != 180 or expected.keys() != observed.keys():
        raise ValueError("Cobertura das 180 linhas não coincide com a referência")
    differences = [
        (item, field, expected[item][field], observed[item][field])
        for item in expected for field in FIELDS[3:]
        if expected[item][field] != observed[item][field]
    ]
    if differences:
        for difference in differences[:20]:
            print("DIVERGÊNCIA", *difference)
        raise ValueError(f"{len(differences)} campos divergentes nas 180 linhas")
    print("Comparação: 180/180 linhas idênticas nos dois campos de contagem.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output.resolve()
    if output == REFERENCE.resolve() or output == INVENTORY.resolve():
        parser.error("A saída não pode sobrescrever o CSV original ou o inventário")
    rows = []
    for run in test_runs():
        pcap, start, victim_ip = capture_context(run)
        counts = count_capture(pcap, start, victim_ip)
        for period, (ingress, fin_rst) in zip(PERIODS, counts):
            rows.append({"execucao": run["entry_id"], "cenario": run["scenario"],
                         "periodo": period, "tcp_ingressante": str(ingress),
                         "fin_ou_rst_sem_payload": str(fin_rst)})
    compare(rows)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saída: {output}")
    by_run = {(row["execucao"], row["cenario"], row["periodo"]): int(row["fin_ou_rst_sem_payload"]) for row in rows}
    for scenario in ("L2", "A3", "F96"):
        ids = [run["entry_id"] for run in test_runs() if run["scenario"] == scenario]
        differences = [(by_run[(entry, scenario, "Emissão")] - by_run[(entry, scenario, "Anterior")]) / 120 for entry in ids]
        print(f"{scenario}: n={len(ids)}, média (Emissão − Anterior) = {statistics.mean(differences):.3f} segmentos/s")


if __name__ == "__main__":
    main()
