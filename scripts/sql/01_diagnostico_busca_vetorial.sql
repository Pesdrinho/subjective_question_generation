-- =====================================================================
-- DIAGNÓSTICO da busca vetorial — somente leitura, não altera nada.
-- =====================================================================
--
-- ⚠️ NENHUMA ALTERAÇÃO DE SQL FOI NECESSÁRIA.
--
-- A primeira hipótese, levantada em 17/08/2026 a partir do comportamento da
-- API, era que a RPC lia a tabela errada. **Estava errada.** O que havia era
-- descasamento de MODELO DE EMBEDDING, e a correção foi inteiramente em
-- Python:
--
--   a base `documents` foi construída com text-embedding-3-small (1536 nativas)
--   o serviço consultava com   text-embedding-3-large truncado em 1536
--
-- Mesma dimensionalidade, espaço vetorial diferente. Medido embutindo um
-- documento com o próprio conteúdo e buscando por ele:
--
--   text-embedding-3-small          auto-similaridade 1,0000  ✅ encontra-se
--   text-embedding-3-large (1536)   auto-similaridade 0,0486  ❌ não se encontra
--
-- Como 0,0486 fica abaixo do corte de 0,10 do serviço, TODA busca devolvia
-- zero — sem erro e sem log. Somava-se a isso o filtro por `area_direito`,
-- que é chave da tabela `legal_documents`, enquanto `documents` grava
-- `disciplina`.
--
-- Este arquivo fica como ferramenta: se a busca voltar a devolver vazio, a
-- consulta 5 abaixo diz em segundos se o problema é o modelo de consulta.


-- 1) Corpo da função e tabela sobre a qual ela opera.
SELECT p.proname,
       pg_get_function_identity_arguments(p.oid) AS argumentos,
       pg_get_functiondef(p.oid)                 AS definicao
FROM   pg_proc p
JOIN   pg_namespace n ON n.oid = p.pronamespace
WHERE  n.nspname = 'public'
  AND  p.proname LIKE 'match%';


-- 2) Dimensão declarada de cada coluna de embedding.
SELECT c.relname                            AS tabela,
       format_type(a.atttypid, a.atttypmod) AS tipo_declarado
FROM   pg_attribute a
JOIN   pg_class c     ON c.oid = a.attrelid
JOIN   pg_namespace n ON n.oid = c.relnamespace
WHERE  n.nspname = 'public'
  AND  c.relname IN ('legal_documents', 'documents')
  AND  a.attname = 'embedding';


-- 3) Contagem e dimensão REAL dos vetores gravados.
SELECT 'documents' AS tabela, count(*) AS linhas,
       min(vector_dims(embedding)) AS dim_min,
       max(vector_dims(embedding)) AS dim_max
FROM   documents
UNION ALL
SELECT 'legal_documents', count(*),
       min(vector_dims(embedding)), max(vector_dims(embedding))
FROM   legal_documents;


-- 4) Matérias disponíveis, na grafia EXATA em que estão gravadas.
--    A RPC filtra por contenção JSONB, que é sensível a caixa:
--    "Direito Do Trabalho" não casa "Direito do Trabalho".
--    Ver `normalizar_disciplina` em tools/supabase_vector_tool.py.
SELECT metadata->>'disciplina' AS disciplina,
       count(*)                AS chunks
FROM   documents
GROUP  BY 1
ORDER  BY 2 DESC;


-- 5) AUTO-SIMILARIDADE — a prova de que o modelo de consulta é o certo.
--    Usa o vetor já gravado, então não gasta chamada de API.
--
--    ESPERADO: primeira linha com eh_ele_mesmo = true e similaridade ~1,0000.
--    Se vier ~0,0x, o modelo de consulta do serviço divergiu da base.
WITH alvo AS (
    SELECT id, embedding FROM public.documents LIMIT 1
)
SELECT r.id,
       round(r.similarity::numeric, 4) AS similaridade,
       (r.id = a.id)                   AS eh_ele_mesmo
FROM   alvo a,
       LATERAL public.match_legal_documents(a.embedding, 3, '{}'::jsonb) r;
