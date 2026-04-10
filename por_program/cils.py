#!/usr/bin/env python
# cli.py
import argparse
import yaml
from process_one_well_interactive import main as interactive_main

def batch_process(config_file):
    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)
    # 循环处理 config['files'] 中的井，使用预设参数，无需交互
    for well_cfg in config['files']:
        # 调用预处理和计算函数，跳过交互步骤
        # （需要将原有 main 函数拆分为可编程接口）
        pass

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='测井解释程序')
    parser.add_argument('--file', help='单个测井文件路径')
    parser.add_argument('--config', help='批量处理配置文件 (YAML)')
    parser.add_argument('--interactive', action='store_true', help='交互模式')
    args = parser.parse_args()
    if args.interactive:
        interactive_main()
    elif args.file:
        # 处理单文件（非交互，使用默认参数）
        pass
    elif args.config:
        batch_process(args.config)