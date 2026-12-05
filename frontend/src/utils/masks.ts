export const onlyDigits = (value: string): string => value.replace(/\D/g, '');

export function formatCpfCnpj(value: string): string {
  const digits = onlyDigits(value).slice(0, 14);
  if (!digits) return '';
  if (digits.length <= 11) {
    const [a, b, c, d] = [digits.slice(0, 3), digits.slice(3, 6), digits.slice(6, 9), digits.slice(9, 11)];
    return [a, b, c].filter(Boolean).join('.') + (d ? `-${d}` : '');
  }
  const [a, b, c, d, e] = [
    digits.slice(0, 2),
    digits.slice(2, 5),
    digits.slice(5, 8),
    digits.slice(8, 12),
    digits.slice(12, 14),
  ];
  return [a, b, c].filter(Boolean).join('.') + (d ? `/${d}` : '') + (e ? `-${e}` : '');
}

export function isValidCpf(value: string): boolean {
  const digits = onlyDigits(value);
  if (digits.length !== 11 || /^(\d)\1{10}$/.test(digits)) return false;
  for (const size of [9, 10]) {
    const total = Array.from({ length: size }, (_, i) => Number(digits[i]) * (size + 1 - i)).reduce((a, b) => a + b, 0);
    const check = ((total * 10) % 11) % 10;
    if (check !== Number(digits[size])) return false;
  }
  return true;
}

export function isValidCnpj(value: string): boolean {
  const digits = onlyDigits(value);
  if (digits.length !== 14 || /^(\d)\1{13}$/.test(digits)) return false;
  const weightsFirst = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
  const weightsSecond = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
  for (const [weights, position] of [[weightsFirst, 12], [weightsSecond, 13]] as [number[], number][]) {
    const total = weights.reduce((sum, weight, i) => sum + Number(digits[i]) * weight, 0);
    const rest = total % 11;
    const check = rest < 2 ? 0 : 11 - rest;
    if (check !== Number(digits[position])) return false;
  }
  return true;
}

export function isValidCpfCnpj(value: string): boolean {
  const digits = onlyDigits(value);
  if (digits.length === 11) return isValidCpf(digits);
  if (digits.length === 14) return isValidCnpj(digits);
  return false;
}

export function formatPhone(value: string): string {
  const digits = onlyDigits(value).slice(0, 11);
  if (!digits) return '';
  const ddd = digits.slice(0, 2);
  const rest = digits.slice(2);
  let out = `(${ddd}`;
  if (digits.length >= 2) out += ')';
  if (rest) {
    out += ' ';
    if (rest.length > 8) out += `${rest.slice(0, 5)}-${rest.slice(5)}`;
    else if (rest.length > 4) out += `${rest.slice(0, 4)}-${rest.slice(4)}`;
    else out += rest;
  }
  return out;
}

export function isValidPhone(value: string): boolean {
  const digits = onlyDigits(value);
  if (digits.length !== 10 && digits.length !== 11) return false;
  const ddd = Number(digits.slice(0, 2));
  if (ddd < 11 || ddd > 99) return false;
  return digits.length === 10 || digits[2] === '9';
}

export function isValidEmail(value: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value.trim());
}
