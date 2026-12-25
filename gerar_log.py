"""Gera um log SIMULADO de máquinas para testar o analisador."""

import random
from datetime import datetime, timedelta
from pathlib import Path

MAQUINAS = ["LASER-01", "LASER-02", "DOBRA-01", "TORNO-01"]

EVENTOS = {
    "INFO": [
        ("I100", "Ciclo iniciado"),
        ("I101", "Ciclo finalizado"),
        ("I102", "Programa carregado"),
    ],
    "WARN": [
        ("W301", "Temperatura acima do ideal"),
        ("W302", "Nível de óleo baixo"),
    ],
    "ERROR": [
        ("E201", "Falha de pressão do gás"),
        ("E202", "Sensor de porta sem sinal"),
        ("E203", "Perda de comunicação com o CLP"),
        ("E204", "Sobrecarga no motor do eixo X"),
    ],
}


def gerar(caminho="logs/maquinas.log", quantidade=2000, semente=42):
    sorteio = random.Random(semente)  # mesma semente = mesmo arquivo
    momento = datetime(2026, 12, 14, 6, 0, 0)
    linhas = []
    for _ in range(quantidade):
        momento += timedelta(seconds=sorteio.randint(20, 400))
        nivel = sorteio.choices(["INFO", "WARN", "ERROR"], [80, 12, 8])[0]
        pesos = [5, 3, 2, 1] if nivel == "ERROR" else None
        codigo, mensagem = sorteio.choices(EVENTOS[nivel], pesos)[0]
        maquina = sorteio.choice(MAQUINAS)
        linhas.append(
            f"{momento:%Y-%m-%d %H:%M:%S} | {nivel} | {maquina} | "
            f"{codigo} | {mensagem}"
        )
    # Duas linhas com defeito, para mostrar o tratamento de erro.
    linhas.insert(500, "linha corrompida ###")
    linhas.insert(1200, "2026-13-45 99:00:00 | ERROR | LASER-01 | E201 | Data inválida")

    destino = Path(caminho)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return destino


if __name__ == "__main__":
    print(f"Log simulado criado em {gerar()}")
