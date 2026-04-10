import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import linregress

def interactive_pick_layers_multi(df):
    depth = df.index.values
    fig, axes = plt.subplots(1, 3, figsize=(18, 12), sharey=True)
    fig.subplots_adjust(wspace=0.2)
    fig.suptitle('Click on any subplot to add layer boundaries (press Enter when done)', fontsize=14)
    # 岩性道
    ax1 = axes[0]
    ax1.plot(df['GR'], depth, 'g-', lw=1, label='GR')
    ax1.plot(df['SP'], depth, 'b-', lw=1, label='SP')
    ax1.plot(df['CAL'], depth, 'k--', lw=1, label='CAL')
    ax1.set_xlabel('GR/SP/CAL')
    ax1.set_title('Lithology')
    ax1.grid(True)
    # 电阻率道
    ax2 = axes[1]
    for curve, color in zip(['LLD','LLS','MSFL'], ['r','b','g']):
        ax2.semilogx(df[curve], depth, color=color, lw=1, label=curve)
    ax2.set_xlabel('Resistivity (Ω·m)')
    ax2.set_title('Resistivity')
    ax2.grid(True, which='both')
    # 孔隙度道
    ax3 = axes[2]
    ax3.plot(df['CNL'], depth, 'b-', lw=1, label='CNL')
    ax3.plot(df['AC'], depth, 'm-', lw=1, label='AC')
    ax3.plot(df['DEN'], depth, 'r-', lw=1, label='DEN')
    ax3.set_xlabel('CNL/AC/DEN')
    ax3.set_title('Porosity')
    ax3.grid(True)
    for ax in axes:
        ax.invert_yaxis()
    boundaries = []
    def onclick(event):
        if event.inaxes:
            y = event.ydata
            boundaries.append(y)
            for ax in axes:
                ax.axhline(y=y, color='r', linestyle='--')
            fig.canvas.draw()
    fig.canvas.mpl_connect('button_press_event', onclick)
    plt.show()
    boundaries = sorted(set(boundaries))
    layers = []
    prev = depth[0]
    for b in boundaries:
        if b > prev:
            layers.append((prev, b))
            prev = b
    layers.append((prev, depth[-1]))
    return layers

def pick_shale_point(df_layer):
    fig, ax = plt.subplots(figsize=(7,5))
    sc = ax.scatter(df_layer['CNL'], df_layer['DEN'], c=df_layer['GR'], cmap='jet', s=10)
    plt.colorbar(sc, label='GR')
    ax.set_xlabel('CNL (%)')
    ax.set_ylabel('DEN (g/cc)')
    ax.set_ylim(3.0, 2.0)
    ax.set_xlim(0, 100)
    ax.grid(True)
    ax.set_title('Click on shale point')
    pts = plt.ginput(1, timeout=0)
    if not pts:
        high_gr = df_layer[df_layer['GR'] > df_layer['GR'].quantile(0.9)]
        den_sh = high_gr['DEN'].mean()
        cnl_sh = high_gr['CNL'].mean() / 100.0
        ac_sh = high_gr['AC'].mean()
    else:
        cnl, den = pts[0]
        idx = ((df_layer['CNL'] - cnl)**2 + (df_layer['DEN'] - den)**2).idxmin()
        ac_sh = df_layer.loc[idx, 'AC']
        den_sh = den
        cnl_sh = cnl / 100.0
    plt.close()
    return den_sh, cnl_sh, ac_sh

def pickett_fit_parallel(df_layer):
    phi = df_layer['PHIE'].dropna()
    rt = df_layer['LLD'].dropna()
    if len(phi) < 5:
        return 2.0, 2.0
    x = np.log10(phi.values)
    y = np.log10(rt.values)
    fig, ax = plt.subplots(figsize=(7,5))
    ax.scatter(x, y, c='blue', s=10)
    ax.set_xlabel('log10(PHI)')
    ax.set_ylabel('log10(Rt)')
    ax.set_title('Pickett Plot: left click water points, right click finish')
    ax.grid(True)
    water_pts = []
    def onclick(event):
        if event.button == 1:
            water_pts.append((event.xdata, event.ydata))
            ax.plot(event.xdata, event.ydata, 'ro')
            fig.canvas.draw()
        elif event.button == 3:
            plt.close()
    fig.canvas.mpl_connect('button_press_event', onclick)
    plt.show()
    if len(water_pts) < 2:
        return 2.0, 2.0
    x_w, y_w = zip(*water_pts)
    slope, intercept, _, _, _ = linregress(x_w, y_w)
    m = -slope
    swirr = float(input("束缚水饱和度 Swirr (0-1) [0.25]: ") or 0.25)
    fig2, ax2 = plt.subplots(figsize=(7,5))
    ax2.scatter(x, y, c='blue', s=10)
    ax2.set_xlabel('log10(PHI)')
    ax2.set_ylabel('log10(Rt)')
    ax2.set_title(f'Click on irreducible water line points (Sw={swirr*100:.0f}%)')
    ax2.grid(True)
    # 参考线
    x_ref = np.linspace(min(x), max(x), 50)
    y_ref = slope * x_ref + (intercept + np.log10(swirr))
    ax2.plot(x_ref, y_ref, 'r--')
    bw_pts = []
    def onclick2(event):
        if event.button == 1:
            bw_pts.append((event.xdata, event.ydata))
            ax2.plot(event.xdata, event.ydata, 'ro')
            fig2.canvas.draw()
        elif event.button == 3:
            plt.close()
    fig2.canvas.mpl_connect('button_press_event', onclick2)
    plt.show()
    if len(bw_pts) < 2:
        n = 2.0
    else:
        x_b, y_b = zip(*bw_pts)
        intercept_b = np.mean([y_b[i] - slope * x_b[i] for i in range(len(x_b))])
        delta = intercept_b - intercept
        n = -delta / np.log10(swirr)
    return m, n