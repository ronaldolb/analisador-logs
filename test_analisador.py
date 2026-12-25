from sqlalchemy import create_engine, func, select

from analisador import gerar_relatorio, gravar, ler_log, logs

LOG = """\
2026-12-21 06:00:00 | INFO | LASER-01 | I100 | Ciclo iniciado
2026-12-21 06:05:00 | ERROR | LASER-01 | E201 | Falha de pressão do gás
2026-12-21 07:05:00 | ERROR | TORNO-01 | E201 | Falha de pressão do gás
2026-12-21 07:10:00 | ERROR | TORNO-01 | E202 | Sensor de porta sem sinal
linha corrompida
2026-13-45 99:00:00 | ERROR | LASER-01 | E201 | Data inválida
"""


def criar_log(pasta):
    caminho = pasta / "teste.log"
    caminho.write_text(LOG, encoding="utf-8")
    return caminho


def test_separa_linhas_validas_e_invalidas(tmp_path):
    registros, invalidas = ler_log(criar_log(tmp_path))
    assert len(registros) == 4
    assert [numero for numero, _ in invalidas] == [5, 6]
    assert registros[1]["mensagem"] == "Falha de pressão do gás"


def test_importar_duas_vezes_nao_duplica(tmp_path):
    registros, _ = ler_log(criar_log(tmp_path))
    engine = create_engine("sqlite://")
    gravar(engine, registros)
    gravar(engine, registros)
    with engine.connect() as conexao:
        assert conexao.scalar(select(func.count()).select_from(logs)) == 4


def test_relatorio_conta_os_erros(tmp_path):
    registros, invalidas = ler_log(criar_log(tmp_path))
    engine = create_engine("sqlite://")
    gravar(engine, registros)
    relatorio = gerar_relatorio(engine, "teste.log", invalidas)
    assert "| E201 | Falha de pressão do gás | 2 |" in relatorio
    assert "| TORNO-01 | 2 |" in relatorio
    assert "Linhas inválidas: 2" in relatorio
