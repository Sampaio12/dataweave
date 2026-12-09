# Examples

`customers_raw.csv` is a deliberately messy customer export: padded names,
an empty city, a missing age, one duplicated row and one row on a plan that
the schema does not allow.

## Clean it and validate the result

```bash
python -m dataweave run customers_raw.csv \
  --pipeline pipeline.json \
  --schema schema.json \
  --out customers_clean.csv \
  --report validation.json
```

The pipeline trims whitespace, casts `id`/`age` to integers, removes the
duplicate, drops the out-of-schema plan, fills missing cities and sorts by
id. The final validation against `schema.json` must pass (exit code 0).

## Profile the raw data

```bash
python -m dataweave profile customers_raw.csv --html profile.html
```

## Validate without cleaning (expected to fail)

```bash
python -m dataweave validate customers_raw.csv --schema schema.json
echo $?   # 1 — issues are listed in the JSON report
```
