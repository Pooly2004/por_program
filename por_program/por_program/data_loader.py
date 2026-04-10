import pandas as pd
import numpy as np
from io import StringIO
import os

# 标准列顺序
STANDARD_COLUMNS = ['DEPTH', 'GR', 'SP', 'CAL', 'MSFL', 'LLS', 'LLD', 'CNL', 'AC', 'DEN']

# 列名映射字典（源列名 -> 标准列名）
COLUMN_MAPPING = {
    'DEPTH': 'DEPTH', 'DEPT': 'DEPTH', 'MD': 'DEPTH',
    'GR': 'GR', 'GAMMA': 'GR',
    'SP': 'SP',
    'CAL': 'CAL', 'CALI': 'CAL', 'CALS': 'CAL',
    'MSFL': 'MSFL', 'LL8': 'MSFL', 'RXO': 'MSFL', 'SFLU': 'MSFL',
    'LLS': 'LLS', 'ILM': 'LLS', 'RS': 'LLS', 'RM': 'LLS',
    'LLD': 'LLD', 'ILD': 'LLD', 'RT': 'LLD', 'RD': 'LLD',
    'CNL': 'CNL', 'NPHI': 'CNL',
    'AC': 'AC', 'DT': 'AC',
    'DEN': 'DEN', 'RHOB': 'DEN',
}

def detect_ac_unit(series):
    mean_val = series.dropna().mean()
    if pd.isna(mean_val):
        return 'us/m'
    return 'us/m' if mean_val > 150 else 'us/ft'


def detect_ac_unit(series):
    mean_val = series.dropna().mean()
    if pd.isna(mean_val):
        return 'us/m'
    return 'us/m' if mean_val > 150 else 'us/ft'


def read_well_txt(file_path, user_unit_overrides=None):
    # 尝试多种编码打开文件
    encodings = ['utf-8', 'gbk', 'gb2312', 'latin-1', 'cp1252']
    lines = None
    for enc in encodings:
        try:
            with open(file_path, 'r', encoding=enc) as f:
                lines = f.readlines()
            print(f"文件 {os.path.basename(file_path)} 使用编码: {enc}")
            break
        except UnicodeDecodeError:
            continue
    if lines is None:
        raise ValueError(f"无法解码文件: {file_path}，请检查编码")
    # 去除行尾换行符，保留空行（用于判断）
    lines = [line.rstrip('\n') for line in lines]

    # ========== 1. 查找真正的表头行（包含 DEPTH 且不含等号） ==========
    header_idx = None
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        if 'DEPTH' in line.upper() and '=' not in line:
            header_idx = i
            break
    if header_idx is None:
        raise ValueError("未找到表头行")

    # ========== 2. 解析元数据（表头之前的键值对） ==========
    well_name = None
    start_depth = None
    end_depth = None
    step = None
    for i in range(header_idx):
        line = lines[i].strip()
        if not line or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip().upper()
        value = value.strip()
        if key == 'WELLNAME':
            well_name = value
        elif key == 'STDEP':
            start_depth = float(value)
        elif key == 'ENDEP':
            end_depth = float(value)
        elif key == 'LEV':
            step = float(value)
    # 如果未从元数据获取井名，尝试第一行（无等号时）
    if well_name is None and lines[0].strip() and '=' not in lines[0]:
        well_name = lines[0].strip()

    # ========== 3. 解析表头 ==========
    header_line = lines[header_idx].lstrip('#').strip()
    raw_columns = header_line.split()

    # ========== 4. 读取数据行（跳过非数值行） ==========
    data_rows = []
    for line in lines[header_idx + 1:]:
        if not line.strip():
            continue
        parts = line.split()
        # 检查是否所有部分都可以转换为浮点数（跳过包含字母的行）
        try:
            float_parts = [float(p) for p in parts]
            data_rows.append(float_parts)
        except ValueError:
            # 可选：打印警告，但默认静默跳过
            continue

    if not data_rows:
        raise ValueError("没有有效数据行")

    # 确保列数匹配
    if len(data_rows[0]) < len(raw_columns):
        raw_columns = raw_columns[:len(data_rows[0])]
    elif len(data_rows[0]) > len(raw_columns):
        data_rows = [row[:len(raw_columns)] for row in data_rows]

    df_raw = pd.DataFrame(data_rows, columns=raw_columns)
    df_raw.replace(-9999, np.nan, inplace=True)
    df_raw.columns = df_raw.columns.str.upper()

    # ========== 5. 列名映射 ==========
    rename_dict = {}
    for src_col in df_raw.columns:
        for map_src, map_dst in COLUMN_MAPPING.items():
            if src_col == map_src:
                rename_dict[src_col] = map_dst
                break
    df_mapped = df_raw.rename(columns=rename_dict)
    for col in STANDARD_COLUMNS:
        if col not in df_mapped.columns:
            df_mapped[col] = np.nan
    df_std = df_mapped[STANDARD_COLUMNS].copy()

    # ========== 6. 声波单位检测与转换 ==========
    units = {}
    if 'AC' in df_std.columns:
        original_unit = detect_ac_unit(df_std['AC'])
        if user_unit_overrides and 'AC' in user_unit_overrides:
            original_unit = user_unit_overrides['AC']
        units['AC'] = original_unit
        if original_unit == 'us/ft':
            df_std['AC'] = df_std['AC'] * 3.28084
            units['AC'] = 'us/m'
        else:
            units['AC'] = 'us/m'
    else:
        units['AC'] = 'unknown'

    default_units = {
        'DEPTH': 'm', 'GR': 'API', 'SP': 'mV', 'CAL': 'cm',
        'MSFL': 'ohm.m', 'LLS': 'ohm.m', 'LLD': 'ohm.m',
        'CNL': '%', 'DEN': 'g/cc'
    }
    for col in STANDARD_COLUMNS:
        if col != 'AC' and col in df_std.columns:
            units[col] = default_units.get(col, 'unknown')

    # ========== 7. 设置深度索引 ==========
    if 'DEPTH' in df_std.columns:
        df_std.set_index('DEPTH', inplace=True)
        df_std.index.name = 'Depth'
        if step is None and len(df_std) > 1:
            step = np.median(np.diff(df_std.index.values))
        elif step is None:
            step = 0.125
    else:
        step = 0.125

    metadata = {
        'start_depth': start_depth if start_depth is not None else df_std.index.min(),
        'end_depth': end_depth if end_depth is not None else df_std.index.max(),
        'num_points': len(df_std),
        'step': step,
        'original_file': file_path
    }
    return well_name, df_std, units, metadata

def load_well(file_path, user_unit_overrides=None):
    return read_well_txt(file_path, user_unit_overrides)