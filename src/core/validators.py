"""Validação opcional de CPF/CNPJ (dígitos verificadores + normalização)."""

from __future__ import annotations

import re


def apenas_digitos(valor: str | None) -> str:
    return re.sub(r"\D", "", valor or "")


def formatar_gov_id(digitos: str) -> str:
    """Formata CPF (11) ou CNPJ (14) para exibição; demais tamanhos retornam só dígitos."""
    d = apenas_digitos(digitos)
    if len(d) == 11:
        return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"
    if len(d) == 14:
        return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
    return d


def _digitos_iguais(digitos: str) -> bool:
    return len(digitos) > 0 and digitos == digitos[0] * len(digitos)


def validar_cpf(digitos: str) -> bool:
    if len(digitos) != 11 or _digitos_iguais(digitos):
        return False
    nums = [int(c) for c in digitos]
    soma = sum(nums[i] * (10 - i) for i in range(9))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    if resto != nums[9]:
        return False
    soma = sum(nums[i] * (11 - i) for i in range(10))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    return resto == nums[10]


def validar_cnpj(digitos: str) -> bool:
    if len(digitos) != 14 or _digitos_iguais(digitos):
        return False
    nums = [int(c) for c in digitos]
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(nums[i] * pesos1[i] for i in range(12))
    resto = soma % 11
    d1 = 0 if resto < 2 else 11 - resto
    if d1 != nums[12]:
        return False
    soma = sum(nums[i] * pesos2[i] for i in range(13))
    resto = soma % 11
    d2 = 0 if resto < 2 else 11 - resto
    return d2 == nums[13]


def validar_gov_id(valor: str | None) -> tuple[bool, str | None, str | None]:
    """Valida CPF/CNPJ opcional.

    Returns:
        (ok, digitos_normalizados_ou_None, mensagem_erro_ou_None)
        Valor vazio → ok com digitos None (campo opcional).
    """
    bruto = (valor or "").strip()
    if not bruto:
        return True, None, None

    digitos = apenas_digitos(bruto)
    if len(digitos) == 11:
        if not validar_cpf(digitos):
            return False, None, "CPF inválido. Verifique os dígitos."
        return True, digitos, None
    if len(digitos) == 14:
        if not validar_cnpj(digitos):
            return False, None, "CNPJ inválido. Verifique os dígitos."
        return True, digitos, None
    return False, None, "Informe um CPF (11 dígitos) ou CNPJ (14 dígitos) válido."
