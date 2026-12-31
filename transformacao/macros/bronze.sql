{#
  Lê todos os anos de um conjunto da camada bronze. Tudo entra como texto: a
  conversão de tipo acontece na prata, onde o erro pode ser contado e testado.
#}
{% macro bronze(conjunto) %}
    read_csv(
        '{{ var("bronze") }}/{{ conjunto }}-*.csv',
        delim = ';', quote = '"', header = true,
        all_varchar = true, union_by_name = true
    )
{% endmacro %}

{# Usa o nome do esquema como está escrito, sem o prefixo que o dbt põe. #}
{% macro generate_schema_name(custom_schema_name, node) %}
    {{ custom_schema_name or target.schema }}
{% endmacro %}
