# 🔬 Lab: ERP Data Quality Checker

> Técnicas de **qualidade de dados** aplicadas a datasets de ERP. Score 0–100% com profiling estatístico e sugestões de correção automáticas.

---

## 📋 Regras Implementadas

| Regra | Descrição |
|-------|-----------|
| Nulos obrigatórios | Campos críticos que não podem ser vazios |
| Duplicatas | Chaves primárias repetidas |
| Valores negativos | Estoque, preço e quantidade não podem ser < 0 |
| Domínios inválidos | Valores fora de um conjunto permitido |
| Datas corrompidas | Formatos inválidos ou datas impossíveis |
| Tamanho de campo | Excede o máximo definido pelo ERP |

## 🚀 Uso

```bash
pip install -r requirements.txt

# Com dados de exemplo
python -m src.main

# Com seu arquivo CSV
python -m src.main --input seu_arquivo.csv --entity materiais
```

## 📄 Licença

MIT — Rafael Garcia
