import pandas as pd
import numpy as np

def compute_shale_gr(df, gr_max_limit=200, gcur=2):
    gr_values = df['GR'].values
    valid_gr = gr_values[gr_values <= gr_max_limit]
    if len(valid_gr) < 10:
        valid_gr = gr_values
    gr_min = np.percentile(valid_gr, 5)
    gr_max = np.percentile(valid_gr, 95)
    if gr_max <= gr_min:
        gr_max = gr_min + 1e-6
    IGR = (df['GR'] - gr_min) / (gr_max - gr_min)
    IGR = IGR.clip(0, 1)
    Vsh = (2 ** (gcur * IGR) - 1) / (2 ** gcur - 1)
    return Vsh.clip(0, 1), gr_min, gr_max

def compute_shale_sp(df, sp_min=None, sp_max=None):
    if sp_min is None:
        sp_min = df['SP'].quantile(0.05)
    if sp_max is None:
        sp_max = df['SP'].quantile(0.95)
    Vsh = (df['SP'] - sp_min) / (sp_max - sp_min)
    return Vsh.clip(0, 1), sp_min, sp_max

def compute_porosity_corrected(df, vsh, por_params):
    df = df.copy()
    den_ma = por_params['den_ma']
    den_f = por_params['den_f']
    den_sh = por_params['den_sh']
    cnl_ma = por_params['cnl_ma']
    cnl_f = por_params['cnl_f']
    cnl_sh = por_params['cnl_sh']
    dt_ma = por_params['dt_ma']
    dt_f = por_params['dt_f']
    dt_sh = por_params['dt_sh']
    phid = (den_ma - df['DEN']) / (den_ma - den_f) - vsh * (den_ma - den_sh) / (den_ma - den_f)
    phi_n_log = df['CNL'] / 100.0
    phin = (phi_n_log - cnl_ma) / (cnl_f - cnl_ma) - vsh * (cnl_sh - cnl_ma) / (cnl_f - cnl_ma)
    phis = (df['AC'] - dt_ma) / (dt_f - dt_ma) - vsh * (dt_sh - dt_ma) / (dt_f - dt_ma)
    df['PHID_C'] = phid.clip(0, 0.4)
    df['PHIN_C'] = phin.clip(0, 0.4)
    df['PHIS_C'] = phis.clip(0, 0.4)
    df['PHIE'] = (df['PHID_C'] + df['PHIN_C'] + df['PHIS_C']) / 3.0
    df['PHIE'] = df['PHIE'].clip(0, 0.35)
    return df

def compute_saturation_archie(df, rw=0.05, a=1.0, m=2.0, n=2.0, rt_curve='LLD'):
    df = df.copy()
    Rt = df[rt_curve].replace(0, np.nan)
    phi = df['PHIE'].clip(lower=0.01)
    Sw = (a * rw / (phi**m * Rt))**(1/n)
    df['SW'] = Sw.clip(0, 1)
    df['SO'] = 1 - df['SW']
    return df

def compute_saturation_simandoux(df, rw, rsh, vsh, a=1.0, m=2.0, n=2.0, rt_curve='LLD'):
    df = df.copy()
    Rt = df[rt_curve].replace(0, np.nan)
    phi = df['PHIE'].clip(lower=0.01)
    term1 = a * rw / (2 * phi**m)
    term2 = -vsh / rsh
    term3 = np.sqrt((vsh / rsh)**2 + 4 * phi**m / (a * rw * Rt))
    Sw = term1 * (term2 + term3)
    df['SW'] = Sw.clip(0, 1)
    df['SO'] = 1 - df['SW']
    return df

def compute_sxo(df, rmf=0.1, a=1.0, m=2.0, n=2.0, rxo_curve='MSFL'):
    df = df.copy()
    RXO = df[rxo_curve].replace(0, np.nan)
    phi = df['PHIE'].clip(lower=0.01)
    Sxo = (a * rmf / (phi**m * RXO))**(1/n)
    df['SXO'] = Sxo.clip(0, 1)
    return df

def compute_permeability(df, method='schlumberger'):
    df = df.copy()
    phi = df['PHIE'].clip(lower=0.01)
    if method == 'timur':
        df['PERM'] = 0.136 * (phi**4.4) / (df['SW']**2)
    else:
        df['PERM'] = 1000 * (phi**3) * (1 - df['SW'])**2
    df['PERM'] = df['PERM'].clip(0, 10000)
    return df