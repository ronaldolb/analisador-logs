# Analisador de logs de máquinas

Programa em Python que lê um arquivo de log, grava os registros no Microsoft SQL Server e gera um relatório com os erros mais frequentes, as máquinas com mais falhas e os horários críticos.

Os dados são **simulados** pelo script `gerar_log.py`.

## Tecnologias

Python, SQLAlchemy, Microsoft SQL Server (T-SQL) e pytest.

## Como rodar no Windows

1. Prepare o ambiente:

   ```powershell
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

2. Teste rápido, sem instalar o SQL Server:

   ```powershell
   .venv\Scripts\python gerar_log.py
   .venv\Scripts\python analisador.py logs/maquinas.log --banco sqlite
   ```

3. Com SQL Server:

   - Instale o SQL Server Express, o SSMS e o ODBC Driver 18 for SQL Server.
   - No SSMS, conecte em `localhost\SQLEXPRESS` e execute `sql/criar_banco.sql`.
   - Rode:

   ```powershell
   .venv\Scripts\python analisador.py logs/maquinas.log
   ```

   Se a instância tiver outro nome, use `--servidor "localhost\NOME"`.

4. Abra `sql/consultas.sql` no SSMS para explorar os dados.

## Formato do log

```text
2026-12-21 06:00:13 | ERROR | LASER-01 | E201 | Falha de pressão do gás
```

## Decisões do projeto

- Linhas fora do formato não param o programa: aparecem no relatório com o número da linha.
- Importar de novo um arquivo com o mesmo nome substitui os dados anteriores, sem duplicar.
- A gravação usa transação: ou entra tudo, ou nada.

## Testes

```powershell
.venv\Scripts\python -m pytest
```
