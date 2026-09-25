# -*- coding: utf-8 -*-
"""Leuven_Graficos.ipynb

Gerado automaticamente pelo Colab.

Arquivo original localizado em:
    https://colab.research.google.com/drive/SEU_ID_DO_DRIVE

Rotina auxiliar para desenhar graficos do modelo Estuarine Morphology

Autora: Msc. Arcelia Haylem Portilla Diaz

Baseado no modelo de Leuven et al. 2018
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import cm
import ast, re, os

plt.rcParams.update({
    'figure.figsize': (11, 4.5),
    'axes.grid': True,
    'grid.alpha': 0.3,
    'axes.titlesize': 12,
})

from google.colab import drive
drive.mount('/content/drive')

# Diretorio base padronizado (nao expoe nome de usuario)
DIRETORIO_BASE = '/content/drive/MyDrive'
PASTA_SAIDA = os.path.join(DIRETORIO_BASE, 'Saida_Leuven')
os.makedirs(PASTA_SAIDA, exist_ok=True)


"""Direto com um CSV"""

# Ajusta o caminho para onde o GEE deixou o arquivo
df = pd.read_csv(os.path.join(PASTA_SAIDA, 'Perfil_Leuven_Babitonga_PTBR.csv'))  # coloque o nome da pasta e do diretorio
print(df.shape)
print(df.columns.tolist())

"""Babitonga"""

# ============================================================
# Reconstrucao de graficos estilo "Estuarine Morphology Estimator"
# a partir do CSV exportado do GEE
# ============================================================
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import gridspec
import re, os
OUT_DIR = PASTA_SAIDA          # mesma pasta do CSV
os.makedirs(OUT_DIR, exist_ok=True)
def salvar(nome):
    """Salva a figura atual na pasta de saida."""
    caminho = os.path.join(OUT_DIR, nome)
    plt.savefig(caminho, dpi=200, bbox_inches='tight')
    print('salvo:', caminho)

# ------------------------------------------------------------
# 0) Fazer o parse das colunas LISTA (se ainda nao fez)
# ------------------------------------------------------------
def parse_gee_list(s):
    if pd.isna(s): return None
    s = str(s).strip()
    s = re.sub(r'[\[\]\{\}\(\)\'"]', ' ', s)
    toks = re.split(r'[,\s]+', s)
    out = []
    for t in toks:
        if t in ('', 'null', 'None'): continue
        try: out.append(float(t))
        except: pass
    return np.array(out)

LIST_COLS = ['Perfil_cota_HWL_m',
             'Perfil_velocidade_reg_media_m_s',
             'Perfil_velocidade_reg_pico_m_s']
for c in LIST_COLS:
    if c + '_arr' not in df.columns:
        df[c + '_arr'] = df[c].apply(parse_gee_list)

df = df.sort_values('Transecto_ID').reset_index(drop=True)
n_s    = len(df)
x_km   = df['Distancia_km'].values

# ------------------------------------------------------------
# 1) Reconstruir a malha 2D (n_s x w_max)
# ------------------------------------------------------------
w_max = int(round(df['Largura_m'].max()))
w2    = df['Largura_m'].round().astype(int).values
amp_arr = df['Amplitudee_local_m'].values
print(f'n_s = {n_s} | w_max = {w_max} m | w2 min/max = {w2.min()}/{w2.max()}')

def build_matrix(list_col, sort=True, descending=False):
    M = np.full((n_s, w_max), np.nan)
    for i in range(n_s):
        prof = df[list_col + '_arr'].iloc[i]
        xx = w2[i]
        if prof is None or len(prof) == 0 or xx <= 0:
            continue
        x_old = np.linspace(0, 1, len(prof))
        x_new = np.linspace(0, 1, xx)
        resampled = np.interp(x_new, x_old, prof)
        if sort:
            srt = np.sort(resampled)
            M[i, :xx] = srt[::-1] if descending else srt
        else:
            M[i, :xx] = resampled
    return M

# Batimetria: ascendente (mais profundo na borda -> talvegue acima)
ii              = build_matrix('Perfil_cota_HWL_m')

# Velocidades: descendente (maior velocidade no talvegue, indice 0)
u_h_mean_sorted = build_matrix('Perfil_velocidade_reg_media_m_s', descending=True)
u_h_max_sorted  = build_matrix('Perfil_velocidade_reg_pico_m_s',  descending=True)

# ---- Inundacao (formula do Python original) ----
duration = np.full((n_s, w_max), np.nan)
for i in range(n_s):
    prof = df['Perfil_cota_HWL_m_arr'].iloc[i]
    xx   = w2[i];  amp = amp_arr[i]
    if prof is None or len(prof) == 0 or xx <= 0 or amp <= 0: continue
    x_old = np.linspace(0, 1, len(prof))
    x_new = np.linspace(0, 1, xx)
    depth = -np.interp(x_new, x_old, prof)
    d = 0.5 - 0.5 * np.sin(np.pi * depth / (2 * amp))
    d = np.where(depth > 3 * amp, 1.0, d)
    duration[i, :xx] = np.sort(np.clip(d, 0, 1))[::-1]

# ---- Salinidade (broadcast 1D -> 2D) ----
salinity = np.tile(df['Salinidade_Media'].values[:, None], (1, w_max))
salinity[np.isnan(ii)] = np.nan
i_test = n_s // 2
print('talvegue (idx 0)        ii =', ii[i_test, 0],
      '| u_mean =', u_h_mean_sorted[i_test, 0],
      '| u_max  =', u_h_max_sorted[i_test, 0])
print('borda    (idx w2/2-1)   ii =', ii[i_test, w2[i_test]//2 - 1],
      '| u_mean =', u_h_mean_sorted[i_test, w2[i_test]//2 - 1],
      '| u_max  =', u_h_max_sorted[i_test, w2[i_test]//2 - 1])

# ------------------------------------------------------------
# 2) Eixos Y simetricos
# ------------------------------------------------------------
w_half = int(w_max/2)
if w_max % 2 == 0:
    Y_pos = np.arange(0,  w_half,   1)/1000
    Y_neg = np.arange(-w_half, 0,   1)/1000
else:
    Y_pos = np.arange(0,  w_half+1, 1)/1000
    Y_neg = np.arange(-w_half, 0,   1)/1000

def contourf_sym(ax, matrix, levels=30, cmap='viridis', cbar_label='', ticks=None):
    c1 = ax.contourf(x_km, Y_pos, matrix.T[::2],         levels, cmap=cmap)
    ax.contourf(x_km, Y_neg, np.fliplr(matrix).T[1::2],  levels, cmap=cmap)
    ax.set_xlabel('Distancia da foz (km)', fontsize=9)
    ax.set_ylabel('Largura (km)', fontsize=9)
    ax.grid(linewidth=0.2)
    cb = plt.colorbar(c1, ax=ax, ticks=ticks)
    cb.ax.set_ylabel(cbar_label, rotation=90, fontsize=8)
    return cb

# ------------------------------------------------------------
# 3) FIGURA 1 - Batimetria
# ------------------------------------------------------------
plt.figure(figsize=(10, 3.2))
plt.suptitle('Profundidade abaixo do nivel de preia-mar (Babitonga)', fontsize=12, fontweight='bold')
contourf_sym(plt.gca(), ii, levels=30, cmap='viridis', cbar_label='Elevacao do leito (m)')
plt.tight_layout(); salvar('Depth_v2.png'); plt.show()

# ------------------------------------------------------------
# 4) FIGURA 2 - Inundacao relativa
# ------------------------------------------------------------
plt.figure(figsize=(10, 3.2))
plt.suptitle('Tempo relativo de inundacao (Babitonga)', fontsize=12, fontweight='bold')
contourf_sym(plt.gca(), duration, levels=10, cmap='plasma_r',
             cbar_label='Duracao relativa da inundacao (x periodo de mare)')
plt.tight_layout(); salvar('Inundation_time.png'); plt.show()

# ------------------------------------------------------------
# 5) FIGURA 3 - Velocidade media
# ------------------------------------------------------------
v_lev = np.linspace(0, 1.8, 10)
plt.figure(figsize=(10, 3.2))
plt.suptitle('Velocidade media do fluxo com base na profundidade (Babitonga)', fontsize=12, fontweight='bold')
contourf_sym(plt.gca(), u_h_mean_sorted, levels=v_lev, cmap='jet',
             cbar_label='Velocidade do fluxo (m/s)', ticks=v_lev)
plt.tight_layout(); salvar('velocity_mean_h.png'); plt.show()

# ------------------------------------------------------------
# 6) FIGURA 4 - Velocidade de pico
# ------------------------------------------------------------
plt.figure(figsize=(10, 3.2))
plt.suptitle('Velocidade maxima do fluxo com base na profundidade (Babitonga)', fontsize=12, fontweight='bold')
contourf_sym(plt.gca(), u_h_max_sorted, levels=v_lev, cmap='jet',
             cbar_label='Velocidade maxima do fluxo (m/s)', ticks=v_lev)
plt.tight_layout(); salvar('velocity_max_h.png'); plt.show()

# ------------------------------------------------------------
# 7) FIGURA 5 - Salinidade
# ------------------------------------------------------------
v2 = np.linspace(0, 35, 8)
plt.figure(figsize=(10, 3.2))
plt.suptitle('Perfil de salinidade (Babitonga)', fontsize=12, fontweight='bold')
contourf_sym(plt.gca(), salinity, levels=30, cmap='jet',
             cbar_label='Salinidade (ppt)', ticks=v2)
plt.tight_layout(); salvar('Salinity_profile.png'); plt.show()

# ------------------------------------------------------------
# 8) FIGURA 6 - VISAO GERAL (4 paineis empilhados)
# ------------------------------------------------------------
fig = plt.figure(figsize=(5, 10))
gs = gridspec.GridSpec(4, 1, height_ratios=[2, 2, 2, 2], hspace=0.35)

ax1 = fig.add_subplot(gs[0])
contourf_sym(ax1, ii, levels=30, cmap='viridis', cbar_label='Elevacao do leito (m)')
ax1.tick_params(labelbottom=False)

ax2 = fig.add_subplot(gs[1])
contourf_sym(ax2, duration, levels=10, cmap='plasma_r', cbar_label='Inundacao (xT)')
ax2.tick_params(labelbottom=False)

ax3 = fig.add_subplot(gs[2])
contourf_sym(ax3, u_h_max_sorted, levels=v_lev, cmap='Blues',
             cbar_label='Fluxo de pico (m/s)', ticks=v_lev)
ax3.tick_params(labelbottom=False)

ax4 = fig.add_subplot(gs[3])
contourf_sym(ax4, salinity, levels=30, cmap='YlOrRd',
             cbar_label='Salinidade (ppt)', ticks=v2)

salvar('overview.png')
plt.show()

print('Figuras salvas em:', OUT_DIR)
print('Depth_v2.png, Inundation_time.png, velocity_mean_h.png,')
print('velocity_max_h.png, Salinity_profile.png, overview.png')


"""Western Scheldt"""

# Ajusta o caminho para onde o GEE deixou o arquivo
df = pd.read_csv(os.path.join(PASTA_SAIDA, 'Perfil_Leuven_WesternScheldt_PTBR.csv'))  # coloque o nome da pasta e do diretorio
print(df.shape)
print(df.columns.tolist())


# ============================================================
# Reconstrucao de graficos estilo "Estuarine Morphology Estimator"
# a partir do CSV exportado do GEE
# ============================================================
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import gridspec
import re, os
OUT_DIR = PASTA_SAIDA          # mesma pasta do CSV
os.makedirs(OUT_DIR, exist_ok=True)
def salvar(nome):
    """Salva a figura atual na pasta de saida."""
    caminho = os.path.join(OUT_DIR, nome)
    plt.savefig(caminho, dpi=200, bbox_inches='tight')
    print('salvo:', caminho)

# ------------------------------------------------------------
# 0) Fazer o parse das colunas LISTA (se ainda nao fez)
# ------------------------------------------------------------
def parse_gee_list(s):
    if pd.isna(s): return None
    s = str(s).strip()
    s = re.sub(r'[\[\]\{\}\(\)\'"]', ' ', s)
    toks = re.split(r'[,\s]+', s)
    out = []
    for t in toks:
        if t in ('', 'null', 'None'): continue
        try: out.append(float(t))
        except: pass
    return np.array(out)

LIST_COLS = ['Perfil_cota_HWL_m',
             'Perfil_velocidade_reg_media_m_s',
             'Perfil_velocidade_reg_pico_m_s']
for c in LIST_COLS:
    if c + '_arr' not in df.columns:
        df[c + '_arr'] = df[c].apply(parse_gee_list)

df = df.sort_values('Transecto_ID').reset_index(drop=True)
n_s    = len(df)
x_km   = df['Distancia_km'].values

# ------------------------------------------------------------
# 1) Reconstruir a malha 2D (n_s x w_max)
# ------------------------------------------------------------
w_max = int(round(df['Largura_m'].max()))
w2    = df['Largura_m'].round().astype(int).values
amp_arr = df['Amplitudee_local_m'].values
print(f'n_s = {n_s} | w_max = {w_max} m | w2 min/max = {w2.min()}/{w2.max()}')

def build_matrix(list_col, sort=True, descending=False):
    M = np.full((n_s, w_max), np.nan)
    for i in range(n_s):
        prof = df[list_col + '_arr'].iloc[i]
        xx = w2[i]
        if prof is None or len(prof) == 0 or xx <= 0:
            continue
        x_old = np.linspace(0, 1, len(prof))
        x_new = np.linspace(0, 1, xx)
        resampled = np.interp(x_new, x_old, prof)
        if sort:
            srt = np.sort(resampled)
            M[i, :xx] = srt[::-1] if descending else srt
        else:
            M[i, :xx] = resampled
    return M

# Batimetria: ascendente (mais profundo na borda -> talvegue acima)
ii              = build_matrix('Perfil_cota_HWL_m')

# Velocidades: descendente (maior velocidade no talvegue, indice 0)
u_h_mean_sorted = build_matrix('Perfil_velocidade_reg_media_m_s', descending=True)
u_h_max_sorted  = build_matrix('Perfil_velocidade_reg_pico_m_s',  descending=True)

# ---- Inundacao (formula do Python original) ----
duration = np.full((n_s, w_max), np.nan)
for i in range(n_s):
    prof = df['Perfil_cota_HWL_m_arr'].iloc[i]
    xx   = w2[i];  amp = amp_arr[i]
    if prof is None or len(prof) == 0 or xx <= 0 or amp <= 0: continue
    x_old = np.linspace(0, 1, len(prof))
    x_new = np.linspace(0, 1, xx)
    depth = -np.interp(x_new, x_old, prof)
    d = 0.5 - 0.5 * np.sin(np.pi * depth / (2 * amp))
    d = np.where(depth > 3 * amp, 1.0, d)
    duration[i, :xx] = np.sort(np.clip(d, 0, 1))[::-1]

# ---- Salinidade (broadcast 1D -> 2D) ----
salinity = np.tile(df['Salinidade_Media'].values[:, None], (1, w_max))
salinity[np.isnan(ii)] = np.nan
i_test = n_s // 2
print('talvegue (idx 0)        ii =', ii[i_test, 0],
      '| u_mean =', u_h_mean_sorted[i_test, 0],
      '| u_max  =', u_h_max_sorted[i_test, 0])
print('borda    (idx w2/2-1)   ii =', ii[i_test, w2[i_test]//2 - 1],
      '| u_mean =', u_h_mean_sorted[i_test, w2[i_test]//2 - 1],
      '| u_max  =', u_h_max_sorted[i_test, w2[i_test]//2 - 1])

# ------------------------------------------------------------
# 2) Eixos Y simetricos
# ------------------------------------------------------------
w_half = int(w_max/2)
if w_max % 2 == 0:
    Y_pos = np.arange(0,  w_half,   1)/1000
    Y_neg = np.arange(-w_half, 0,   1)/1000
else:
    Y_pos = np.arange(0,  w_half+1, 1)/1000
    Y_neg = np.arange(-w_half, 0,   1)/1000

def contourf_sym(ax, matrix, levels=30, cmap='viridis', cbar_label='', ticks=None):
    c1 = ax.contourf(x_km, Y_pos, matrix.T[::2],         levels, cmap=cmap)
    ax.contourf(x_km, Y_neg, np.fliplr(matrix).T[1::2],  levels, cmap=cmap)
    ax.set_xlabel('Distancia da foz (km)', fontsize=9)
    ax.set_ylabel('Largura (km)', fontsize=9)
    ax.grid(linewidth=0.2)
    cb = plt.colorbar(c1, ax=ax, ticks=ticks)
    cb.ax.set_ylabel(cbar_label, rotation=90, fontsize=8)
    return cb

# ------------------------------------------------------------
# 3) FIGURA 1 - Batimetria
# ------------------------------------------------------------
plt.figure(figsize=(10, 3.2))
plt.suptitle('Profundidade abaixo do nivel de preia-mar (Western Scheldt)', fontsize=12, fontweight='bold')
contourf_sym(plt.gca(), ii, levels=30, cmap='viridis', cbar_label='Elevacao do leito (m)')
plt.tight_layout(); salvar('Depth_v2.png'); plt.show()

# ------------------------------------------------------------
# 4) FIGURA 2 - Inundacao relativa
# ------------------------------------------------------------
plt.figure(figsize=(10, 3.2))
plt.suptitle('Tempo relativo de inundacao (Western Scheldt)', fontsize=12, fontweight='bold')
contourf_sym(plt.gca(), duration, levels=10, cmap='plasma_r',
             cbar_label='Duracao relativa da inundacao (x periodo de mare)')
plt.tight_layout(); salvar('Inundation_time.png'); plt.show()

# ------------------------------------------------------------
# 5) FIGURA 3 - Velocidade media
# ------------------------------------------------------------
v_lev = np.linspace(0, 1.8, 10)
plt.figure(figsize=(10, 3.2))
plt.suptitle('Velocidade media do fluxo com base na profundidade (Western Scheldt)', fontsize=12, fontweight='bold')
contourf_sym(plt.gca(), u_h_mean_sorted, levels=v_lev, cmap='jet',
             cbar_label='Velocidade do fluxo (m/s)', ticks=v_lev)
plt.tight_layout(); salvar('velocity_mean_h.png'); plt.show()

# ------------------------------------------------------------
# 6) FIGURA 4 - Velocidade de pico
# ------------------------------------------------------------
plt.figure(figsize=(10, 3.2))
plt.suptitle('Velocidade maxima do fluxo com base na profundidade (Western Scheldt)', fontsize=12, fontweight='bold')
contourf_sym(plt.gca(), u_h_max_sorted, levels=v_lev, cmap='jet',
             cbar_label='Velocidade maxima do fluxo (m/s)', ticks=v_lev)
plt.tight_layout(); salvar('velocity_max_h.png'); plt.show()

# ------------------------------------------------------------
# 7) FIGURA 5 - Salinidade
# ------------------------------------------------------------
v2 = np.linspace(0, 35, 8)
plt.figure(figsize=(10, 3.2))
plt.suptitle('Perfil de salinidade (Western Scheldt)', fontsize=12, fontweight='bold')
contourf_sym(plt.gca(), salinity, levels=30, cmap='jet',
             cbar_label='Salinidade (ppt)', ticks=v2)
plt.tight_layout(); salvar('Salinity_profile.png'); plt.show()

# ------------------------------------------------------------
# 8) FIGURA 6 - VISAO GERAL (4 paineis empilhados)
# ------------------------------------------------------------
fig = plt.figure(figsize=(5, 10))
gs = gridspec.GridSpec(4, 1, height_ratios=[2, 2, 2, 2], hspace=0.35)

ax1 = fig.add_subplot(gs[0])
contourf_sym(ax1, ii, levels=30, cmap='viridis', cbar_label='Elevacao do leito (m)')
ax1.tick_params(labelbottom=False)

ax2 = fig.add_subplot(gs[1])
contourf_sym(ax2, duration, levels=10, cmap='plasma_r', cbar_label='Inundacao (xT)')
ax2.tick_params(labelbottom=False)

ax3 = fig.add_subplot(gs[2])
contourf_sym(ax3, u_h_max_sorted, levels=v_lev, cmap='Blues',
             cbar_label='Fluxo de pico (m/s)', ticks=v_lev)
ax3.tick_params(labelbottom=False)

ax4 = fig.add_subplot(gs[3])
contourf_sym(ax4, salinity, levels=30, cmap='YlOrRd',
             cbar_label='Salinidade (ppt)', ticks=v2)

salvar('overview.png')
plt.show()

print('Figuras salvas em:', OUT_DIR)
print('Depth_v2.png, Inundation_time.png, velocity_mean_h.png,')
print('velocity_max_h.png, Salinity_profile.png, overview.png')
