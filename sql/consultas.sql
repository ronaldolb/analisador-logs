-- Consultas em T-SQL para rodar no SSMS depois de importar o log.
USE analise_logs;
GO

-- 1. Quais erros mais se repetem?
SELECT TOP 10 codigo, mensagem, COUNT(*) AS total
FROM logs
WHERE nivel = 'ERROR'
GROUP BY codigo, mensagem
ORDER BY total DESC;
GO

-- 2. Qual a porcentagem de erros de cada máquina?
SELECT maquina,
       COUNT(*) AS registros,
       SUM(CASE WHEN nivel = 'ERROR' THEN 1 ELSE 0 END) AS erros,
       CAST(100.0 * SUM(CASE WHEN nivel = 'ERROR' THEN 1 ELSE 0 END)
            / COUNT(*) AS DECIMAL(5, 2)) AS percentual_erro
FROM logs
GROUP BY maquina
ORDER BY percentual_erro DESC;
GO

-- 3. Em quais horários acontecem mais erros?
SELECT DATEPART(HOUR, data_hora) AS hora, COUNT(*) AS total
FROM logs
WHERE nivel = 'ERROR'
GROUP BY DATEPART(HOUR, data_hora)
ORDER BY total DESC;
GO

-- 4. Qual o erro mais comum de cada máquina?
WITH contagem AS (
    SELECT maquina, codigo, mensagem, COUNT(*) AS total,
           ROW_NUMBER() OVER (
               PARTITION BY maquina ORDER BY COUNT(*) DESC, codigo
           ) AS posicao
    FROM logs
    WHERE nivel = 'ERROR'
    GROUP BY maquina, codigo, mensagem
)
SELECT maquina, codigo, mensagem, total
FROM contagem
WHERE posicao = 1
ORDER BY total DESC;
GO
-- 5. Quais avisos mais aparecem?
SELECT mensagem, COUNT(*) AS avisos
FROM logs
WHERE nivel = 'WARN'
GROUP BY mensagem
ORDER BY avisos DESC;
GO