-- A camada prata em diante não pode ter coluna de identificação de pessoa.
select table_schema, table_name, column_name
from information_schema.columns
where table_schema in ('prata', 'ouro', 'marts')
  and regexp_matches(lower(column_name), 'nome|cpf|email|deputado|uri')
