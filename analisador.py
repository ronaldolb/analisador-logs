"""Lê logs de máquinas, grava no banco e gera um relatório.

Uso:
    python analisador.py logs/maquinas.log                  (SQL Server)
    python analisador.py logs/maquinas.log --banco sqlite   (sem instalar nada)
"""

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy import (
    URL, Column, DateTime, Integer, MetaData, Table, Unicode,
    create_engine, delete, extract, func, insert, select,
)
from sqlalchemy.exc import SQLAlchemyError

# Formato esperado:
# 2026-12-21 06:00:13 | ERROR | LASER-01 | E201 | Falha de pressão do gás
PADRAO = re.compile(
    r"^(?P<data_hora>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \| "
    r"(?P<nivel>INFO|WARN|ERROR) \| "
    r"(?P<maquina>[^|]{1,30}) \| "
    r"(?P<codigo>[^|]{1,10}) \| "
    r"(?P<mensagem>.{1,300})$"
)

metadata = MetaData()

# Unicode vira NVARCHAR no SQL Server, o que preserva os acentos.
logs = Table(
    "logs", metadata,
    Column("id", Integer, primary_key=True),
    Column("arquivo", Unicode(255), nullable=False, index=True),
    Column("linha", Integer, nullable=False),
    Column("data_hora", DateTime, nullable=False),
    Column("nivel", Unicode(10), nullable=False),
    Column("maquina", Unicode(30), nullable=False),
    Column("codigo", Unicode(10), nullable=False),
    Column("mensagem", Unicode(300), nullable=False),
)


def ler_log(caminho):
    """Devolve (registros válidos, linhas inválidas)."""
    registros, invalidas = [], []
    with open(caminho, encoding="utf-8-sig") as arquivo:
        for numero, texto in enumerate(arquivo, start=1):
            texto = texto.strip()
            if not texto:
                continue
            achou = PADRAO.match(texto)
            try:
                if not achou:
                    raise ValueError("fora do formato")
                dados = achou.groupdict()
                dados["data_hora"] = datetime.strptime(
                    dados["data_hora"], "%Y-%m-%d %H:%M:%S"
                )
            except ValueError:
                invalidas.append((numero, texto))
                continue
            dados["arquivo"] = Path(caminho).name
            dados["linha"] = numero
            registros.append(dados)
    return registros, invalidas


def conectar(banco, servidor):
    if banco == "sqlite":
        return create_engine("sqlite:///logs.db")
    url = URL.create(
        "mssql+pyodbc",
        host=servidor,
        database="analise_logs",
        query={
            "driver": "ODBC Driver 18 for SQL Server",
            "Trusted_Connection": "yes",       # usa o login do Windows
            "TrustServerCertificate": "yes",   # certificado local do Express
        },
    )
    return create_engine(url, fast_executemany=True)


def gravar(engine, registros):
    """Substitui os dados do mesmo arquivo: rodar de novo não duplica."""
    metadata.create_all(engine)
    with engine.begin() as conexao:  # tudo ou nada
        conexao.execute(
            delete(logs).where(logs.c.arquivo == registros[0]["arquivo"])
        )
        conexao.execute(insert(logs), registros)


def montar_consultas(arquivo):
    """Consultas do relatório. A versão em T-SQL está em sql/consultas.sql."""
    total = func.count().label("total")
    hora = extract("hour", logs.c.data_hora).label("hora")
    do_arquivo = logs.c.arquivo == arquivo
    erros = (do_arquivo, logs.c.nivel == "ERROR")
    return {
        "Registros por nível": (
            ["Nível", "Total"],
            select(logs.c.nivel, total).where(do_arquivo)
            .group_by(logs.c.nivel).order_by(total.desc(), logs.c.nivel),
        ),
        "Erros que mais se repetem": (
            ["Código", "Mensagem", "Total"],
            select(logs.c.codigo, logs.c.mensagem, total).where(*erros)
            .group_by(logs.c.codigo, logs.c.mensagem)
            .order_by(total.desc(), logs.c.codigo).limit(10),
        ),
        "Erros por máquina": (
            ["Máquina", "Total"],
            select(logs.c.maquina, total).where(*erros)
            .group_by(logs.c.maquina).order_by(total.desc(), logs.c.maquina),
        ),
        "Horários com mais erros": (
            ["Hora", "Total"],
            select(hora, total).where(*erros)
            .group_by(extract("hour", logs.c.data_hora))
            .order_by(total.desc(), hora).limit(5),
        ),
    }


def gerar_relatorio(engine, arquivo, invalidas):
    partes = [f"# Relatório de logs: {arquivo}"]
    with engine.connect() as conexao:
        inicio, fim, total = conexao.execute(
            select(func.min(logs.c.data_hora), func.max(logs.c.data_hora),
                   func.count()).where(logs.c.arquivo == arquivo)
        ).one()
        partes.append(
            f"Período: {inicio:%d/%m/%Y %H:%M} a {fim:%d/%m/%Y %H:%M}  \n"
            f"Registros gravados: {total}  \n"
            f"Linhas inválidas: {len(invalidas)}"
        )
        for titulo, (colunas, consulta) in montar_consultas(arquivo).items():
            linhas = [
                f"## {titulo}\n",
                "| " + " | ".join(colunas) + " |",
                "|" + " --- |" * len(colunas),
            ]
            for registro in conexao.execute(consulta):
                linhas.append("| " + " | ".join(map(str, registro)) + " |")
            partes.append("\n".join(linhas))
    if invalidas:
        partes.append("## Linhas inválidas\n\n" + "\n".join(
            f"- Linha {numero}: `{texto}`" for numero, texto in invalidas[:20]
        ))
    return "\n\n".join(partes) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Analisador de logs")
    parser.add_argument("arquivo", help="caminho do arquivo .log")
    parser.add_argument("--banco", choices=["sqlserver", "sqlite"],
                        default="sqlserver")
    parser.add_argument("--servidor", default=r"localhost\SQLEXPRESS")
    parser.add_argument("--saida", default="relatorio.md")
    args = parser.parse_args()

    try:
        registros, invalidas = ler_log(args.arquivo)
    except (OSError, UnicodeDecodeError) as erro:
        sys.exit(f"Não consegui ler o arquivo: {erro}")
    if not registros:
        sys.exit("Nenhuma linha válida encontrada no arquivo.")

    try:
        engine = conectar(args.banco, args.servidor)
        gravar(engine, registros)
        relatorio = gerar_relatorio(engine, Path(args.arquivo).name, invalidas)
    except SQLAlchemyError as erro:
        sys.exit(f"Erro no banco de dados: {erro}")

    Path(args.saida).write_text(relatorio, encoding="utf-8")
    print(relatorio)
    print(f"Relatório salvo em {args.saida}")


if __name__ == "__main__":
    main()
