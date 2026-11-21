# Relatório técnico – Sistema de transmissão digital

**Disciplina:** Redes de Computadores: Internetworking, Roteamento e Transmissão – UNISINOS 2026/2
**Aluno:** Matheus Milanezi · **Professor:** Cristiano Bonato Both
**Implementação:** Python 3.14, numpy e matplotlib · instruções de uso no [README](../README.md)

---

## 1. Objetivo

Implementar um sistema completo de transmissão digital, da mensagem ASCII no transmissor até o texto recuperado no receptor, passando por um canal com ruído, e avaliar como a **codificação de canal** e a **modulação** afetam a **taxa de erro de bits (BER)** e a **eficiência espectral** do enlace.

Foram implementados dois códigos de linha (NRZ e Manchester) e duas modulações (BPSK e 16-QAM). As quatro combinações foram simuladas num canal AWGN, com a BER medida comparada à BER teórica de cada esquema.

---

## 2. Arquitetura do sistema

```mermaid
flowchart LR
    subgraph TX["Transmissor"]
        A["Mensagem ASCII"] --> B["Bits<br/>fonte.py"] --> C["Código de linha<br/>codigo_linha.py"] --> D["Modulação<br/>modulacao.py"]
    end
    D --> E["Canal AWGN<br/>canal.py"]
    subgraph RX["Receptor"]
        F["Demodulação<br/>modulacao.py"] --> G["Decodificação<br/>codigo_linha.py"] --> H["Bits → texto<br/>fonte.py"]
    end
    E --> F
    H --> I["BER<br/>metricas.py"]
```

Cada bloco é um módulo Python independente, e o `sistema.py` os encadeia na função `transmitir`. Entre os blocos circulam:

| Entre | O que circula |
|---|---|
| Fonte → código de linha | Bits de informação (0 e 1) |
| Código de linha → modulador | **Chips**: os bits já codificados (1 chip por bit no NRZ, 2 no Manchester) |
| Modulador → canal → demodulador | **Símbolos**: números complexos I + jQ |
| Demodulador → decodificador | Um **valor suave** por chip: positivo = chip provavelmente 1, negativo = provavelmente 0; quanto maior o módulo, maior a confiança |
| Decodificador → fonte | Bits recebidos |

**Banda base equivalente.** A simulação representa cada símbolo pelo seu número complexo (amplitude e fase da portadora), sem gerar a senoide. A portadora não muda a BER num canal AWGN, e essa representação permite simular milhões de bits em segundos. As formas de onda com portadora (ASK, FSK e BPSK) foram estudadas na Atividade 11.

---

## 3. Implementação de cada bloco

### 3.1 Geração de dados (`fonte.py`)

Cada caractere ASCII vira 8 bits, do mais significativo para o menos significativo: `'A'` (65) = `01000001`. Mensagens com caracteres fora do ASCII (acentos) são recusadas com uma mensagem de erro. No receptor, os bits são agrupados de 8 em 8 e convertidos de volta; um byte que o ruído transformou em caractere não imprimível aparece como `·`.

Para as curvas de BER, a fonte gera bits aleatórios equiprováveis, porque cada ponto da curva exige milhões de bits.

### 3.2 Codificação de canal (`codigo_linha.py`)

| Código | Chips por bit | Bit 0 | Bit 1 | Papel no trabalho |
|---|---|---|---|---|
| NRZ | 1 | `0` | `1` | Referência, sem redundância |
| Manchester | 2 | `10` (descida no meio) | `01` (subida no meio) | Transição em todo bit; convenção IEEE 802.3 (aula 13, slide 14), a da Ethernet de 10 Mbit/s |

O Manchester garante uma transição no meio de cada bit, o que permite ao receptor recuperar o relógio, e tem nível médio zero (Atividade 11). O custo é dobrar o número de chips: a mesma informação ocupa o dobro de símbolos, ou seja, o dobro de banda.

**Decodificação por decisão suave.** O decodificador Manchester não decide cada chip separadamente. Ele compara os dois valores suaves do bit: se a segunda metade for maior que a primeira, o bit é 1 (subida). Assim, aproveita a energia dos dois chips.

**Detecção de erros.** Os pares `00` e `11` não existem no Manchester. O decodificador conta quantos pares recebidos, decididos chip a chip, são inválidos. Esse número indica que o canal corrompeu chips, mas é maior que o número de bits errados, porque a decisão suave ainda acerta muitos bits em que só um chip foi corrompido. Ele serve como alarme de canal ruim, não como contagem de erros, e não corrige nada.

### 3.3 Modulação e demodulação (`modulacao.py`)

**BPSK.** Um chip por símbolo: chip 0 → −1 e chip 1 → +1 (fase 180° e 0°, como nos slides 23 e 26 da aula 13). O demodulador devolve a parte real do símbolo recebido como valor suave.

**16-QAM.** Quatro chips por símbolo. Os dois primeiros escolhem o nível do eixo I, e os dois últimos, o do eixo Q, entre os níveis {−3, −1, +1, +3}, em **código de Gray** por eixo:

| Chips | 00 | 01 | 11 | 10 |
|---|---|---|---|---|
| Nível | −3 | −1 | +1 | +3 |

No código de Gray, níveis vizinhos diferem em um único chip. Como o erro mais provável é confundir um símbolo com o vizinho, ele custa um chip, e não dois. A grade é dividida por √10, para que a energia média por símbolo seja 1, igual à do BPSK. Assim, a mesma SNR significa a mesma potência nas duas modulações.

O demodulador da 16-QAM devolve, para cada eixo, dois valores suaves: o primeiro chip é o sinal do valor recebido (positivo ou negativo), e o segundo indica se o valor está mais perto dos níveis internos (±1) ou externos (±3), pelo valor 2 − |y|.

Quando o número de chips não fecha um símbolo, o modulador completa com zeros, e o receptor descarta esse excesso.

### 3.4 Canal AWGN e controle da SNR (`canal.py`)

O canal soma a cada símbolo um ruído gaussiano complexo, branco e aditivo, com variância N0/2 em cada eixo. Como a energia por símbolo é Es = 1, o nível de ruído sai direto da SNR pedida: N0 = 10^(−SNR/10).

O nível de ruído é controlado por **Eb/N0** (energia por bit de informação sobre a densidade de ruído) e convertido para **SNR = Es/N0** (energia por símbolo):

```
SNR (dB) = Eb/N0 (dB) + 10·log10(η),    η = bits de informação por símbolo
```

| Esquema | η (bit/símbolo = bit/s/Hz) | SNR − Eb/N0 |
|---|---|---|
| BPSK + Manchester | 1 chip/símbolo ÷ 2 chips/bit = 0,5 | −3,01 dB |
| BPSK + NRZ | 1 | 0 dB |
| 16-QAM + Manchester | 4 ÷ 2 = 2 | +3,01 dB |
| 16-QAM + NRZ | 4 | +6,02 dB |

O Eb/N0 é o eixo justo para comparar esquemas: ele fixa quanta energia o transmissor gasta **por bit de informação**, qualquer que seja o número de bits por símbolo. O enunciado pede BER × SNR, então os dois gráficos são apresentados.

### 3.5 Cálculo da BER (`metricas.py`)

A BER medida é o número de bits recebidos diferentes dos enviados, dividido pelo total de bits. Cada esquema tem também a BER teórica para o receptor ótimo em AWGN, com g = Eb/N0 em escala linear e Q(x) a probabilidade de uma gaussiana padrão passar de x:

| Esquema | BER teórica |
|---|---|
| BPSK (NRZ ou Manchester) | Q(√(2g)) |
| 16-QAM + NRZ (Gray) | [3·Q(x) + 2·Q(3x) − Q(5x)] / 4, com x = √(0,8·g) |
| 16-QAM + Manchester | Q(√(1,6·g)) (seção 6.3) |

A eficiência espectral é η bit/s/Hz, considerando 1 símbolo por segundo por Hz de banda (limite de Nyquist, Atividade 10). O limite de Shannon dá o menor Eb/N0 com que qualquer sistema de eficiência η pode transmitir sem erros: Eb/N0 ≥ (2^η − 1)/η.

---

## 4. Metodologia de simulação

- **Pontos:** Eb/N0 de 0 a 14 dB, de 1 em 1 dB, para os 4 esquemas.
- **Critério de parada:** em cada ponto, blocos de 1.000.000 de bits aleatórios são transmitidos até juntar **200 erros** ou **20.000.000 de bits**. Com 200 erros, a incerteza estatística da BER fica em torno de ±14 % (2 desvios padrão). Pontos com BER teórica menor que 10⁻⁷ não são simulados, porque exigiriam bilhões de bits.
- **Reprodutibilidade:** semente fixa (2026). Rodar `python experimentos.py` gera exatamente os números deste relatório, em cerca de 25 segundos.
- **Validação:** antes dos experimentos, o `validar.py` faz 27 verificações (seção 7).

---

## 5. Resultados

### 5.1 BER × Eb/N0

![BER × Eb/N0](../resultados/ber_ebn0.png)

As simulações (marcadores) ficaram sobre as curvas teóricas (linhas) nos 4 esquemas. Alguns pontos (tabela completa em [`log_experimentos.txt`](../resultados/log_experimentos.txt)):

| Eb/N0 | BPSK + NRZ | BPSK + Manchester | 16-QAM + NRZ | 16-QAM + Manchester |
|---|---|---|---|---|
| 0 dB | 7,92·10⁻² | 7,85·10⁻² | 1,41·10⁻¹ | 1,03·10⁻¹ |
| 4 dB | 1,27·10⁻² | 1,26·10⁻² | 5,87·10⁻² | 2,24·10⁻² |
| 8 dB | 1,87·10⁻⁴ | 1,83·10⁻⁴ | 9,24·10⁻³ | 7,89·10⁻⁴ |
| 10 dB | 4,35·10⁻⁶ | 3,60·10⁻⁶ | 1,74·10⁻³ | 2,91·10⁻⁵ |
| 12 dB | – | – | 1,41·10⁻⁴ | 2,00·10⁻⁷ |
| 14 dB | – | – | 3,00·10⁻⁶ | – |

Eb/N0 necessário para BER = 10⁻⁵ (pela teoria, confirmada pelas simulações vizinhas):

| Esquema | Eb/N0 para 10⁻⁵ |
|---|---|
| BPSK + NRZ | **9,59 dB** |
| BPSK + Manchester | **9,59 dB** |
| 16-QAM + Manchester | **10,56 dB** |
| 16-QAM + NRZ | **13,43 dB** |

### 5.2 BER × SNR

![BER × SNR](../resultados/ber_snr.png)

As mesmas curvas, deslocadas horizontalmente de 10·log10(η). Para BER = 10⁻⁵: BPSK + Manchester 6,58 dB, BPSK + NRZ 9,59 dB, 16-QAM + Manchester 13,57 dB e 16-QAM + NRZ 19,45 dB.

### 5.3 Constelações recebidas

![Constelações](../resultados/constelacoes.png)

Com Eb/N0 = 10 dB, as nuvens de símbolos recebidos ficam em torno dos pontos ideais. O BPSK usa 2 pontos e a 16-QAM com NRZ usa os 16. A 16-QAM com Manchester usa **só 4 dos 16 pontos**, explicado na seção 6.3.

### 5.4 Mensagem de teste

A mensagem `"Redes de Computadores - UNISINOS 2026"` (37 caracteres = 296 bits) foi transmitida nos 4 esquemas:

| Esquema | 2 dB | 6 dB | 10 dB |
|---|---|---|---|
| BPSK + NRZ | ``RE`es·d% C·mp}taeorec - UNISInNS 202·`` (12 bits errados) | sem erros | sem erros |
| BPSK + Manchester | ``·%deg"d% Aompup·dores , ]·IS·NO· 202'`` (16) | `...UNISINOS 0026` (1) | sem erros |
| 16-QAM + NRZ | ``·gdeq!de So-·uTa`·rew i UNI··JNS r026`` (20) | ``Redes de C·9putadoves -`UOIsI·OS 2026`` (9) | sem erros |
| 16-QAM + Manchester | `Redes fe CompU·ador%s - ·OI·Ik^r 2027` (17) | `Redes de Computadords...` (1) | sem erros |

Os números de erros batem com a BER esperada: a 6 dB, a teoria prevê 2,8·10⁻² × 296 ≈ 8 bits errados na 16-QAM + NRZ (foram 9) e 2,4·10⁻³ × 296 ≈ 0,7 nos BPSK (foram 0 e 1).

### 5.5 Eficiência espectral × limite de Shannon

![Eficiência espectral](../resultados/eficiencia_shannon.png)

| Esquema | Eficiência | Eb/N0 para 10⁻⁵ | Limite de Shannon | Distância ao limite |
|---|---|---|---|---|
| BPSK + Manchester | 0,5 bit/s/Hz | 9,59 dB | −0,82 dB | 10,41 dB |
| BPSK + NRZ | 1 bit/s/Hz | 9,59 dB | 0,00 dB | 9,59 dB |
| 16-QAM + Manchester | 2 bit/s/Hz | 10,56 dB | 1,76 dB | 8,80 dB |
| 16-QAM + NRZ | 4 bit/s/Hz | 13,43 dB | 5,74 dB | 7,69 dB |

---

## 6. Análise

### 6.1 Comparação entre as modulações: BPSK × 16-QAM

Com o mesmo código de linha (NRZ), a 16-QAM precisa de **3,84 dB a mais de Eb/N0** que o BPSK para a mesma BER de 10⁻⁵ (13,43 contra 9,59 dB), mas transmite **4 vezes mais bits na mesma banda** (4 contra 1 bit/s/Hz).

O motivo está nas constelações: o BPSK tem 2 pontos, a uma distância de 2 entre si. A 16-QAM tem 16 pontos com a mesma energia média, então os vizinhos ficam a 2/√10 ≈ 0,63, cerca de 3 vezes mais perto. Para o ruído levar um símbolo ao vizinho, basta um desvio bem menor. Em termos de SNR, a diferença é ainda maior (19,45 contra 9,59 dB para 10⁻⁵, quase 10 dB), porque cada símbolo da 16-QAM carrega 4 bits.

É a troca entre **potência e banda**: o BPSK é a escolha para enlaces com pouca potência e banda sobrando (por exemplo, satélites e sondas espaciais); a 16-QAM, para enlaces com boa SNR e banda cara (Wi-Fi, 4G e 5G mudam de modulação conforme a qualidade do sinal).

### 6.2 Impacto da codificação de canal: NRZ × Manchester

**No BPSK, o Manchester não muda a BER em função de Eb/N0**: as duas curvas coincidem (9,59 dB para 10⁻⁵). Cada bit é transmitido como dois chips de sinais opostos (`01` ou `10`), e o decodificador compara as duas metades. É o mesmo que transmitir um único símbolo BPSK com a energia dos dois chips somada. A energia por bit é a mesma, e a BER também.

**O custo é a eficiência:** com 2 chips por bit, o Manchester ocupa o **dobro da banda** (0,5 contra 1 bit/s/Hz). No gráfico BER × SNR, o BPSK + Manchester parece 3 dB melhor, mas isso é efeito do eixo: cada bit usa 2 símbolos, então para a mesma SNR por símbolo ele recebe o dobro de energia por bit, pagando com o dobro do tempo e da banda. **Por isso a comparação entre esquemas foi feita em Eb/N0.**

Os ganhos do Manchester não aparecem na BER deste simulador, porque ele supõe o relógio do receptor perfeito:

- **sincronismo:** uma transição por bit permite recuperar o relógio, mesmo em longas sequências de bits iguais (Atividade 11);
- **nível médio zero:** sem componente DC, o sinal passa por transformadores e acopladores;
- **detecção de erros:** os pares inválidos denunciam que o canal está corrompendo chips (seção 3.2), mas sem corrigir nada.

O Manchester é um código de **linha**, e não um código corretor de erros. Para melhorar a BER com redundância seria preciso um código corretor (FEC), como o Hamming da Atividade 8.

### 6.3 Um caso não previsto: 16-QAM + Manchester usa só 4 pontos

Na 16-QAM, os 2 chips de cada bit Manchester caem sempre no mesmo eixo e formam um nível: o par `01` (bit 1) vira o nível −1, e o par `10` (bit 0) vira +3. Os pares `00` e `11` nunca aparecem, então os níveis −3 e +1 nunca são usados, e a constelação encolhe para **4 pontos** ({−1, +3} em I × {−1, +3} em Q), como se vê na seção 5.3.

O resultado é um esquema de 2 bits por símbolo (um por eixo), com BER = Q(√(1,6·Eb/N0)) e 10,56 dB para 10⁻⁵. Ele é melhor que a 16-QAM + NRZ em Eb/N0, mas pior que o BPSK, por um motivo visível na constelação: os 4 pontos não estão centrados na origem. O centro deles fica em (1, 1)/√10, e 20 % da energia de cada símbolo é gasta nesse deslocamento, que não carrega informação. Os 80 % restantes correspondem a 10·log10(1/0,8) = **0,97 dB**, exatamente a distância entre 10,56 e 9,59 dB.

Comparação teórica, fora da simulação: uma QPSK (4 pontos centrados na origem) também tem 2 bit/s/Hz e a BER do BPSK, Q(√(2·Eb/N0)), com 9,59 dB para 10⁻⁵. Ou seja, a 16-QAM + Manchester entrega a eficiência da QPSK com 0,97 dB de desperdício. A combinação funciona, mas é um exemplo de que a codificação de linha e a modulação precisam ser escolhidas juntas.

### 6.4 Impacto da BER na comunicação

A BER diz quantos bits chegam errados, mas o efeito para o usuário depende do tamanho da unidade de informação. Um caractere ASCII tem 8 bits e se perde se qualquer um deles errar:

| BER | Probabilidade de um caractere errado | Em média |
|---|---|---|
| 10⁻² | 7,7 % | 1 a cada 13 caracteres |
| 10⁻³ | 0,8 % | 1 a cada 125 caracteres |
| 10⁻⁵ | 0,008 % | 1 a cada 12.500 caracteres |

A mensagem de teste mostra isso: a 2 dB (BER de 3·10⁻² a 1·10⁻¹), o texto fica ilegível em todos os esquemas; a 10 dB, chega intacto em todos. Num pacote de 1.500 bytes (12.000 bits, o máximo da Ethernet), uma BER de 10⁻⁵ já corrompe cerca de 11 % dos pacotes, que precisariam ser retransmitidos. Por isso, enlaces reais usam códigos corretores e detectores de erro (CRC) além da modulação.

### 6.5 Eficiência do sistema

Nenhum esquema chega perto do limite de Shannon: a distância vai de 7,7 a 10,4 dB (seção 5.5), porque nenhum usa código corretor de erros. A 16-QAM + NRZ é a que mais se aproxima, mesmo exigindo o maior Eb/N0: modulações de ordem mais alta aproveitam melhor um canal com boa SNR. O BPSK + Manchester é o mais distante: gasta o mesmo Eb/N0 que o BPSK + NRZ com metade da eficiência.

Resumindo as escolhas:

| Se o enlace tem… | Melhor escolha entre as testadas | Por quê |
|---|---|---|
| Pouca potência (SNR baixa) | BPSK + NRZ | Menor Eb/N0 (9,59 dB), 1 bit/s/Hz |
| Banda escassa e boa SNR | 16-QAM + NRZ | 4 bit/s/Hz, mais perto do limite de Shannon |
| Necessidade de recuperar o relógio pelo próprio sinal | BPSK + Manchester | Mesma BER do NRZ, transição em todo bit, ao custo de dobrar a banda |

---

## 7. Validação

O `validar.py` confere a implementação antes dos experimentos. As 27 verificações passaram:

| Grupo | Verificações |
|---|---|
| Fonte | `'A'` = 01000001; texto → bits → texto volta igual; mensagem com acento é recusada |
| Código de linha | Manchester: bits 1 0 → chips 01 10; par inválido 11 é detectado |
| Modulação | Energia média por símbolo = 1 (BPSK 1,0000; 16-QAM 0,9999); 16 pontos distintos; vizinhos diferem em um chip (Gray) |
| Canal | SNR medida no ruído gerado = 10,001 dB para 10 dB pedidos |
| Cadeia sem ruído | BER = 0 nos 4 esquemas, inclusive com 1, 7 e 1.001 bits (que não fecham um símbolo) |
| BER simulada × teórica | 12/12 dentro de 4 desvios padrão (4 esquemas × 0, 4 e 8 dB, 2.000.000 de bits cada) |
| Constatação | A 16-QAM + Manchester usa só 4 dos 16 pontos |

---

## 8. Limitações

- **Sincronismo ideal:** o receptor conhece o início de cada símbolo e a fase da portadora. Por isso o ganho de sincronismo do Manchester não aparece na BER.
- **Banda base equivalente:** sem portadora e sem formatação de pulso. A eficiência espectral supõe 1 símbolo/s por Hz (Nyquist); com pulsos reais (cosseno levantado), a banda é um pouco maior.
- **Só ruído AWGN:** ruído em rajada, desvanecimento e interferência não foram simulados.
- **Sem código corretor de erros:** a codificação de canal implementada é de linha; ela não corrige erros.
- **Contagem de pares inválidos:** é feita chip a chip e acusa mais pares que bits errados (seção 3.2); na 16-QAM, usa os limiares da grade completa e não é uma medida de erro.

---

## 9. Conclusão

O sistema implementa a cadeia completa pedida (ASCII → código de linha → modulação → AWGN → demodulação → decodificação → BER), e as BERs simuladas coincidem com as teóricas nos 4 esquemas, de 0 a 14 dB.

Os resultados mostram as duas trocas centrais de um enlace digital. A **modulação** troca potência por banda: a 16-QAM transmite 4 vezes mais bits por Hz que o BPSK, ao custo de 3,84 dB a mais de Eb/N0. A **codificação de linha** troca banda por propriedades do sinal: o Manchester não muda a BER do BPSK, mas dobra a banda em troca de sincronismo e nível médio zero. Combinar os dois sem cuidado tem custo, como mostrou a 16-QAM + Manchester, que usa só 4 pontos e perde 0,97 dB para uma QPSK de mesma eficiência. Como nenhum esquema usa código corretor, todos ficam a 7,7 dB ou mais do limite de Shannon.

---

## 10. Uso de Inteligência Artificial

**Ferramenta:** Claude (Anthropic), via Claude Code.

**Etapas em que ajudou:** planejamento da arquitetura e escolha das técnicas; escrita dos módulos, do `validar.py` e do `experimentos.py`; previsão dos resultados antes de rodar; redação do README e deste relatório a partir das saídas reais.

**Como os resultados foram verificados:** as BERs simuladas foram comparadas com as fórmulas teóricas em todos os pontos; o `validar.py` confere cada bloco isoladamente; e a execução oficial foi feita por mim, com semente fixa, de modo que qualquer pessoa obtém os mesmos números.

**Previsões confirmadas:** Eb/N0 de ~9,6 dB (BPSK) e ~13,4 dB (16-QAM + NRZ) para BER = 10⁻⁵; mesma curva para BPSK + NRZ e BPSK + Manchester em Eb/N0.

**Sugestões corrigidas pela validação:**

- A IA havia previsto que as 4 combinações se comportariam como as modulações "puras". A verificação de pontos da constelação mostrou que a 16-QAM + Manchester usa só 4 dos 16 pontos, o que levou à análise da seção 6.3 e à fórmula Q(√(1,6·Eb/N0)), depois confirmada pela simulação.
- A contagem de pares Manchester inválidos foi pensada como medida de erros. Os testes mostraram que ela acusa bem mais pares do que bits errados (por exemplo, 41 pares para 5 bits errados no BPSK + Manchester a 2 dB), e ela passou a ser apresentada como alarme de canal ruim, e não como contagem de erros.

---

## Referências

- BOTH, C. B. *Redes de Computadores: Internetworking, Roteamento e Transmissão*. Notas de aula 10 a 14 (meios de transmissão, capacidade de canais, códigos de linha, modulação e quantização). UNISINOS, 2026.
- HAYKIN, S. *Communication Systems*. 4. ed. New York: Wiley, 2001.
- PROAKIS, J. G.; SALEHI, M. *Digital Communications*. 5. ed. New York: McGraw-Hill, 2008.
- IEEE. *IEEE 802.3 – Standard for Ethernet* (codificação Manchester do 10BASE-T).
