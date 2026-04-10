import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import warnings
warnings.filterwarnings("ignore", category=UserWarning)

def plot_comprehensive(df, well_name, params, title_suffix=""):
    """
    绘制6道综合测井图，支持滚轮缩放，自动合并油层，优化标注整洁度
    params: 字典，包含储层参数和岩石物理参数（a,m,n,Rw,Rmf,gcur,泥岩参数等）
    """
    df = df.sort_index()
    depth = df.index.values
    global_depth_min, global_depth_max = depth.min(), depth.max()
    step = depth[1] - depth[0] if len(depth) > 1 else 0.125

    # 可调合并参数
    GAP_THRESHOLD_M = 1.0
    MIN_THICK_M = 0.5
    MIN_LABEL_THICK_M = 1.0
    gap_points = GAP_THRESHOLD_M / step
    min_thick_points = MIN_THICK_M / step
    min_label_points = MIN_LABEL_THICK_M / step

    # 解释分类
    conditions = [
        (df['VSH'] <= params['vsh_max']) & (df['PHIE'] >= params['por_min']) & (df['SW'] <= params['sw_oil_max']) &
        ((df['PERM'] >= params['perm_min']) if params.get('use_perm', False) else True),
        (df['VSH'] <= params['vsh_max']) & (df['PHIE'] >= params['por_min']) & (df['SW'] > params['sw_oil_max']) & (df['SW'] <= params['sw_ow_max']) &
        ((df['PERM'] >= params['perm_min']) if params.get('use_perm', False) else True),
        (df['VSH'] <= params['vsh_max']) & (df['PHIE'] >= params['por_min']) & (df['SW'] > params['sw_ow_max']) &
        ((df['PERM'] >= params['perm_min']) if params.get('use_perm', False) else True),
    ]
    choices = ['Oil', 'Oil-Water', 'Water']
    df['Interpretation_raw'] = np.select(conditions, choices, default='Dry')

    # 合并有效储层
    effective = df['Interpretation_raw'].isin(['Oil', 'Oil-Water'])
    diff = effective.astype(int).diff()
    start_idx = np.where(diff == 1)[0]
    end_idx = np.where(diff == -1)[0]
    if effective.iloc[0]:
        start_idx = np.insert(start_idx, 0, 0)
    if effective.iloc[-1]:
        end_idx = np.append(end_idx, len(df)-1)
    merged_starts, merged_ends = [], []
    i = 0
    while i < len(start_idx):
        s = start_idx[i]
        e = end_idx[i]
        j = i+1
        while j < len(start_idx) and (start_idx[j] - end_idx[j-1]) <= gap_points:
            e = end_idx[j]
            j += 1
        merged_starts.append(s)
        merged_ends.append(e)
        i = j
    final_intervals = [(s, e) for s, e in zip(merged_starts, merged_ends) if (e - s + 1) >= min_thick_points]
    df['Interpretation'] = 'Dry'
    for s, e in final_intervals:
        seg_modes = df['Interpretation_raw'].iloc[s:e+1].mode()
        interp = seg_modes.iloc[0] if not seg_modes.empty else 'Oil'
        df.loc[df.index[s:e+1], 'Interpretation'] = interp

    print(f"合并前有效层段数: {len(start_idx)}, 合并后: {len(final_intervals)}")

    # 创建图形
    fig, axes = plt.subplots(1, 6, figsize=(24, 16), sharey=True,
                             gridspec_kw={'width_ratios': [1.2, 1.0, 1.2, 1.0, 0.8, 0.8]})
    fig.subplots_adjust(wspace=0.1)
    fig.suptitle(f'{well_name} Well Log Interpretation{title_suffix}', fontsize=16, y=0.94)

    # 参数文本框
    param_text = (
        f"Parameters:\n"
        f"Archie: a={params.get('a', 1.0):.1f}, m={params.get('m', 2.0):.1f}, n={params.get('n', 2.0):.1f}\n"
        f"Rw={params.get('rw', 0.05):.3f} Ω·m, Rmf={params.get('rmf', 0.1):.3f} Ω·m\n"
        f"gcur={params.get('gcur', 2):.1f}\n"
        f"Shale: DEN_sh={params.get('den_sh', 2.45):.2f} g/cc, CNL_sh={params.get('cnl_sh', 0.3):.2f}, DT_sh={params.get('dt_sh', 300):.0f} μs/m"
    )
    fig.text(0.98, 0.98, param_text, transform=fig.transFigure, fontsize=8,
             verticalalignment='top', horizontalalignment='right',
             bbox=dict(facecolor='white', alpha=0.8, edgecolor='black'))

    # 道1：岩性（略，同前）
    ax1 = axes[0]
    ax1.plot(df['GR'], depth, 'g-', lw=1, label='GR (API)')
    ax1.plot(df['SP'], depth, 'b-', lw=1, label='SP (mV)')
    ax1.plot(df['CAL'], depth, 'k--', lw=1, label='CAL (cm)')
    ax1.set_xlim(df['GR'].quantile(0.02), df['GR'].quantile(0.98))
    ax1.set_xlabel("GR (API)", color='g')
    ax1.tick_params(axis='x', labelcolor='g')
    ax1_sp = ax1.twiny()
    ax1_sp.plot(df['SP'], depth, 'b-', lw=1)
    ax1_sp.set_xlim(df['SP'].quantile(0.02), df['SP'].quantile(0.98))
    ax1_sp.set_xlabel("SP (mV)", color='b')
    ax1_sp.tick_params(axis='x', labelcolor='b')
    ax1_cal = ax1.twiny()
    ax1_cal.spines['top'].set_position(('axes', 1.08))
    ax1_cal.plot(df['CAL'], depth, 'k--', lw=1)
    ax1_cal.set_xlim(df['CAL'].quantile(0.02), df['CAL'].quantile(0.98))
    ax1_cal.set_xlabel("CAL (cm)", color='k')
    ax1_cal.tick_params(axis='x', labelcolor='k')
    ax1.legend(loc='best', fontsize=7)
    ax1.grid(True, alpha=0.3)

    # 道2：电阻率（略）
    ax2 = axes[1]
    for curve, color, ls in zip(['LLD','LLS','MSFL'], ['r','b','g'], ['-','--','-.']):
        if curve in df.columns:
            ax2.semilogx(df[curve], depth, color=color, linestyle=ls, lw=1, label=curve)
    ax2.set_xlabel("Resistivity (Ω·m)")
    ax2.legend(loc='best', fontsize=7)
    ax2.grid(True, alpha=0.3, which='both')
    ax2.grid(True, alpha=0.1, which='minor')

    # 道3：孔隙度（略）
    ax3 = axes[2]
    if 'PHID_C' in df.columns:
        ax3.plot(df['PHID_C']*100, depth, 'r:', lw=0.8, alpha=0.6, label='PHID_C')
    if 'PHIN_C' in df.columns:
        ax3.plot(df['PHIN_C']*100, depth, 'b:', lw=0.8, alpha=0.6, label='PHIN_C')
    if 'PHIS_C' in df.columns:
        ax3.plot(df['PHIS_C']*100, depth, 'm:', lw=0.8, alpha=0.6, label='PHIS_C')
    ax3.plot(df['PHIE']*100, depth, 'k-', lw=2, label='PHIE')
    ax3.set_xlim(0, 35)
    ax3.set_xlabel("Porosity (%)")
    ax3.legend(loc='best', fontsize=7)
    ax3.grid(True, alpha=0.3)

    # 道4：饱和度叠加 + Sxo（略）
    ax4 = axes[3]
    ax4.set_title("Saturation", fontsize=10)
    sw = df['SW'].values * 100
    so = df['SO'].values * 100
    ax4.fill_betweenx(depth, 0, sw, where=sw>=0, color='blue', alpha=0.4, label='Water')
    ax4.fill_betweenx(depth, sw, sw+so, where=so>=0, color='green', alpha=0.4, label='Oil')
    ax4.fill_betweenx(depth, sw+so, 100, where=(sw+so)<100, color='lightgray', alpha=0.2, label='Gas')
    ax4.set_xlim(0, 100)
    ax4.set_xlabel("Saturation (%)")
    ax4.legend(loc='best', fontsize=7)
    ax4.grid(True, alpha=0.3)
    if 'SXO' in df.columns:
        ax4_sxo = ax4.twiny()
        ax4_sxo.plot(df['SXO']*100, depth, 'r:', lw=1, label='Sxo (%)')
        ax4_sxo.set_xlim(0, 100)
        ax4_sxo.set_xlabel("Sxo (%)", color='red')
        ax4_sxo.tick_params(axis='x', labelcolor='red')
        lines1, labels1 = ax4.get_legend_handles_labels()
        lines2, labels2 = ax4_sxo.get_legend_handles_labels()
        ax4.legend(lines1+lines2, labels1+labels2, loc='best', fontsize=7)

    # 道5：泥质含量（略）
    ax5 = axes[4]
    if 'VSH' in df.columns:
        ax5.fill_betweenx(depth, 0, df['VSH']*100, color='yellow', alpha=0.4, label='VSH')
        ax5.plot(df['VSH']*100, depth, 'orange', lw=1)
    ax5.set_xlim(0, 100)
    ax5.set_xlabel("VSH (%)")
    ax5.legend(loc='best', fontsize=7)
    ax5.grid(True, alpha=0.3)

    # 道6：解释结论（略）
    ax6 = axes[5]
    code = {'Oil': 2, 'Oil-Water': 1.5, 'Water': 1, 'Dry': 0}
    color_map = {'Oil':'red', 'Oil-Water':'orange', 'Water':'blue', 'Dry':'gray'}
    for interp, grp in df.groupby('Interpretation'):
        if interp in code:
            ax6.scatter([code[interp]]*len(grp), grp.index, c=color_map[interp], s=8, label=interp, alpha=0.7, edgecolors='none')
    ax6.set_xlim(-0.5, 2.5)
    ax6.set_xticks([0,1,1.5,2])
    ax6.set_xticklabels(['Dry','Water','Oil-Water','Oil'], rotation=45, ha='right', fontsize=8)
    ax6.set_xlabel("Conclusion")
    ax6.legend(loc='best', fontsize=7)
    ax6.grid(True, axis='y', alpha=0.3)

    # 添加文字批注（略）
    for interp in ['Oil', 'Oil-Water']:
        mask = df['Interpretation'] == interp
        if not mask.any():
            continue
        diff = mask.astype(int).diff()
        starts = df.index[diff == 1]
        ends = df.index[diff == -1]
        if mask.iloc[0]:
            starts = np.insert(starts, 0, df.index[0])
        if mask.iloc[-1]:
            ends = np.append(ends, df.index[-1])
        for start, end in zip(starts, ends):
            thickness = end - start
            if thickness < MIN_LABEL_THICK_M:
                continue
            mid_depth = (start + end) / 2
            x_offset = 2.2 if (mid_depth % 50) < 25 else 2.4
            label = f'{interp}\n{start:.1f}-{end:.1f}m'
            ax6.text(x_offset, mid_depth, label, ha='left', va='center', fontsize=6,
                     color=color_map[interp], bbox=dict(facecolor='white', edgecolor=color_map[interp], alpha=0.7, pad=1))

    # 深度轴统一设置
    for ax in axes:
        ax.set_ylim(global_depth_max, global_depth_min)
        ax.set_ylabel("Depth (m)" if ax == axes[0] else "")
        ax.tick_params(axis='y', labelsize=8)
        ax.grid(True, axis='y', alpha=0.2)

    # 滚轮缩放
    def on_scroll(event):
        if event.inaxes is None:
            return
        factor = 0.9 if event.button == 'up' else 1.1
        ylim = axes[0].get_ylim()
        center = (ylim[0] + ylim[1]) / 2
        new_range = (ylim[1] - ylim[0]) * factor
        new_min = center - new_range / 2
        new_max = center + new_range / 2
        new_min = max(new_min, global_depth_min)
        new_max = min(new_max, global_depth_max)
        if new_max - new_min < 1e-3:
            return
        for ax in axes:
            ax.set_ylim(new_max, new_min)
        fig.canvas.draw_idle()
    fig.canvas.mpl_connect('scroll_event', on_scroll)
    print("滚轮缩放已启用，请点击图形窗口后滚动鼠标滚轮。")

    plt.tight_layout()
    plt.show()
    return fig