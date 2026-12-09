# DataWeave

**Limpe, valide e faça o perfil de dados tabulares pela linha de comando — sem nenhuma dependência.**

O DataWeave é um kit de ferramentas estilo ETL para os arquivos bagunçados que
toda equipe recebe de verdade: exportações CSV com nomes com espaços, linhas
duplicadas, valores faltando e colunas que deveriam ser números. Você descreve
a limpeza como uma **pipeline em JSON** e o formato esperado como um
**schema em JSON** — o DataWeave faz o resto e prova que o resultado está
limpo antes de você enviar para qualquer lugar.

## Instalação

```bash
pip install .          # instala o comando `dataweave`
python -m dataweave --help   # ou rode direto, sem instalar
```

Requer Python 3.10+. Nenhum pacote de terceiros.

## Uso rápido

```bash
# Perfil estatístico do dataset (adicione --html relatorio.html p/ visual)
python -m dataweave profile examples/customers_raw.csv

# Limpeza com pipeline + validação do resultado contra o schema
python -m dataweave run examples/customers_raw.csv \
  --pipeline examples/pipeline.json \
  --schema examples/schema.json \
  --out customers_clean.csv --report validation.json

# Validação isolada (código de saída 1 quando há problemas)
python -m dataweave validate customers_clean.csv --schema examples/schema.json
```

## Operações de pipeline

`trim` (espaços), `cast` (tipos int/float/bool/date/string), `dedupe`
(duplicados), `filter` (`coluna OP valor`), `fill_missing` (preencher
faltantes), `rename`, `select`, `drop`, `case` (maiúsculas/minúsculas),
`sort` e `drop_empty_rows`.

## Schemas

Tipos: `string`, `int`, `float`, `bool`, `date` (ISO). Regras: `required`,
`unique`, `min`, `max`, `min_length`, `max_length`, `pattern` (regex) e
`enum`. A validação reporta **todos** os problemas (linha, coluna e regra),
em vez de parar no primeiro erro.

## Testes

```bash
python -m unittest discover -s tests -v
```

## Licença

MIT — © 2026 Marcelo Sampaio. Veja [LICENSE](LICENSE).

Versão em inglês: [README.md](README.md)
