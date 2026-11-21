"""Experimentos do Trabalho 2: curvas de BER, constelações, eficiência espectral e mensagem de teste.

Uso:
  python experimentos.py                 todos os experimentos (resultados em resultados/)
  python experimentos.py --rapido        versão curta, com menos bits (para testar)
  python experimentos.py --pasta DIR     grava em outra pasta

Saídas: ber.csv, log_experimentos.txt e os gráficos ber_ebn0.png, ber_snr.png,
constelacoes.png e eficiencia_shannon.png.
"""

import argparse
import csv
import sys
from contextlib import ExitStack, redirect_stdout
from pathlib import Path

import numpy as np

from canal import awgn, ebn0_para_snr_db
from codigo_linha import CODIGOS
from fonte import bits_aleatorios, bits_para_texto, texto_para_bits
from formato import br, cient, curto, inteiro
from metricas import ber_teorica, ebn0_necessario, eficiencia_espectral, limite_shannon_ebn0_db
from modulacao import MODULACOES
from sistema import transmitir

PASTA = Path(__file__).resolve().parent
ESQUEMAS = [("bpsk", "nrz"), ("bpsk", "manchester"), ("16qam", "nrz"), ("16qam", "manchester")]
EBN0_DB = list(range(0, 15))
MENSAGEM = "Redes de Computadores - UNISINOS 2026"
EBN0_MENSAGEM = [2, 6, 10]

# Cores em ordem fixa (paleta validada para daltonismo) e tintas neutras
CORES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
MARCADORES = ["o", "s", "^", "D"]
TINTA, TINTA2, MUDA, GRADE, EIXO = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"


def nome(m: str, c: str) -> str:
    return f"{MODULACOES[m].nome} + {CODIGOS[c].nome}"


def eficiencia(m: str, c: str) -> float:
    return eficiencia_espectral(MODULACOES[m].chips_por_simbolo, CODIGOS[c].chips_por_bit)


class Tee:
    def __init__(self, *fluxos):
        self.fluxos = fluxos

    def write(self, texto):
        for f in self.fluxos:
            f.write(texto)
        return len(texto)

    def flush(self):
        for f in self.fluxos:
            f.flush()


# ----------------------------------------------------------------------------
# Simulação
# ----------------------------------------------------------------------------

def medir_ber(m: str, c: str, ebn0_db: float, rng, min_erros: int, max_bits: int,
              bloco: int = 1_000_000) -> tuple[int, int]:
    """Transmite blocos de bits aleatórios até juntar min_erros erros ou max_bits bits."""
    erros = total = 0
    while erros < min_erros and total < max_bits:
        bits = bits_aleatorios(bloco, rng)
        r = transmitir(bits, m, c, ebn0_db, rng)
        erros += int(np.count_nonzero(bits != r.bits_recebidos))
        total += bloco
    return erros, total


def curvas_ber(rng, min_erros: int, max_bits: int) -> list[dict]:
    print("CURVAS DE BER (simulada x teórica)")
    print(f"  cada ponto: até {min_erros} erros ou {inteiro(max_bits)} bits; pontos com BER teórica < 10^-7 "
          "não são simulados (exigiriam bilhões de bits)\n")
    linhas = []
    for m, c in ESQUEMAS:
        eta = eficiencia(m, c)
        print(f"  {nome(m, c)}  ({curto(eta)} bit/s/Hz)")
        print(f"  {'Eb/N0':>7}{'SNR':>8}{'bits':>13}{'erros':>8}{'BER sim.':>11}{'BER teór.':>11}")
        for e in EBN0_DB:
            teo = ber_teorica(m, c, e)
            snr = float(ebn0_para_snr_db(e, eta))
            erros, total = medir_ber(m, c, e, rng, min_erros, max_bits) if teo >= 1e-7 else (0, 0)
            sim = erros / total if total else float("nan")
            linhas.append(dict(modulacao=MODULACOES[m].nome, codigo=CODIGOS[c].nome, ebn0_db=e,
                               snr_db=round(snr, 3), bits=total, erros=erros,
                               ber_simulada=sim, ber_teorica=teo))
            sim_txt = cient(sim) if total else "-"
            print(f"  {e:>4} dB{br(snr):>6} dB{inteiro(total):>13}{erros:>8}{sim_txt:>11}{cient(teo):>11}")
        print()
    return linhas


def mensagem_teste(rng) -> None:
    print(f'MENSAGEM DE TESTE: "{MENSAGEM}"')
    bits = texto_para_bits(MENSAGEM)
    for m, c in ESQUEMAS:
        print(f"  {nome(m, c)}")
        for e in EBN0_MENSAGEM:
            r = transmitir(bits, m, c, e, rng)
            erros = int(np.count_nonzero(bits != r.bits_recebidos))
            print(f"    {e:>2} dB  {bits_para_texto(r.bits_recebidos)}   "
                  f"({erros} {'bit errado' if erros == 1 else 'bits errados'})")
    print()


def resumo_eficiencia() -> list[tuple]:
    print("EFICIÊNCIA ESPECTRAL x Eb/N0 NECESSÁRIO PARA BER = 10^-5")
    print(f"  {'esquema':<24}{'bit/s/Hz':>9}{'Eb/N0 (teoria)':>16}{'limite de Shannon':>19}{'distância':>11}")
    dados = []
    for m, c in ESQUEMAS:
        eta = eficiencia(m, c)
        req, lim = ebn0_necessario(m, c), limite_shannon_ebn0_db(eta)
        dados.append((m, c, eta, req, lim))
        print(f"  {nome(m, c):<24}{curto(eta):>9}{br(req):>13} dB{br(lim):>16} dB{br(req - lim):>8} dB")
    print()
    return dados


# ----------------------------------------------------------------------------
# Gráficos
# ----------------------------------------------------------------------------

def preparar_matplotlib():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    instaladas = {f.name for f in font_manager.fontManager.ttflist}
    fontes = [f for f in ("Segoe UI", "DejaVu Sans") if f in instaladas] or ["sans-serif"]
    plt.rcParams.update({
        "font.family": fontes, "font.size": 10,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "axes.edgecolor": EIXO, "axes.labelcolor": TINTA2, "axes.titlecolor": TINTA,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.titlepad": 12, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.axisbelow": True, "grid.color": GRADE, "grid.linewidth": 0.8,
        "xtick.color": EIXO, "ytick.color": EIXO, "xtick.labelcolor": TINTA2,
        "ytick.labelcolor": TINTA2, "legend.frameon": False, "legend.fontsize": 9,
        "savefig.dpi": 200,
    })
    return plt


def virgula(*eixos) -> None:
    """Marcas dos eixos lineares com vírgula decimal (0,5 em vez de 0.5)."""
    from matplotlib.ticker import FuncFormatter
    fmt = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))
    for ax in eixos:
        ax.xaxis.set_major_formatter(fmt)
        ax.yaxis.set_major_formatter(fmt)


def salvar(plt, fig, pasta: Path, arquivo: str) -> None:
    fig.savefig(pasta / arquivo, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)
    print(f"  gráfico salvo: {arquivo}")


def grafico_ber(plt, linhas: list[dict], pasta: Path, eixo: str) -> None:
    """eixo = 'ebn0_db' ou 'snr_db'. Linhas = teoria; marcadores = simulação."""
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for k, (m, c) in enumerate(ESQUEMAS):
        pts = [l for l in linhas if l["modulacao"] == MODULACOES[m].nome and l["codigo"] == CODIGOS[c].nome]
        x_fino = np.linspace(EBN0_DB[0], EBN0_DB[-1], 200)
        y_fino = [ber_teorica(m, c, e) for e in x_fino]
        if eixo == "snr_db":
            x_fino = [ebn0_para_snr_db(e, eficiencia(m, c)) for e in x_fino]
        ax.plot(x_fino, y_fino, color=CORES[k], linewidth=1.6, zorder=2)
        sim = [(p[eixo], p["ber_simulada"]) for p in pts if p["erros"] > 0]
        # BPSK + NRZ e BPSK + Manchester coincidem em Eb/N0: o marcador maior fica por baixo
        tamanho = 10 if (m, c) == ("bpsk", "nrz") else 6
        ax.plot([s[0] for s in sim], [s[1] for s in sim], linestyle="none", marker=MARCADORES[k],
                markersize=tamanho, color=CORES[k], markeredgecolor="white", markeredgewidth=1,
                label=f"{nome(m, c)} ({curto(eficiencia(m, c))} bit/s/Hz)", zorder=3)
    ax.plot([], [], color=MUDA, linewidth=1.6, label="linhas: teoria · marcadores: simulação")
    ax.set_yscale("log")
    ax.set_ylim(1e-6, 0.5)
    ax.axhline(1e-5, color=MUDA, linewidth=0.8)
    if eixo == "ebn0_db":
        ax.set_title("BER × Eb/N0 – canal AWGN")
        ax.set_xlabel("Eb/N0 (dB) – energia por bit sobre o ruído")
        ax.annotate("BPSK + NRZ e BPSK + Manchester\ntêm a mesma curva", (8, 1.9e-4), xytext=(-14, -30),
                    textcoords="offset points", ha="right", fontsize=9, color=TINTA2,
                    arrowprops=dict(arrowstyle="-", color=MUDA, linewidth=1))
    else:
        ax.set_title("BER × SNR – canal AWGN")
        ax.set_xlabel("SNR = Es/N0 (dB) – energia por símbolo sobre o ruído")
    ax.set_ylabel("BER (taxa de erro de bits)")
    ax.legend(loc="lower left")
    salvar(plt, fig, pasta, f"ber_{'ebn0' if eixo == 'ebn0_db' else 'snr'}.png")


def grafico_constelacoes(plt, rng, pasta: Path, ebn0_db: float = 10) -> None:
    casos = [("bpsk", "nrz"), ("16qam", "nrz"), ("16qam", "manchester")]
    fig, eixos = plt.subplots(1, 3, figsize=(12, 4.4))
    for ax, (m, c) in zip(eixos, casos):
        mod, cod = MODULACOES[m], CODIGOS[c]
        simbolos = mod.modular(cod.codificar(bits_aleatorios(8_000, rng)))
        snr = ebn0_para_snr_db(ebn0_db, eficiencia(m, c))
        recebidos = awgn(simbolos, snr, rng)[:1500]
        ax.scatter(recebidos.real, recebidos.imag, s=4, color=CORES[0], alpha=0.35, linewidths=0)
        ideais = np.unique(np.round(simbolos, 6))
        ax.scatter(ideais.real, ideais.imag, s=40, color=TINTA, marker="x", linewidths=1.5, zorder=3)
        ax.set_title(f"{nome(m, c)}\n{len(ideais)} pontos usados", fontsize=10)
        ax.set_aspect("equal")
        ax.set_xlim(-1.7, 1.7)
        ax.set_ylim(-1.7, 1.7)
        ax.set_xlabel("I (em fase)")
        virgula(ax)
    eixos[0].set_ylabel("Q (em quadratura)")
    fig.suptitle(f"Constelações recebidas com Eb/N0 = {ebn0_db:g} dB (x = símbolo ideal)",
                 x=0.02, ha="left", fontsize=12, fontweight="bold", color=TINTA)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    salvar(plt, fig, pasta, "constelacoes.png")


def grafico_eficiencia(plt, dados: list[tuple], pasta: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    etas = np.linspace(0.05, 5, 300)
    limite = [limite_shannon_ebn0_db(e) for e in etas]
    ax.fill_betweenx(etas, -2, limite, color="#d03b3b", alpha=0.06, linewidth=0)
    ax.plot(limite, etas, color=TINTA, linestyle=(0, (5, 3)), linewidth=1.4)
    # rótulo à direita da linha, paralelo a ela (em η = 3 o limite está em 3,7 dB)
    ax.text(5.0, 2.75, "limite de Shannon", color=TINTA, fontsize=9, rotation=52, rotation_mode="anchor")
    ax.text(-1.5, 4.6, "região impossível\n(à esquerda do limite)", color="#d03b3b", fontsize=9, va="top")
    for m, c, eta, req, _lim in dados:
        k = ESQUEMAS.index((m, c))
        ax.plot(req, eta, marker=MARCADORES[k], markersize=9, linestyle="none", color=CORES[k],
                markeredgecolor="white", markeredgewidth=1.2)
        dy = -11 if (m, c) == ("bpsk", "manchester") else 0
        ax.annotate(f"{nome(m, c)} – {curto(eta)} bit/s/Hz, {br(req, 1)} dB", (req, eta), xytext=(9, dy),
                    textcoords="offset points", va="center", fontsize=9, color=TINTA2,
                    annotation_clip=False)
    ax.set_xlim(-2, 16)
    ax.set_ylim(0, 5)
    ax.set_title("Eficiência espectral × Eb/N0 necessário (BER = 10⁻⁵)")
    ax.set_xlabel("Eb/N0 (dB)")
    ax.set_ylabel("Eficiência espectral (bit/s/Hz)")
    salvar(plt, fig, pasta, "eficiencia_shannon.png")


# ----------------------------------------------------------------------------

def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Experimentos do Trabalho 2: curvas de BER, constelações, "
                                             "eficiência espectral e mensagem de teste")
    ap.add_argument("--rapido", action="store_true", help="menos bits por ponto (teste)")
    ap.add_argument("--pasta", default=str(PASTA / "resultados"), help="pasta das saídas (padrão: resultados/)")
    ap.add_argument("--semente", type=int, default=2026, help="semente do gerador aleatório (padrão: 2026)")
    args = ap.parse_args()

    pasta = Path(args.pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.semente)
    min_erros, max_bits = (50, 2_000_000) if args.rapido else (200, 20_000_000)
    plt = preparar_matplotlib()

    with ExitStack() as pilha:
        log = pilha.enter_context(open(pasta / "log_experimentos.txt", "w", encoding="utf-8"))
        pilha.enter_context(redirect_stdout(Tee(sys.stdout, log)))
        print(f"Semente: {args.semente}{'  (modo rápido)' if args.rapido else ''}\n")
        linhas = curvas_ber(rng, min_erros, max_bits)
        mensagem_teste(rng)
        dados = resumo_eficiencia()
        print("GRÁFICOS")
        grafico_ber(plt, linhas, pasta, "ebn0_db")
        grafico_ber(plt, linhas, pasta, "snr_db")
        grafico_constelacoes(plt, rng, pasta)
        grafico_eficiencia(plt, dados, pasta)

    with open(pasta / "ber.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print(f"\nResultados em: {pasta}")


if __name__ == "__main__":
    main()
