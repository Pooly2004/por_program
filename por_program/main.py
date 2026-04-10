import os
import pandas as pd
import numpy as np
from por_program.data_loader import load_well
from por_program.preprocess import preprocess_pipeline
from por_program.petrophysics import (
    compute_shale_gr, compute_shale_sp, compute_porosity_corrected,
    compute_saturation_archie, compute_saturation_simandoux,
    compute_sxo, compute_permeability
)
from por_program.plotting import plot_comprehensive
from por_program.utils import interactive_pick_layers_multi, pick_shale_point, pickett_fit_parallel

def main():
    file_path = input("请输入测井文件路径: ").strip().strip('"')
    if not os.path.exists(file_path):
        print("文件不存在")
        return
    well, df_raw, _, _ = load_well(file_path)
    pre_config = {'auto_start': True, 'start_curves': ['GR','SP','DEN','AC'], 'start_window':5, 'start_threshold':5.0}
    df_clean = preprocess_pipeline(df_raw, pre_config)
    print("预处理完成")
    layers = interactive_pick_layers_multi(df_clean)
    if not layers:
        layers = [(df_clean.index.min(), df_clean.index.max())]
    gcur = float(input("泥质含量 gcur (2/3.7) [2]: ") or 2)
    rmf = float(input("泥浆滤液电阻率 Rmf (Ω·m) [0.1]: ") or 0.1)
    global_config = {'gcur': gcur, 'rmf': rmf, 'den_ma':2.65, 'den_f':1.0, 'cnl_ma':0.0, 'cnl_f':1.0, 'dt_ma':180, 'dt_f':620, 'rt_curve':'LLD', 'perm_method':'schlumberger'}
    df_result_list = []
    for idx, (top, base) in enumerate(layers):
        print(f"层 {idx+1}: {top:.2f}-{base:.2f}")
        df_layer = df_clean.loc[(df_clean.index>=top) & (df_clean.index<=base)].copy()
        if len(df_layer) < 10:
            continue
        # 泥岩参数
        use_shale = input("使用交会图确定泥岩参数？(y/n) [y]: ").strip().lower()
        if use_shale != 'n':
            den_sh, cnl_sh, ac_sh = pick_shale_point(df_layer)
        else:
            high_gr = df_layer[df_layer['GR'] > df_layer['GR'].quantile(0.9)]
            den_sh = high_gr['DEN'].mean()
            cnl_sh = high_gr['CNL'].mean() / 100.0
            ac_sh = high_gr['AC'].mean()
        # 阿尔奇参数
        use_pickett = input("使用Pickett图拟合 m,n？(y/n) [y]: ").strip().lower()
        if use_pickett != 'n':
            # 临时计算孔隙度
            vsh_gr, _, _ = compute_shale_gr(df_layer, gcur=gcur)
            vsh_sp, _, _ = compute_shale_sp(df_layer)
            vsh_temp = pd.concat([vsh_gr, vsh_sp], axis=1).min(axis=1)
            por_params_temp = {'den_ma':2.65,'den_f':1.0,'den_sh':den_sh,'cnl_ma':0.0,'cnl_f':1.0,'cnl_sh':cnl_sh,'dt_ma':180,'dt_f':620,'dt_sh':ac_sh}
            df_temp = compute_porosity_corrected(df_layer, vsh_temp, por_params_temp)
            m, n = pickett_fit_parallel(df_temp)
        else:
            m, n = 2.0, 2.0
        # 饱和度模型选择
        sat_model = input("饱和度模型 (1:阿尔奇, 2:西门杜) [1]: ").strip()
        # 计算泥质含量（该层）
        vsh_gr, _, _ = compute_shale_gr(df_layer, gcur=gcur)
        vsh_sp, _, _ = compute_shale_sp(df_layer)
        vsh = pd.concat([vsh_gr, vsh_sp], axis=1).min(axis=1)
        por_params = {'den_ma':2.65,'den_f':1.0,'den_sh':den_sh,'cnl_ma':0.0,'cnl_f':1.0,'cnl_sh':cnl_sh,'dt_ma':180,'dt_f':620,'dt_sh':ac_sh}
        df_layer = compute_porosity_corrected(df_layer, vsh, por_params)
        if sat_model == '2':
            rw = float(input("地层水电阻率 Rw (Ω·m) [0.05]: ") or 0.05)
            rsh = float(input("泥岩电阻率 Rsh (Ω·m) [2.0]: ") or 2.0)
            df_layer = compute_saturation_simandoux(df_layer, rw, rsh, vsh, a=1.0, m=m, n=n)
        else:
            rw = float(input("地层水电阻率 Rw (Ω·m) [0.05]: ") or 0.05)
            df_layer = compute_saturation_archie(df_layer, rw, a=1.0, m=m, n=n)
        df_layer = compute_sxo(df_layer, rmf, a=1.0, m=m, n=n)
        df_layer = compute_permeability(df_layer)
        df_result_list.append(df_layer)
    if not df_result_list:
        print("无有效层")
        return
    df_result = pd.concat(df_result_list).sort_index()
    out_csv = os.path.splitext(file_path)[0] + '_result.csv'
    df_result.to_csv(out_csv)
    print(f"结果保存至 {out_csv}")
    plot_comprehensive(df_result, well, {'vsh_max':0.4,'por_min':0.08,'sw_oil_max':0.4,'sw_ow_max':0.8,'use_perm':False,'perm_min':0.0,'a':1.0,'m':m,'n':n,'rw':rw,'rmf':rmf,'gcur':gcur,'den_sh':den_sh,'cnl_sh':cnl_sh,'dt_sh':ac_sh})
    print("绘图完成")

if __name__ == "__main__":
    main()