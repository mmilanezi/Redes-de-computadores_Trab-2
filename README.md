# Trabalho 2 – Sistema de transmissão digital

Redes de Computadores: Internetworking, Roteamento e Transmissão – UNISINOS 2026/2
Aluno: Matheus Milanezi · Professor: Cristiano Bonato Both

Simulação de um enlace digital completo, do texto digitado até o texto recebido, passando por um canal com ruído:

```mermaid
flowchart LR
    A["Mensagem ASCII"] --> B["Bits"] --> C["Código de linha<br/>NRZ ou Manchester"] --> D["Modulação<br/>BPSK ou 16-QAM"]
    D --> E["Canal AWGN<br/>(SNR controlada)"]
    E --> F["Demodulação"] --> G["Decodificação"] --> H["Bits recebidos<br/>→ texto"]
    H --> I["BER"]
```

O programa compara 4 esquemas (2 modulações × 2 códigos de linha), mede a taxa de erro de bits (BER) em função da SNR e compara a medida com a fórmula teórica de cada esquema.

| Documento | Conteúdo |
|---|---|
| Este README | Como instalar, rodar e ler os resultados |
| [`docs/relatorio.md`](docs/relatorio.md) | Relatório técnico: funcionamento de cada bloco, resultados e análise |
| [`resultados/`](resultados/) | Logs e gráficos da execução oficial |
| Vídeo de demonstração | *(link do YouTube)* |

---

## 1. Instalação

Requisitos: **Python 3.10 ou mais novo** (testado com 3.14), com as bibliotecas `numpy` e `matplotlib`.

```bash
git clone https://github.com/mmilanezi/Redes-de-computadores_Trab-2.git
cd Redes-de-computadores_Trab-2
pip install -r requirements.txt
```

Opcionalmente, num ambiente virtual: `python -m venv .venv`, ative-o (`.venv\Scripts\activate` no Windows, `source .venv/bin/activate` no Linux/macOS) e rode o `pip install`.

Todos os comandos abaixo são executados **dentro da pasta do repositório**.

---

## 2. Uso rápido

| Quero… | Comando | Tempo |
|---|---|---|
| Conferir se tudo funciona | `python validar.py` | ~5 s |
| Transmitir uma mensagem minha | `python sistema.py "minha mensagem" --modulacao 16qam --codigo manchester --ebn0 6` | instantâneo |
| Gerar todas as curvas, gráficos e logs | `python experimentos.py` | ~25 s |

### 2.1 Validar a instalação – `validar.py`

```bash
python validar.py
```

Roda 27 verificações: cada bloco isolado (ASCII, Manchester, energia das constelações, código de Gray, nível do ruído), a cadeia completa sem ruído (tem de dar BER = 0) e a BER simulada contra a teórica em 0, 4 e 8 dB. A última linha deve ser:

```
Resultado: 27/27 verificações OK
```

### 2.2 Transmitir uma mensagem – `sistema.py`

```bash
python sistema.py "MENSAGEM" [--modulacao bpsk|16qam] [--codigo nrz|manchester] [--ebn0 DB] [--semente N]
```

| Opção | Significado | Padrão |
|---|---|---|
| `MENSAGEM` | Texto ASCII (sem acentos), entre aspas se tiver espaços | obrigatório |
| `--modulacao` | `bpsk` ou `16qam` | `bpsk` |
| `--codigo` | Código de linha: `nrz` ou `manchester` | `nrz` |
| `--ebn0` | Nível de ruído, em Eb/N0 (dB). **Sem esta opção, o canal não tem ruído.** Quanto menor o valor, mais ruído | sem ruído |
| `--semente` | Semente do ruído. A mesma semente repete exatamente o mesmo resultado | `2026` |

Exemplo sem ruído (a mensagem chega intacta):

```
> python sistema.py "Ola, mundo!"
Esquema   : BPSK + NRZ (1 bit/s/Hz)
Canal     : sem ruído
Enviado   : Ola, mundo!
Recebido  : Ola, mundo!
Bits      : 88 em 88 símbolos; 0 errados (BER = 0,00e+00)
```

Exemplo com ruído:

```
> python sistema.py "Redes de Computadores" --modulacao 16qam --codigo manchester --ebn0 6
Esquema   : 16-QAM + Manchester (2 bit/s/Hz)
Canal     : AWGN, Eb/N0 = 6 dB (SNR = 9,01 dB)
Enviado   : Redes de Computadores
Recebido  : Redes de ComPutadore3
Bits      : 168 em 84 símbolos; 2 errados (BER = 1,19e-02)
Detecção  : 26 pares Manchester inválidos (chips corrompidos; não é o número de bits errados)
```

Como ler a saída:

- **Esquema:** modulação + código de linha, e a eficiência espectral (bits de informação por segundo por Hz de banda).
- **Canal:** o Eb/N0 pedido e a SNR correspondente (seção 4).
- **Recebido:** o texto remontado no receptor. Bytes que viraram caracteres não imprimíveis aparecem como `·`.
- **Bits:** quantos bits foram enviados, em quantos símbolos, quantos chegaram errados e a BER (errados ÷ enviados). Cada caractere tem 8 bits.
- **Detecção** (só no Manchester): pares de chips `00` ou `11`, que não existem no código e por isso denunciam ruído. O número é maior que o de bits errados, porque o decodificador compara as duas metades de cada bit e ainda acerta muitos bits em que um dos chips foi corrompido.

Mensagens com acento são recusadas, porque o ASCII só tem 128 caracteres:

```
> python sistema.py "Transmissão"
Erro: a mensagem deve ser ASCII (sem acentos); encontrado: ã
```

### 2.3 Gerar os experimentos – `experimentos.py`

```bash
python experimentos.py [--rapido] [--pasta DIR] [--semente N]
```

| Opção | Significado |
|---|---|
| `--rapido` | Menos bits por ponto, para um teste rápido (resultados menos precisos) |
| `--pasta DIR` | Grava as saídas em outra pasta (padrão: `resultados/`) |
| `--semente N` | Semente do gerador aleatório (padrão: 2026; com ela, os resultados são idênticos aos publicados) |

O programa:

1. Simula os 4 esquemas com Eb/N0 de 0 a 14 dB. Cada ponto transmite blocos de 1.000.000 de bits aleatórios até juntar 200 erros ou 20.000.000 de bits. Pontos com BER teórica abaixo de 10⁻⁷ não são simulados, porque exigiriam bilhões de bits.
2. Transmite a mensagem `"Redes de Computadores - UNISINOS 2026"` com 2, 6 e 10 dB em cada esquema.
3. Calcula a eficiência espectral e o Eb/N0 necessário para BER = 10⁻⁵, comparando com o limite de Shannon.
4. Gera os gráficos e grava os logs.

---

## 3. Saídas (`resultados/`)

| Arquivo | Conteúdo |
|---|---|
| `log_experimentos.txt` | Tudo o que o programa imprimiu: tabelas de BER, mensagem de teste e eficiência |
| `ber.csv` | Um ponto por linha: `modulacao, codigo, ebn0_db, snr_db, bits, erros, ber_simulada, ber_teorica` (ponto decimal, para abrir em planilhas ou outros programas) |
| `ber_ebn0.png` | BER × Eb/N0 dos 4 esquemas: simulação (marcadores) e teoria (linhas) |
| `ber_snr.png` | BER × SNR, o mesmo gráfico com a SNR no eixo horizontal |
| `constelacoes.png` | Símbolos recebidos com Eb/N0 = 10 dB, sobre os símbolos ideais |
| `eficiencia_shannon.png` | Eficiência espectral × Eb/N0 necessário, com o limite de Shannon |

Resumo dos resultados (detalhes e análise no [relatório](docs/relatorio.md)):

| Esquema | Eficiência | Eb/N0 para BER = 10⁻⁵ | SNR para BER = 10⁻⁵ |
|---|---|---|---|
| BPSK + NRZ | 1 bit/s/Hz | 9,59 dB | 9,59 dB |
| BPSK + Manchester | 0,5 bit/s/Hz | 9,59 dB | 6,58 dB |
| 16-QAM + NRZ | 4 bit/s/Hz | 13,43 dB | 19,45 dB |
| 16-QAM + Manchester | 2 bit/s/Hz | 10,56 dB | 13,57 dB |

![BER × Eb/N0](resultados/ber_ebn0.png)

---

## 4. Convenções e parâmetros

| Bloco | Convenção |
|---|---|
| Fonte | Cada caractere ASCII vira 8 bits, do mais significativo para o menos significativo (`'A'` = `01000001`) |
| NRZ | 1 chip por bit: bit 0 → chip 0, bit 1 → chip 1 |
| Manchester | 2 chips por bit, convenção IEEE 802.3 (aula 13, slide 14): bit 0 → `10` (descida no meio), bit 1 → `01` (subida no meio) |
| BPSK | 1 chip por símbolo: chip 0 → −1, chip 1 → +1 |
| 16-QAM | 4 chips por símbolo: os 2 primeiros escolhem o nível de I, os 2 últimos o de Q, em código de Gray (`00` → −3, `01` → −1, `11` → +1, `10` → +3), com a constelação normalizada para energia média 1 |
| Canal | AWGN (ruído branco gaussiano aditivo), complexo, com potência N0 |
| Receptor | Decisão pelo símbolo mais próximo; o Manchester compara as duas metades de cada bit |

**SNR e Eb/N0.** A SNR (Es/N0) mede a energia de um **símbolo** em relação ao ruído. O Eb/N0 mede a energia de um **bit de informação**. Como cada esquema carrega um número diferente de bits por símbolo, o Eb/N0 é a medida justa para compará-los. As duas se relacionam por:

```
SNR (dB) = Eb/N0 (dB) + 10·log10(bits de informação por símbolo)
```

| Esquema | Bits de informação por símbolo | SNR − Eb/N0 |
|---|---|---|
| BPSK + Manchester | 0,5 | −3,01 dB |
| BPSK + NRZ | 1 | 0 dB |
| 16-QAM + Manchester | 2 | +3,01 dB |
| 16-QAM + NRZ | 4 | +6,02 dB |

A simulação é feita em **banda base equivalente**: cada símbolo é um número complexo (I + jQ), sem gerar a senoide da portadora. Isso não muda a BER e permite simular milhões de bits em segundos. A eficiência espectral considera 1 símbolo por segundo por Hz de banda (limite de Nyquist).

---

## 5. Estrutura do código

| Arquivo | Etapa da cadeia |
|---|---|
| [`fonte.py`](fonte.py) | Geração de dados: ASCII ↔ bits e bits aleatórios |
| [`codigo_linha.py`](codigo_linha.py) | Codificação de canal: NRZ e Manchester (codificar, decodificar e detectar pares inválidos) |
| [`modulacao.py`](modulacao.py) | Modulação e demodulação: BPSK e 16-QAM |
| [`canal.py`](canal.py) | Canal AWGN e conversão Eb/N0 ↔ SNR |
| [`metricas.py`](metricas.py) | BER medida, BER teórica, eficiência espectral e limite de Shannon |
| [`sistema.py`](sistema.py) | Liga os blocos (`transmitir`) e transmite uma mensagem pela linha de comando |
| [`experimentos.py`](experimentos.py) | Curvas de BER, mensagem de teste, eficiência, gráficos e logs |
| [`validar.py`](validar.py) | Verificações automáticas de cada bloco e da cadeia |
| [`formato.py`](formato.py) | Números no formato brasileiro nos logs e gráficos |

Para acrescentar uma modulação ou um código de linha, basta escrever as funções de ida e volta e registrá-las no dicionário `MODULACOES` (em `modulacao.py`) ou `CODIGOS` (em `codigo_linha.py`). O `sistema.py`, o `validar.py` e as opções da linha de comando passam a aceitá-la. Os experimentos usam a lista `ESQUEMAS` de `experimentos.py`, e as curvas teóricas ficam em `ber_teorica` (`metricas.py`).

---

## 6. Vídeo

Demonstração da execução e dos resultados (até 5 min): *(link do YouTube)*
