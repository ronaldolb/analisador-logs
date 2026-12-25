-- Rode uma vez no SSMS. O programa cria a tabela sozinho depois.
IF DB_ID('analise_logs') IS NULL
    CREATE DATABASE analise_logs;
