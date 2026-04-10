import pandas as pd
import numpy as np

def find_start_for_curve(df, curve_name, window=5, change_threshold=5.0):
    if curve_name not in df.columns:
        return np.nan
    n = len(df)
    for i in range(0, n - window + 1):
        window_vals = df[curve_name].iloc[i:i+window]
        diff = window_vals.max() - window_vals.min()
        if diff > change_threshold:
            return df.index[i]
    return np.nan

def find_first_varying_multi(df, curves=None, window=5, change_threshold=5.0):
    if curves is None:
        curves = ['GR', 'SP', 'DEN', 'AC']
    depths = []
    for curve in curves:
        start = find_start_for_curve(df, curve, window, change_threshold)
        if not np.isnan(start):
            depths.append(start)
    if not depths:
        return df.index[0]
    return max(depths)

def remove_depth_ranges(df, ranges):
    if not ranges:
        return df
    keep = np.ones(len(df), dtype=bool)
    for low, high in ranges:
        keep &= ~((df.index >= low) & (df.index <= high))
    return df[keep].copy()

def clean_depth_basic(df, min_depth=0):
    df = df[df.index > min_depth]
    df = df[~df.index.duplicated(keep='first')]
    return df

def filter_outliers(df, curve_ranges=None):
    if curve_ranges is None:
        curve_ranges = {
            'GR': (0, 300),
            'SP': (-200, 200),
            'CAL': (5, 50),
            'MSFL': (0.01, 1000),
            'LLS': (0.01, 1000),
            'LLD': (0.01, 1000),
            'CNL': (-5, 60),
            'AC': (100, 500),
            'DEN': (1.5, 3.5),
        }
    df = df.copy()
    for col, (low, high) in curve_ranges.items():
        if col not in df.columns:
            continue
        series = df[col]
        mask = (series < low) | (series > high)
        if mask.any():
            series[mask] = np.nan
            print(f"{col}: 剔除 {mask.sum()} 个坏点（设为NaN）")
        df[col] = series
    return df

def preprocess_pipeline(df, config=None):
    if config is None:
        config = {}
    min_depth = config.get('min_depth', 0)
    auto_start = config.get('auto_start', False)
    start_curves = config.get('start_curves', ['GR', 'SP', 'DEN', 'AC'])
    start_window = config.get('start_window', 5)
    start_threshold = config.get('start_threshold', 5.0)
    invalid_ranges = config.get('invalid_ranges', None)
    curve_ranges = config.get('curve_ranges', None)

    original_len = len(df)
    df = clean_depth_basic(df, min_depth)
    print(f"基础深度清理后剩余 {len(df)} 个点")

    if auto_start:
        start = find_first_varying_multi(df, curves=start_curves,
                                         window=start_window,
                                         change_threshold=start_threshold)
        df = df[df.index >= start]
        print(f"自动检测有效起始深度: {start}，共删除 {original_len - len(df)} 个点")

    if invalid_ranges:
        df = remove_depth_ranges(df, invalid_ranges)
        if len(df) == 0:
            print("警告：删除所有点")

    df = filter_outliers(df, curve_ranges)
    return df