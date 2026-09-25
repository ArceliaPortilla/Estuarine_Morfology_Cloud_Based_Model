# Rotina de Geração de Gráficos — Estuarine Morphology Cloud Based
Documentação técnica

Autora: Msc. Arcelia Portilla Diaz
## Descrição
Rotina auxiliar em Python 3 (Google Colab) para pós-processamento e visualização de variáveis hidrodinâmicas e morfológicas do modelo **Estuarine Morphology Estimator**. Converte os perfis transversais exportados pelo Google Earth Engine (GEE) em matrizes 2D e gera mapas de contorno simétricos.

## Base Metodológica
A rotina implementa a ferramenta empírica proposta por:

**Leuven, J. R. F. W., Verhoeve, S. L., van Dijk, W. M., Selaković, S., & Kleinhans, M. G. (2018).** *Empirical Assessment Tool for Bathymetry, Flow Velocity and Salinity in Estuaries Based on Tidal Amplitude and Remotely-Sensed Imagery.* Remote Sensing, 10(12), 1915. [https://doi.org/10.3390/rs10121915](https://doi.org/10.3390/rs10121915)

O modelo morfológico subjacente é descrito em:

**Leuven, J. R. F. W., de Haas, T., Braat, L., & Kleinhans, M. G. (2018).** *Topographic forcing of tidal sandbar patterns for irregular estuary planforms.* Earth Surface Processes and Landforms, 43(1), 172–186. [https://doi.org/10.1002/esp.4166](https://doi.org/10.1002/esp.4166)

## Estrutura do Código
O script executa as seguintes etapas para cada estuário:

1. **Leitura do CSV** exportado pelo GEE.
2. **Parsing** das colunas que contêm listas numéricas (strings → `numpy.ndarray`).
3. **Ordenação** dos transectos pela distância longitudinal.
4. **Reconstrução da grade 2D** (`n_s × w_max`), interpolando os perfis 1D para uma largura comum e aplicando ordenação quando necessário.
5. **Cálculo dos campos**:
   - Batimetria (cota do leito)
   - Duração relativa da inundação
   - Velocidade média e de pico
   - Salinidade (expandida transversalmente)
6. **Visualização simétrica** com `contourf`, gerando figuras individuais e uma visão geral.

## Aplicação a Diferentes Estuários
O código foi testado para **Babitonga** e **Western Scheldt**. Para usar com um novo estuário, basta alterar o nome do arquivo CSV e os títulos das figuras. O bloco de processamento é idêntico para qualquer caso.

## Saídas Geradas
As figuras são salvas automaticamente na pasta `Saida_Leuven/`:

| Arquivo | Descrição |
|---------|-----------|
| `Depth_v2.png` | Batimetria longitudinal-transversal |
| `Inundation_time.png` | Duração relativa da inundação |
| `velocity_mean_h.png` | Velocidade média do fluxo |
| `velocity_max_h.png` | Velocidade de pico |
| `Salinity_profile.png` | Perfil de salinidade |
| `overview.png` | Visão geral (4 painéis empilhados) |

## Limitações e Observações
- A ordenação (`np.sort`) remove a ordem espacial original dos pontos transversais, gerando uma representação paramétrica/sintética.
- A simetrização assume uma geometria idealizada em torno do eixo central.
- A salinidade é expandida transversalmente por hipótese de homogeneidade.
- A duração de inundação é uma variável relativa normalizada (0–1).
- As escalas de velocidade (0–1,8 m/s) e salinidade (0–35 ppt) são fixas e podem ser ajustadas.

## Dependências
- `pandas`, `numpy`, `matplotlib`, `re`, `os`
- Google Colab + Google Drive (montagem automática)

## Referências
1. Leuven et al. (2018). *Remote Sensing*, 10(12), 1915. [https://doi.org/10.3390/rs10121915](https://doi.org/10.3390/rs10121915)
2. Leuven et al. (2018). *Earth Surface Processes and Landforms*, 43(1), 172–186. [https://doi.org/10.1002/esp.4166](https://doi.org/10.1002/esp.4166)
