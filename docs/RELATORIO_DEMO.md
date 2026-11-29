# GridScope — relatório do demo de ligação solar em B122

## Resumo executivo

O GridScope demonstra como a carga, a injeção solar, o despacho e a abertura de ramos afetam as tensões e o carregamento numa rede de transporte. O recorte de 15 barramentos permite explorar o unifilar e os cálculos. O estudo de ligação usa os 304 barramentos do modelo de teste ATTEST e compara a rede intacta com cinco saídas selecionadas.

No caso publicado, com limites de inverno, 600 MW com redespacho ficam dentro dos limites na rede intacta. As três saídas dos transformadores entre B83 e B122 provocam sobrecargas. A redução para 475 MW passa nas seis topologias testadas nesse caso. Na série horária de inverno, a mesma redução deixa sobrecargas em **7 das 24 horas**, entre as 00:00 e as 06:00. A capacidade de ligação admissível ao longo do ano permanece por determinar.

## 1. Dados e modos de trabalho

| Modo | Rede e condições | Verificações |
| --- | --- | --- |
| Modelação | Recorte de 15 barramentos, 13 linhas e 15 transformadores, com tensões nominais de 63, 220 e 400 kV. Limites térmicos de verão. | Fluxo AC, tensão, carregamento, 28 saídas individuais de ramos e varredura de geração solar. |
| Ligação em B122 | Rede de 304 barramentos, 352 linhas e 205 transformadores. Caso publicado ou um conjunto de 24 pontos horários. Limites de inverno por defeito. | Fluxo AC, tensão, carregamento e limites P/Q de geração. Rede intacta, três saídas de transformador e duas saídas de linha. |
| Referências em linha de comandos | IEEE 14 barramentos, recorte rural português de 14 barramentos e rede rural portuguesa de 103 barramentos. | Exemplos de validação e comparação de topologias e fluxos. |

O caso `PT_Tx_2020` é um modelo anonimizado preparado pelo INESC TEC no projeto ATTEST com informação pública e parâmetros estimados. O ficheiro MATPOWER contém o caso de ponta de inverno de 2019. O ficheiro Excel contém 24 pontos horários de carga P/Q, estado e despacho dos geradores, referências de tensão e relações dos transformadores para esse dia. O importador preserva os identificadores dos barramentos e usa a posição original, a partir de 1, para os identificadores de ramos e grupos geradores. O arquivo original tem o MD5 `98eed6ec0b39eb77915be4e08403ac4e` e licença CC BY 4.0. [Dados de transporte ATTEST](https://doi.org/10.25747/gna2-mw65) · [Metodologia de importação](ENGINEERING_METHODOLOGY.md)

```mermaid
flowchart LR
    B239[B239 · Unidade 255] ---|Linha 282| B100[B100]
    B240[B240 · Unidade 256] ---|Linha 283| B100
    B100 ---|Linha 233| B83[B83]
    B83 ---|Trafo 538 · 170 MVA| B122[B122 · Injeção solar]
    B83 ---|Trafo 539 · 170 MVA| B122
    B83 ---|Trafo 540 · 170 MVA| B122
```

O diagrama acima representa os ramos relevantes do roteiro. O estudo conserva todos os restantes ramos do caso completo.

## 2. Método elétrico e critérios

1. **Ponto de operação.** A carga usa potência ativa e reativa constante. O fator de carga multiplica ambas, mantendo a proporção de base. O solar injeta P em B122 com Q igual a zero. Nos pontos horários, a rede carrega a procura, o despacho e o estado das unidades, os ajustes de tensão e as relações dos transformadores do ficheiro de origem.
2. **Fluxo AC.** O pandapower resolve a rede trifásica equilibrada por Newton–Raphson usando inicialização DC, ângulos de tensão e transformadores com equivalente π. A equação nos barramentos é $S_i = V_i \overline{(YV)_i}$. B239 é a referência da rede intacta. A referência fixa a magnitude e o ângulo de tensão e absorve o resíduo de potência. Nos barramentos PV, os geradores em serviço regulam a tensão até aos limites reativos aplicáveis no estudo completo. Nos PQ, especificam-se P e Q.
3. **Validação numérica.** A aplicação verifica a conectividade antes do cálculo e publica resultados elétricos quando o fluxo converge, os valores são finitos e os resíduos globais são inferiores ou iguais a `1e-5` MW e MVAr. A classificação dentro dos limites requer cobertura completa dos limites verificados e ausência de violações. Um barramento sem referência identifica uma limitação do modelo de fluxo para essa topologia.
4. **Tensão e corrente.** Os limites de tensão ATTEST são de 0,95 a 1,05 p.u. Nas linhas, o carregamento compara a maior corrente de terminal com a corrente nominal derivada da classificação publicada. Nos transformadores, compara as correntes de ambos os enrolamentos com os limites nas respetivas tensões nominais. As opções inverno, primavera e verão correspondem a `RateC`, `RateB` e `RateA`. O cenário conserva a impedância elétrica do ramo quando se muda de estação.
5. **Geração.** O estudo completo compara P e Q calculados de cada unidade em serviço com os limites publicados. O redespacho preventivo reduz o P das centrais a carvão e gás em proporção à margem acima do seu mínimo e até essa margem. Para 600 MW e 475 MW, o ajustamento preventivo procura compensar a injeção selecionada. A redução de 125 MW refere-se à diferença entre os dois cenários de injeção.

### Aberturas #282 e #283

As linhas ligam B100 a dois barramentos de geração com uma única ligação em serviço. Para a #282, desliga-se B239 e a unidade #255. Para a #283, desliga-se B240 e a unidade #256. O código verifica primeiro se o barramento ficou isolado e se não tem cargas, shunts ou geração PQ em serviço. Esse controlo mantém por verificar outras ilhas que exijam um modelo próprio.

O estudo mede a potência da unidade no fluxo AC imediatamente anterior à saída. O programa ajusta as unidades de carvão, gás e hídrica de albufeira em serviço em proporção às margens disponíveis, dentro dos limites publicados. O sinal do ajuste acompanha a produção ou a absorção que saiu do sistema. Quando B239 sai, a referência passa para a unidade elegível com maior margem bidirecional após o ajuste. A referência fecha o resíduo de balanço e é também verificada contra os seus limites P/Q.

O registo apresenta a potência por atribuir após o ajuste programado. Por exemplo, às 00:00, a 0 MW, a abertura #282 retira 333,92 MW e o ajuste programado distribui 206,00 MW. O resíduo antes da correção das perdas é de 127,92 MW. O fluxo diagnóstico converge com uma sobrecarga e P acima do limite da nova referência, pelo que a topologia é classificada com violações. A análise avalia este reequilíbrio estático sob as hipóteses de despacho descritas.

## 3. Resultados reproduzidos

### Recorte interativo de 15 barramentos

- Com 0 MW solares e 663,077 MW de carga, a rede intacta tem 1,710 MW de perdas ativas nos ramos e zero violações de tensão ou carregamento. Das 28 saídas individuais, 26 convergem dentro dos limites e duas deixam barramentos sem referência no recorte.
- Na abertura do #538, com 600 MW solares e carga de base, os transformadores #539 e #540 atingem 106,14% e 105,42%. Na rede intacta a 60% da carga, os mesmos 600 MW fazem a linha #282 chegar a 108,75%.
- A varredura de demonstração usa amostras de 50 MW e termina no primeiro ponto crítico. Os valores entre amostras ficam por verificar.

| Carga do recorte | Topologia | Última amostra dentro dos limites | Primeira amostra crítica |
| --- | --- | ---: | ---: |
| 397,8 MW | Intacta | 550 MW | 600 MW |
| 397,8 MW | #538 aberto | 450 MW | 500 MW |
| 663,1 MW | Intacta | 750 MW | 800 MW |
| 663,1 MW | #538 aberto | 550 MW | 600 MW |

### Rede completa no caso publicado

| Injeção em B122 | Despacho preventivo | Topologias dentro dos limites | Topologias com violações |
| --- | --- | ---: | ---: |
| 0 MW | Fixo | 6 de 6 | 0 |
| 600 MW | Fixo | 1 de 6 | 5 |
| 600 MW | Com redespacho | 3 de 6 | 3 |
| 475 MW | Com redespacho | 6 de 6 | 0 |

Com 8 482,001 MW de carga e a rede intacta, a injeção de 600 MW com despacho fixo faz B239 absorver 352,69 MW, face a um mínimo publicado de geração de 235,20 MW. Com redespacho, B239 gera 236,89 MW. Entre as saídas testadas nesse cenário, o pior carregamento é de 106,14% no transformador #539, com o #538 aberto. A 475 MW, as duas saídas que desligam geração também ficam dentro dos limites sob o modelo de reequilíbrio adotado.

### Série de 24 horas

Cada estação compreende 432 cálculos, com 24 horas, três injeções e seis topologias. Todas as topologias convergiram para inverno e verão. A coluna de novas violações conta horas em que aparece pelo menos um equipamento a violar um limite que respeitava a 0 MW, na mesma hora, topologia e estação.

| Solar | Inverno, horas com violações | Verão, horas com violações | Horas com novas violações em ambas as estações |
| --- | ---: | ---: | ---: |
| 0 MW | 7 de 24 | 14 de 24 | 0 de 24 |
| 475 MW, com redespacho | 7 de 24 | 13 de 24 | 7 de 24 |
| 600 MW, com redespacho | 24 de 24 | 24 de 24 | 24 de 24 |

- **Caso de 0 MW.** As sete horas com violações no inverno estão associadas à saída #282 e ao reequilíbrio da geração. Às 08:00, em rede intacta, a linha #42 carrega a 136,66% no verão e a 92,81% no inverno. A diferença resulta dos limites de 91 e 134 MVA usados para derivar as correntes nominais.
- **Caso de 475 MW.** No inverno, 123 das 144 topologias horárias passam e 21 têm violações. Com o #538 aberto, o #539 chega a 103,08% às 00:00 e a 108,75% às 03:00. Os transformadores de B122 têm a mesma classificação nas três estações.
- **Caso de 600 MW.** No inverno, 72 das 144 topologias horárias passam e 72 têm violações. O pior carregamento é de 144,92% no #539 às 03:00, com o #540 aberto.

As injeções são constantes nas 24 horas para testar a rede em condições de carga e despacho diferentes. A avaliação de produção fotovoltaica real requer um perfil de disponibilidade compatível com a data e a localização do projeto.

## 4. Roteiro para apresentar o demo

1. **Abrir o painel.** A aplicação inicia em Modelação, com 600 MW em B122, carga de base e #538 aberto. Selecionar o #539 no unifilar ou no painel de equipamento. Em **Análise → Cálculos**, ler o carregamento dos dois enrolamentos e a corrente calculada.
2. **Mostrar o efeito da topologia.** Selecionar **Rede intacta**. A sobrecarga em B122 desaparece com a carga de base. Baixar a carga para 397,8 MW para ver o limite passar para a linha #282. Abrir a #233 para mostrar a redistribuição do fluxo. Abrir a #283 para mostrar o estado sem referência no recorte.
3. **Correr as contingências no recorte.** Repor a carga, selecionar 0 MW ou desativar a injeção e clicar **Avaliar N‑1**. A tabela classifica as 28 saídas. Selecionar uma linha da tabela para levar essa topologia ao unifilar. Com a injeção solar ativa, a análise disponibiliza o registo CSV.
4. **Correr a varredura.** Reativar o solar, abrir **Varredura solar** e clicar **Comparar 4 cenários**. O painel **Solar** resume a combinação de duas cargas e duas topologias. Usar a linha temporal para ver um ponto dentro dos limites e o primeiro crítico sem mudar manualmente os parâmetros.
5. **Avaliar a ligação na rede completa.** Clicar **Estudo de ligação**, escolher **Caso publicado** e **Inverno**, depois **Avaliar ligação**. Comparar B239 com e sem redespacho a 600 MW. Selecionar 475 MW e depois a abertura #282. O unifilar assinala B239 desligado, e o painel indica a referência que fecha o balanço e a potência reatribuída.
6. **Mostrar a sensibilidade horária.** Selecionar **24 horas ATTEST**, clicar **Avaliar 24 horas** e escolher 00:00, 475 MW e #538 aberto. Mostrar a sobrecarga que se mantém nessa hora. Selecionar a estação de verão e repetir a avaliação para ver a diferença entre as violações preexistentes e as novas. Expandir **Resultados por contingência** e usar os botões do painel para descarregar o resumo e o registo.

## 5. Execução, arquitetura e verificação

Executar na raiz do repositório com Python 3.11 ou superior. No Windows, usar `.venv\Scripts\python.exe` no lugar de `.venv/bin/python`. O Streamlit abre localmente em `http://127.0.0.1:8501`.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[ui,test]'
.venv/bin/python -m streamlit run app.py
```

```bash
.venv/bin/python -m gridscope --n-1
.venv/bin/python -m gridscope --solar-bus 122 --solar-outage trafo 538 --solar-demand-scales 0.6 1.0
.venv/bin/python -m gridscope --connection-study snapshot --details --csv caso-publicado.csv
.venv/bin/python -m gridscope --connection-study snapshot --load-scale 0.90 --thermal-season spring --details --csv caso-90-primavera.csv
.venv/bin/python -m gridscope --connection-study hourly --details --csv horario-inverno.csv
.venv/bin/python -m gridscope --connection-study hourly --thermal-season summer --details --csv horario-verao.csv
.venv/bin/python -m pytest -q
```

O exemplo de 90% resulta em **7 633,8009 MW** de carga programada. Sem `--details`, o CSV da ligação agrupa os resultados por hora, estação, fator de carga, injeção e redespacho. Com `--details`, cada linha identifica uma topologia e inclui estado do fluxo, estação, margem, ramo mais carregado, referência, unidade desligada, ajustes de despacho e violações novas ou preexistentes. A margem térmica é `100 − carregamento máximo`, em pontos percentuais. A margem de tensão e as margens P/Q de geração reportam a menor distância aos limites verificados. Margens negativas identificam excesso face ao respetivo limite, sujeito às tolerâncias de cada verificação.

| Componente | Função |
| --- | --- |
| [`network.py`](../src/gridscope/network.py) | Importa ATTEST e IEEE, converte os parâmetros e verifica a topologia. |
| [`power_flow.py`](../src/gridscope/power_flow.py) e [`constraints.py`](../src/gridscope/constraints.py) | Resolvem o fluxo numa cópia da rede, verificam o balanço e avaliam os limites. |
| [`studies.py`](../src/gridscope/studies.py) e [`connection.py`](../src/gridscope/connection.py) | Constroem os cenários, executam a varredura e contingências, tratam o despacho e produzem os registos. |
| [`app.py`](../app.py), [`diagram.py`](../src/gridscope/diagram.py) e [`calculations.py`](../src/gridscope/calculations.py) | Apresentam os controlos, o unifilar interativo, os valores do cenário e a origem dos cálculos. |
| [`__main__.py`](../src/gridscope/__main__.py) e [`tests/`](../tests) | Executam os estudos no terminal e cobrem a validação numérica e funcional. |

Os **45 testes** passaram. Incluem o benchmark IEEE publicado, um circuito analítico de dois barramentos, comparação com admitâncias do MATPOWER, fluxos em redes portuguesas, perda de referência, limites de despacho, contingências e interações no Streamlit. A revisão conferiu os dados do transporte com o MATPOWER e o Excel originais, verificou os dois estudos horários completos e reproduziu a exportação com fator de carga de 0,90. Em três casos da rede completa, incluindo a abertura #282, o recálculo independente de potências pelos fasores e admitâncias obteve diferenças máximas abaixo de `1e-7` MVA.

## 6. Alcance da demonstração

A demonstração cobre fluxo AC em regime permanente, os limites publicados e um conjunto selecionado de contingências locais na rede de transporte anonimizada. Uma decisão de ligação requer dados atuais da rede, um conjunto de pontos representativos de carga, geração e intercâmbio, a lista de contingências aplicável, a capacidade reativa do parque e a disponibilidade e os tempos das ações de redespacho. A estabilidade, as proteções e o curto-circuito requerem estudos próprios. [Regulamento (UE) 2017/1485, artigos 33.º a 35.º](https://eur-lex.europa.eu/eli/reg/2017/1485/2021-03-15/eng) · [Metodologia completa](ENGINEERING_METHODOLOGY.md)
