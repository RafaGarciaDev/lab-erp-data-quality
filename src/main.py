"""
ERP Data Quality Checker — Engine de validação completa.
Score 0–100% com categorização de erros e profiling estatístico.
"""
from __future__ import annotations

import random
import sys
from dataclasses import dataclass, field
from datetime import datetime

import pandas as pd
from loguru import logger


@dataclass
class Issue:
    linha: int
    campo: str
    tipo: str
    valor: str
    sugestao: str


@dataclass
class DQReport:
    entidade: str
    total: int
    issues: list[Issue] = field(default_factory=list)

    @property
    def score(self) -> float:
        if not self.total:
            return 0.0
        criticos = sum(1 for i in self.issues if i.tipo in ("NULO", "DUPLICATA"))
        return round(max(0, self.total - criticos) / self.total * 100, 1)

    def summary(self) -> dict:
        from collections import Counter
        return dict(Counter(i.tipo for i in self.issues))


class ERPDataQualityChecker:
    """Aplica todas as regras de qualidade sobre um DataFrame ERP."""

    RULES = {
        "materiais": {
            "pk": "codigo",
            "required": ["codigo", "descricao", "unidade"],
            "non_negative": ["estoque", "preco_unitario", "quantidade_minima"],
            "valid_domains": {"unidade": ["UN", "KG", "L", "CX", "M", "M2", "M3"]},
            "date_fields": ["data_cadastro", "data_validade"],
            "max_length": {"codigo": 15, "descricao": 30},
        }
    }

    def check(self, df: pd.DataFrame, entity: str = "materiais") -> DQReport:
        rules = self.RULES.get(entity, self.RULES["materiais"])
        report = DQReport(entidade=entity, total=len(df))

        self._check_required(df, rules.get("required", []), report)
        self._check_duplicates(df, rules.get("pk", ""), report)
        self._check_non_negative(df, rules.get("non_negative", []), report)
        self._check_domains(df, rules.get("valid_domains", {}), report)
        self._check_dates(df, rules.get("date_fields", []), report)
        self._check_lengths(df, rules.get("max_length", {}), report)

        logger.success(f"Score {entity}: {report.score}% | Erros: {len(report.issues)}")
        return report

    def _check_required(self, df, fields, report):
        for f in fields:
            if f not in df.columns:
                continue
            mask = df[f].isna() | (df[f].astype(str).str.strip() == "")
            for idx in df[mask].index:
                report.issues.append(Issue(int(idx)+2, f, "NULO", "", f"Campo '{f}' obrigatório está vazio"))

    def _check_duplicates(self, df, pk, report):
        if not pk or pk not in df.columns:
            return
        for idx in df[df.duplicated(subset=[pk], keep=False)].index:
            val = str(df.at[idx, pk])
            report.issues.append(Issue(int(idx)+2, pk, "DUPLICATA", val, f"Chave '{val}' duplicada"))

    def _check_non_negative(self, df, fields, report):
        for f in fields:
            if f not in df.columns:
                continue
            col = pd.to_numeric(df[f], errors="coerce")
            for idx in col[col < 0].index:
                report.issues.append(Issue(int(idx)+2, f, "VALOR_NEGATIVO", str(df.at[idx, f]), f"Campo '{f}' não pode ser negativo"))

    def _check_domains(self, df, domains, report):
        for f, valid in domains.items():
            if f not in df.columns:
                continue
            invalid = ~df[f].isin(valid) & df[f].notna()
            for idx in df[invalid].index:
                report.issues.append(Issue(int(idx)+2, f, "DOMINIO_INVALIDO", str(df.at[idx, f]), f"Valor inválido. Aceitos: {valid}"))

    def _check_dates(self, df, fields, report):
        for f in fields:
            if f not in df.columns:
                continue
            parsed = pd.to_datetime(df[f], errors="coerce")
            for idx in parsed[parsed.isna() & df[f].notna()].index:
                report.issues.append(Issue(int(idx)+2, f, "DATA_INVALIDA", str(df.at[idx, f]), f"Data '{df.at[idx, f]}' com formato inválido"))

    def _check_lengths(self, df, max_lengths, report):
        for f, max_len in max_lengths.items():
            if f not in df.columns:
                continue
            too_long = df[f].astype(str).str.len() > max_len
            for idx in df[too_long].index:
                val = str(df.at[idx, f])
                report.issues.append(Issue(int(idx)+2, f, "TAMANHO_EXCEDIDO", val[:30], f"Excede {max_len} caracteres"))


def generate_sample() -> pd.DataFrame:
    rows = []
    for i in range(1, 101):
        has_err = random.random() < 0.2
        rows.append({
            "codigo": f"PROD{i:05d}" if i != 50 else "PROD00001",  # duplicata no 50
            "descricao": f"Produto ERP {i}" if not has_err else None,
            "unidade": random.choice(["UN", "KG", "L", "CX", "INVALIDO" if has_err else "UN"]),
            "estoque": round(random.uniform(-10 if has_err else 0, 500), 2),
            "preco_unitario": round(random.uniform(5, 2000), 2),
            "quantidade_minima": round(random.uniform(1, 50), 2),
            "data_cadastro": f"2024-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
        })
    return pd.DataFrame(rows)


def main():
    logger.remove()
    logger.add(sys.stdout, format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}")

    logger.info("🔍 ERP Data Quality Checker")
    df = generate_sample()
    checker = ERPDataQualityChecker()
    report = checker.check(df, "materiais")

    print(f"\n{'='*50}")
    print(f"Score: {report.score}% | Total: {report.total} | Erros: {len(report.issues)}")
    print(f"Resumo: {report.summary()}")
    if report.issues[:5]:
        print("\nPrimeiros 5 erros:")
        for issue in report.issues[:5]:
            print(f"  Linha {issue.linha} | {issue.campo} | {issue.tipo} | {issue.sugestao}")


if __name__ == "__main__":
    main()
