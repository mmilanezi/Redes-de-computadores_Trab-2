"""Números no formato brasileiro (vírgula decimal, ponto de milhar) para logs, terminal e gráficos.

O arquivo ber.csv continua com ponto decimal, porque é feito para ser lido por outros programas.
"""


def br(x: float, casas: int = 2) -> str:
    """1234.5 -> '1.234,50'."""
    return f"{x:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def inteiro(n: int) -> str:
    """1000000 -> '1.000.000'."""
    return f"{n:,}".replace(",", ".")


def cient(x: float, casas: int = 3) -> str:
    """0.07916 -> '7,916e-02'."""
    return f"{x:.{casas}e}".replace(".", ",")


def curto(x: float) -> str:
    """Sem zeros sobrando: 0.5 -> '0,5'; 4.0 -> '4'."""
    return f"{x:g}".replace(".", ",")
