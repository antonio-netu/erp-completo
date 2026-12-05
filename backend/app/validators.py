"""Validações de CPF, CNPJ, telefone e e-mail usadas nas rotas."""
import re

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]{2,}$')


def only_digits(value: str) -> str:
    return ''.join(ch for ch in value if ch.isdigit())


def valid_cpf(digits: str) -> bool:
    if len(digits) != 11 or len(set(digits)) == 1:
        return False
    for size in (9, 10):
        total = sum(int(digits[i]) * (size + 1 - i) for i in range(size))
        check = (total * 10) % 11 % 10
        if check != int(digits[size]):
            return False
    return True


def valid_cnpj(digits: str) -> bool:
    if len(digits) != 14 or len(set(digits)) == 1:
        return False
    weights_first = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    weights_second = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    for weights, position in ((weights_first, 12), (weights_second, 13)):
        total = sum(int(digits[i]) * weights[i] for i in range(position))
        rest = total % 11
        check = 0 if rest < 2 else 11 - rest
        if check != int(digits[position]):
            return False
    return True


def valid_cpf_cnpj(value: str) -> bool:
    digits = only_digits(value)
    if len(digits) == 11:
        return valid_cpf(digits)
    if len(digits) == 14:
        return valid_cnpj(digits)
    return False


def valid_phone(value: str) -> bool:
    digits = only_digits(value)
    if len(digits) not in (10, 11):
        return False
    if not 11 <= int(digits[:2]) <= 99:
        return False
    return len(digits) == 10 or digits[2] == '9'


def valid_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value.strip()))
