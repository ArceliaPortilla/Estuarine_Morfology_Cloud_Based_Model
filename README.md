# Estuarine_Morfology_Cloud_Based_Model
Esta rotina do Google Earth Engine (GEE) estima a geometria longitudinal de um estuário, a largura do canal, o prisma de maré, perfis hipsométricos, batimetria sintética, velocidades de escoamento e salinidade. A implementação foi adaptada da rotina Python baseada em Leuven et al. (2018), Brockway (2006), Savenije (1993), Gisen et al. (2015) e na hipsometria de Strahler (1952).

Autora: Msc. Arcelia Haylem Portilla Diaz
##  Sumário

- [1. Objetivo](#1-objetivo)
- [2. Entradas obrigatórias](#2-entradas-obrigatórias)
- [3. Seleção e pré-processamento de imagens](#3-seleção-e-pré-processamento-de-imagens)
- [4. Máscara de água](#4-máscara-de-água)
- [5. Talvegue, regularização e transectos](#5-talvegue-regularização-e-transectos)
- [6. Perfil longitudinal de largura e prisma de maré](#6-perfil-longitudinal-de-largura-e-prisma-de-maré)
- [7. Profundidade e hipsometria](#7-profundidade-e-hipsometria)
- [8. Zonas morfológicas](#8-zonas-morfológicas)
- [9. Velocidades de escoamento](#9-velocidades-de-escoamento)
- [10. Barra e índice de entrelaçamento](#10-barra-e-índice-de-entrelaçamento)
- [11. Salinidade](#11-salinidade)
- [12. Tempo de inundação](#12-tempo-de-inundação)
- [13. Fator de continuidade](#13-fator-de-continuidade)
- [14. Saídas e visualizações](#14-saídas-e-visualizações)
- [15. Recomendações para implementação web](#15-recomendações-para-implementação-web)
- [16. Limitações científicas e operacionais](#16-limitações-científicas-e-operacionais)
- [17. Referências](#17-referências)

---

## 1. Objetivo

Esta rotina do **Google Earth Engine (GEE)** estima:

- Geometria longitudinal de um estuário
- Largura do canal
- Prisma de maré
- Perfis hipsométricos
- Batimetria sintética
- Velocidades de escoamento
- Salinidade

A implementação foi adaptada da rotina Python baseada em **Leuven et al. (2018)**, **Brockway (2006)**, **Savenije (1993)**, **Gisen et al. (2015)** e na hipsometria de **Strahler (1952)**.

O portal web deve executar a rotina com uma **Área de Interesse (AOI)**, uma linha do **talvegue/canal** e os **parâmetros hidrodinâmicos** definidos pelo usuário. O resultado é um conjunto de camadas, gráficos e tabelas CSV/SHP por transecto.

---

## 2. Entradas obrigatórias

### 2.1 Dados espaciais

| Entrada | Tipo | Descrição |
|---|---|---|
| `aoi` | `ee.Geometry` | Polígono da área de interesse. Limita imagens, máscara de água e visualização. |
| `talwegAsset` | `ee.FeatureCollection` | Pontos ordenados que descrevem o eixo principal do canal. O atributo de ordenação deve ser configurável; no exemplo é `ID_1` para Babitonga e `Nodos` para Western Scheldt. |

>  **Atenção:** Os pontos do talvegue devem iniciar na **boca do estuário** e seguir **rio adentro** (jusante → montante). Se estiverem invertidos (montante → jusante), ative `REVERSE_GEOMETRY = true`. A direção define `Distancia_da_Boca_m = 0` e o sentido de todos os perfis.

### 2.2 Parâmetros do modelo

| Parâmetro | Unidade | Finalidade |
|---|---|---|
| `spacing` | m | Espaçamento longitudinal entre transectos. |
| `T` | h | Período de maré. |
| `amp_m`, `amp_r` | m | Amplitudes de maré na boca e no limite fluvial. |
| `w_r2` | m | Largura fluvial no limite de maré; utilizada na salinidade. |
| `q_r` | m³ s⁻¹ | Vazão fluvial imposta. |
| `s_m`, `s_r` | – | Fatores de forma da seção transversal na boca e no rio. |
| `depth_measured` | 0/1 | Indica se profundidades máximas medidas serão usadas. |
| `depth_mouth`, `depth_river` | m | Profundidades máximas medidas (habilitadas se `depth_measured = 1`). |
| `r_and_z` | 0/1 | Define se `r` e `z` são manuais ou estimados. |
| `r_manual`, `z_manual` | – | Parâmetros manuais da hipsometria. |
| `hypsometry_nodes` | – | Nº de nós transversais no perfil armazenado (padrão: **101**). |
| `half_width_transect` | m | Semicomprimento geométrico dos transectos. Deve exceder a largura máxima do estuário. |
| `mouth_salinity`, `S_r` | ppt | Salinidades da boca e do limite fluvial. |
| `rho_0`, `rho_1`, `g` | kg m⁻³, kg m⁻³, m s⁻² | Constantes empregadas nos modelos de salinidade. |

### 2.3 Parâmetros de seleção de imagens

| Parâmetro | Valores | Descrição |
|---|---|---|
| `MISSION` | `'S2'` \| `'L5'` \| `'L7'` \| `'L8'` \| `'L9'` | Missão a processar (padrão: `'L5'`). |
| `USE_MANUAL_DATES` | `true`/`false` | Se `true`, usa `MANUAL_START` e `MANUAL_END`. Se `false`, usa janela automática de `INTERVAL_YEARS` anos. |
| `MANUAL_START`, `MANUAL_END` | `'YYYY-MM-DD'` | Datas manuais. |
| `INTERVAL_YEARS` | anos | Janela temporal automática (padrão: 2). |
| `CLOUD_MAX` | % | Percentual máximo de nuvens (padrão: 10). |
| `SCALE` | m | Escala para o cálculo de Otsu (padrão: 10). |

---

## 3. Seleção e pré-processamento de imagens

### 3.1 Missões suportadas

A rotina permite **Sentinel-2 SR Harmonized (S2)** e **Landsat Collection 2 Level 2 (L5, L7, L8, L9)**. Para cada missão são definidos o identificador da coleção, as bandas espectrais e o intervalo de disponibilidade.

**Intervalos reais de disponibilidade (`MISSION_RANGES`):**

| Missão | Início | Fim |
|---|---|---|
| S2 | 2015-06-23 | hoje |
| L5 | 1984-03-01 | 2012-05-05 |
| L7* | 1999-04-15 | hoje |
| L8 | 2013-04-11 | hoje |
| L9 | 2021-10-31 | hoje |

**Missões suportadas (`MISSION_INFO`):**

| Missão | Coleção | Bandas nativas (R, G, B, NIR, SWIR) |
|---|---|---|
| S2 | `COPERNICUS/S2_SR_HARMONIZED` | B4, B3, B2, B8, B11 |
| L5 | `LANDSAT/LT05/C02/T1_L2` | SR_B3, SR_B2, SR_B1, SR_B4, SR_B5 |
| L7 | `LANDSAT/LE07/C02/T1_L2` | SR_B3, SR_B2, SR_B1, SR_B4, SR_B5 |
| L8 | `LANDSAT/LC08/C02/T1_L2` | SR_B4, SR_B3, SR_B2, SR_B5, SR_B6 |
| L9 | `LANDSAT/LC09/C02/T1_L2` | SR_B4, SR_B3, SR_B2, SR_B5, SR_B6 |

### 3.2 Cálculo automático de datas

Quando `USE_MANUAL_DATES = false`, a rotina usa:

```text
endCalc   = availEnd
startCalc = endCalc.advance(-INTERVAL_YEARS, 'year')
```

Ajustando caso `startCalc < availStart` para definir uma janela automática de **2 anos**.

O usuário pode informar `MANUAL_START` e `MANUAL_END` para definir a janela temporal de busca de imagens.

### 3.3 Máscaras de nuvens

A coleção é filtrada por **AOI**, **data** e **percentual máximo de nuvens** (`CLOUD_MAX`).

- **Sentinel-2:** usa a banda `SCL` para remover sombra de nuvem (3), nuvem (8,9) e cirrus (10).
- **Landsat:** usa os bits 2 (cirrus), 3 (nuvem) e 4 (sombra) da banda `QA_PIXEL` e aplica a escala radiométrica oficial Landsat C2 L2:

```text
reflectância = SR_B* × 0.0000275 − 0.2
```

Bandas Landsat renomeadas para `['Red','Green','Blue','Nir','Swir1']`.

---

## 4. Máscara de água

O índice **MNDWI** é calculado como:

```text
MNDWI = (verde − SWIR) / (verde + SWIR)
```

São usadas as bandas `B3` e `B11` no Sentinel-2, ou `Green` e `Swir1` no Landsat.

O limiar de separação água/terra é obtido pelo **método de Otsu**, que maximiza a separação entre as classes no histograma do MNDWI (implementado por `ee.List.iterate` sobre o histograma de **255 bins** entre 0.01 e 1).

Operações morfológicas (`focal_max` e `focal_min`) removem ruído e pequenas lacunas:

```javascript
waterMask = MNDWI.gt(otsu).focal_max(3).focal_min(3).focal_max(1).focal_min(1)
```

**Saída intermediária:** imagem composta mediana (`composite`), `MNDWI` e `waterMask` binária.

---

## 5. Talvegue, regularização e transectos

Os pontos do talvegue são lidos de `talwegAsset`, ordenados por `Nodos` (ou atributo configurável, ex.: `ID_1`) e convertidos em coordenadas no cliente via `.getInfo()`.

A linha é regularizada com espaçamento `spacing` usando `regularizeLine()`:

- Distâncias calculadas com aproximação em metros (latitude média + 111320).
- Pontos amostrados a cada `spacing` m ao longo da linha total.

Para cada ponto regularizado, é criada uma **linha perpendicular** ao eixo do canal (`makeTransect`), com azimute local e correção por `cos(lat)` na direção longitudinal.

Cada transecto recebe:

- `Transecto_ID`
- `Distancia_da_Boca_m`
- `Comprimento_m`

> O comprimento inicial do transecto é `2 × half_width_transect`.

### Estimativa de largura molhada

A largura molhada é estimada pela contagem de pixels de água no **buffer de 5 m** em torno do transecto e multiplicada pela escala, com a função `estimateWidth(transect)`. A conversão usada é aproximadamente:

```text
Largura_m = count(waterMask in buffer(5)) × 10   (mínimo 1 m)
```

Um limite mínimo de **1 m** evita divisões por zero.

>  **Recomendação:** Para produção no portal, calcular a largura por **interseção vetorial água–transecto** quando a resolução e o custo permitirem; o método atual é mais robusto para processamento em lote.

---

## 6. Perfil longitudinal de largura e prisma de maré

### 6.1 Largura ideal e convergência

A largura observada vem da máscara de água. A largura ideal é ajustada por uma exponencial:

```text
Largura_ideal(x) = Largura_boca × exp(−x / L_convergência)
```

Onde:

```text
L_convergência = −L_total / ln(Largura_rio / Largura_boca)
```

- **`Largura_boca`** = largura do primeiro transecto (`wMouth`).
- **`Largura_rio`** = mínimo das larguras dos últimos 2% dos transectos (`wRiver`).

O **excesso de largura** é:

```text
Largura_excedente = Largura_observada − Largura_ideal
```

### 6.2 Amplitude e prisma local

A amplitude de maré varia linearmente da boca ao rio:

```text
Amplitude_local_m(i) = amp_m + (amp_r − amp_m) × i / (n − 1)
```

Para cada transecto:

```text
TP_local_m3 = Largura_m × Amplitude_local_m × spacing
```

Meia duração do ciclo de maré:

```text
halfTide = T × 3600 × 0,5  (s)
```

### 6.3 Prisma de maré por excursão e total

O número de transectos de excursão é `round(halfTide / spacing)`, assumindo velocidade típica de 1 m s⁻¹, como na rotina Python.

| Campo | Equivalente Python | Significado |
|---|---|---|
| `Prisma_de_Mare_m3` | `tp` | Prisma a montante limitado ao comprimento de excursão. |
| `Prisma_Total_m3` | `tp2` | Prisma de toda a bacia a montante. |
| `Prisma_Previsto_Velocidade_Profundidade_Tempo_m3` | `tp_d` | Prisma integrado de profundidade × velocidade prevista × tempo. |

Calculados como:

```text
tp   = Σ (2 × TP_local) no intervalo [i, i+nExcursion] + q_r × halfTide
tp2  = Σ (2 × TP_local) de i até o fim          + q_r × halfTide
tp_d = Σ [profundidade(y) × velocidade_média_prevista(y) × Δy × halfTide]
```

---

## 7. Profundidade e hipsometria

### 7.1 Profundidade máxima longitudinal

Se `depth_measured = 1`, as profundidades máximas na boca (`depth_mouth`) e no rio (`depth_river`) são fornecidas pelo usuário e interpoladas linearmente:

```text
hMax(i) = depth_mouth + (depth_river − depth_mouth) × i / (n − 1)
```

Caso contrário, são estimadas a partir da área de seção transversal e dos fatores de forma.

A área de seção transversal estimada segue **Leuven et al.**:

```text
CSA_m2    = 0,13 × 10⁻³ × Prisma_de_Mare_m3
hCsaMouth = CSA_m2 / Largura_boca
hMaxMouth = s_m × hCsaMouth
hAvgRiver = 0.33 × (2 × q_r)^0.35
hMaxRiver = s_r × hAvgRiver
```

### 7.2 Perfil hipsométrico de Strahler

Para cada transecto, a curva transversal é calculada com os parâmetros `r` e `z`. Quando `r_and_z = 0`, usa-se `r = 0,50` e:

```text
z = 1,4 × (Largura_ideal / Largura_observada)^1,2
```

A elevação normalizada `e`:

```text
hyps(pos) = [ |1 / ((1−r)·pos + r) − 1| × r/(1−r) ]^z × (hMax + A) − (hMax + A)
```

O perfil é armazenado em `Perfil_cota_HWL_m`:

- **0** corresponde ao nível médio de preamar (**HWL**).
- Valores **negativos** indicam profundidade abaixo da HWL.

### 7.3 Estratégia de desempenho usada no GEE

O Python calcula uma célula por metro para todos os perfis. Fazer isso para todos os transectos no GEE gera listas grandes, exportações pesadas e erros de timeout.

No GEE, o perfil armazenado para cálculos longitudinais, CSV e batimetria 2D usa `hypsometry_nodes = 101`. Isso é suficiente para os gráficos longitudinais e impede sobrecarga do serviço.

Quando o usuário solicita um **perfil transversal individual** (`transectForProfile`), ele é recalculado com **1 nó por metro**, exatamente como no Python:

```text
posição = 0, 1/w2, 2/w2, …, (w2−1)/w2, onde w2 = round(Largura_m)
```

>  Essa separação deve ser mantida na plataforma web: **resolução leve para lote**; **resolução de 1 m apenas para inspeção individual sob demanda**.

---

## 8. Zonas morfológicas

As zonas são definidas a partir da profundidade positiva abaixo da HWL (`dep = −cota_HWL`) e da amplitude local `A`:

| Zona | Faixa de profundidade |
|---|---|
| Entremarés alta | `0 < profundidade ≤ A` |
| Entremarés baixa | `A < profundidade ≤ 2A` |
| Submaré rasa | `2A < profundidade ≤ 3A` |
| Submaré profunda | `3A < profundidade ≤ profundidade máxima + A` |
| Submaré total | `profundidade > 2A` |

Para cada zona, a rotina calcula **largura**, **largura relativa**, **profundidade média** e, quando aplicável, **profundidade acumulada**.

---

## 9. Velocidades de escoamento

### 9.1 Regressão velocidade–profundidade

A velocidade de pico local é calculada por:

```text
u_h_max = 0,0983 + 0,9126 × log10(max(profundidade, 1))
```

A velocidade média local segue a rotina Python:

```text
u_h_mean = u_h_max × [1 − (A_local / max(amp_m, amp_r)) × (2 / π)]
```

### 9.2 Séries do gráfico geral de velocidade

O gráfico longitudinal usa as mesmas três estatísticas da rotina Python:

| Campo GEE | Equivalente Python | Significado |
|---|---|---|
| `Velocidade_media_m_s` | `u_h_trans2` | Média transversal de `u_h_mean`. |
| `Velocidade_max_m_s` | `u_h_max_new` | Média transversal de `u_h_max`. |
| `Velocidade_pico_m_s` | `u_h_max_new2` | Máximo de `u_h_max` em cada transecto. |

`Velocidade_prisma_media_m_s` é o diagnóstico equivalente a `u_trans`, calculado diretamente do prisma:

```text
Velocidade_prisma_media_m_s = Prisma_de_Mare_m3 / (Largura × Profundidade_media × halfTide)
```

### 9.3 Velocidade por zona

As médias por zona usam `u_h_mean`; as máximas usam `u_h_max`. Os atributos exportados são:

- `vel_entremare_alta_media`, `vel_entremare_alta_max`
- `vel_entremare_baixa_media`, `vel_entremare_baixa_max`
- `vel_submare_rasa_media`, `vel_submare_rasa_max`
- `vel_submare_profunda_media`, `vel_submare_profunda_max`
- `vel_submare_media`, `vel_submare_max`

---

## 10. Barra e índice de entrelaçamento

A largura prevista de barra é:

```text
Largura_da_Barra_m = 0,39 × Largura_m^0,92
```

Ela prevê o tamanho físico das barras sedimentares com base na largura total do rio.

- O expoente **0,92** (próximo de 1) indica uma relação **quase linear**, mas que cresce de forma ligeiramente desacelerada. Significa que rios mais largos produzem barras proporcionalmente muito grandes, mas há um limite físico imposto pela fricção e pela dinâmica do fluxo.
- O coeficiente **0,39** é uma constante calibrada.

O **índice de entrelaçamento** é aproximado por:

```text
Indice_de_Entrelacamento = max( Largura_Excedente_m / Largura_da_Barra_m , 1 )
```

Define a tendência do rio de se dividir em múltiplos braços (entrelaçar):

- **Índice = 1:** o rio é um canal único (meandrante ou reto). Não há largura excedente suficiente para criar novas ramificações estáveis.
- **Índice > 1:** à medida que a largura excedente cresce em relação ao tamanho da barra, o rio começa a se dividir. Se o resultado for **3**, por exemplo, significa que o fluxo tem espaço e energia para se fragmentar em múltiplos canais secundários que desviam das barras de areia.

---

## 11. Salinidade

São calculados **três perfis longitudinais**: Brockway, Savenije e Gisen. Os resultados são limitados entre `S_r` e `mouth_salinity`.

| Campo | Modelo |
|---|---|
| `Salinidade_Brockway` | Brockway (2006) |
| `Salinidade_Savenije` | Savenije (1993) |
| `Salinidade_Gisen` | Gisen et al. (2015) |
| `Salinidade_Media` | Média entre Savenije e Gisen |

Os modelos dependem dos **parâmetros auxiliares**:

- `a0` = CSA_m2 do primeiro transecto (mín. `1e-6`).
- `la` = comprimento de decaimento da área.
- `betaBrock`, `betaSav`, `betaGis` = coeficientes de atenuação.
- Número de estuário `N`, número de Froude, número de Richardson.
- Excursão de maré = `1.080 × v0 × halfTide / π`.
- `kSav`, `kGis` = coeficientes de dispersão empíricos.

---

## 12. Tempo de inundação

Para calcular o tempo de inundação (submersão) de diferentes pontos (nós) de um terreno, baseado no comportamento de uma maré ou onda senoidal (harmônica). O código analisa o relevo de um perfil e calcula a fração de tempo (de 0 a 1, ou 0% a 100%) que cada ponto passa embaixo d'água.

Para cada nó do perfil:

```text
inundation_rel  = média de 0.5 + asin(z0/A)/π        (clamp −1..1)
tempo_por_no(k) = 0.5 − 0.5 × sin( (2π / (4A)) × z0 ) ,  se dep ≤ 2A
tempo_por_no(k) = 1 ,                                     se dep > 2A
```

**Definições:**

- **`A` (Amplitude):** amplitude da maré (metade da variação total entre a maré mais alta e a mais baixa).
- **`z0`:** cota ou elevação do nó em relação ao nível médio da água.
- **`dep` (Depressão ou Profundidade total):** profundidade local ou alcance vertical total da água naquele ponto.
- **`clamp -1..1`:** trava de segurança matemática. Garante que a razão `(z0/A)` não saia do intervalo válido para a função arco seno (`asin`), evitando erros de cálculo se o terreno estiver totalmente acima ou abaixo da maré.

---

## 13. Fator de continuidade

O **Fator de continuidade** mede como a geometria do canal (largura) está se adaptando ao volume de água que passa por ele (prisma de maré) à medida que avançamos de um ponto para o outro:

```text
Fator_de_Continuidade(i) = (tp_i / tp_{i+1}) / (w_i / w_{i+1})
```

Onde `tp` é `Prisma_de_Mare_m3` e `w` é `Largura_m`. Ambos no máximo `1e-6` para evitar divisão por zero.

---

## 14. Saídas e visualizações

### 14.1 Camadas no mapa

- Compósito de imagens
- MNDWI
- Máscara de água
- Talvegue
- Transectos

### 14.2 Gráficos (`lineChart` e `areaChart`)

- **Largura do estuário:** `Largura_m` e `Largura_Ideal_m`.
- **Largura da barra:** `Largura_da_Barra_m`.
- **Índice de entrelaçamento:** `Indice_de_Entrelacamento`.
- **Prisma de maré:** `Prisma_de_Mare_m3`, `Prisma_Total_m3`, `Prisma_Previsto_Velocidade_Profundidade_Tempo_m3` (eixo Y em notação `0.00E0`).
- **Salinidade:** Brockway, Savenije, Gisen, Média.
- **Velocidade longitudinal:** média, máxima e pico (`Velocidade_media_m_s`, `Velocidade_max_m_s`, `Velocidade_pico_m_s`).
- **Largura cumulativa por zona:** entremarés alta, entremarés baixa, submaré.
- **Largura relativa por zona** (três gráficos).
- **Profundidade cumulativa por zona** (área empilhada, eixo Y invertido).
- **Profundidade por zona** (três gráficos individuais).
- **Velocidades por zona:** entremarés alta/baixa, submaré total/rasa/profunda (máx. + média, `lineDashStyle` tracejado).
- **Perfil transversal individual:** hipsometria (área preenchida) e velocidades média/pico (eixo X = largura real).

### 14.3 Exportações

| Exportação | Formato | Conteúdo |
|---|---|---|
| `Perfil_Leuven_Nome_PTBR` | CSV | Um registro por transecto, com métricas geométricas, hidrodinâmicas, de velocidade e salinidade. |
| `Transectos_Nome` | SHP | Geometria dos transectos. |

---

## 15. Recomendações para implementação web

-  **Separar o fluxo em etapas assíncronas.** Criação da máscara de água, cálculo geométrico e exportações podem exceder o tempo de uma requisição HTTP comum.
-  **Executar no servidor.** O front-end deve apenas coletar parâmetros, iniciar o trabalho, consultar status e carregar resultados já exportados.
-  **Validar entradas.** Verificar AOI válida, pelo menos duas coordenadas no talvegue, ordenação dos pontos, largura positiva, `spacing > 0`, `T > 0` e amplitudes não negativas.
-  **Não usar `getInfo()` em geometrias longas.** O script atual o utiliza para construir perpendiculares. Em uma aplicação escalável, essa etapa deve ser substituída por geometria server-side ou por pré-processamento do talvegue no backend.
-  **Disponibilizar modo rápido e modo detalhado.**
  - *Modo rápido:* 101 nós por seção.
  - *Modo detalhado:* perfil de 1 m para um transecto escolhido pelo usuário.
  - Não calcular 1 m para todos os transectos de forma interativa.
-  **Exibir avisos de qualidade.** Nuvens, baixa disponibilidade de imagens, transectos sem água, larguras de 1 m e perfis que tocam a borda da AOI devem ser sinalizados.
-  **Manter rastreabilidade.** Salvar todos os parâmetros, missão, intervalo de datas, identificadores das imagens e data de execução junto aos resultados.
-  **Apresentar unidades em toda a interface.** Metros, quilômetros, m³, m³ s⁻¹, m s⁻¹ e ppt devem aparecer em tabelas, gráficos e downloads.

---

## 16. Limitações científicas e operacionais

- A largura depende de uma **máscara de água derivada de imagem óptica**; turbidez, sombra, maré, nuvens e resolução espacial podem alterar o resultado.
- A **batimetria é inferida** por relações geométricas e hipsométricas. **Não é uma medição direta do fundo.**
- Os **modelos de salinidade são aproximações unidimensionais** e requerem avaliação com dados de campo antes de uso operacional.
- A **resolução de 1 m para todos os transectos** é computacionalmente cara no GEE. A estratégia híbrida adotada preserva a inspeção visual detalhada e a execução viável.
- O método de **contagem de pixels no buffer de 5 m** em torno do transecto pode subestimar/superestimar a largura em canais muito estreitos ou muito largos; é um compromisso de robustez em lote.

---

## 17. Referências

- **Strahler, A. N.** (1952). *Hypsometric analysis of erosional topography.*
- **Savenije, H. H. G.** (1993). *Predictive model for salt intrusion in estuaries.*
- **Brockway, R. et al.** (2006). *Estuarine salinity modelling.*
- **Gisen, J. I. A. et al.** (2015). *Estuarine salinity and dispersion formulation.*
- **Leuven, J. R. F. W. et al.** (2018). *Estuarine morphology and scaling relations.*

---

<div align="center">

** Documentação técnica **  
*Autora: Msc. Arcelia Portilla Diaz*

</div>
