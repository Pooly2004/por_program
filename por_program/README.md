# Porosity Program (por) - 基于por程序的多功能测井解释工具

基于泥质砂岩模型的测井解释程序，支持孔隙度、含水饱和度、渗透率等计算，提供交互式分层、泥岩点拾取、Pickett图拟合阿尔奇参数、饱和度模型选择、综合测井图绘制及Word报告生成。

## 功能特点
- 支持 .txt 和 .las 格式测井数据
- 自动预处理：无效段剔除、坏点处理、滤波
- 交互式分层（三组曲线，独立坐标系）
- 中子-密度交会图确定泥岩参数
- 双平行线 Pickett 图拟合 m 和 n
- 饱和度模型：阿尔奇 / 西门杜
- 6道综合测井图（饱和度叠加、滚轮缩放、油层合并标注）
- 自动生成 Word 报告
- 命令行接口，支持单井交互和批量处理

## 安装

```bash
git clone https://github.com/Pooly2004/por_program.git
cd por_program
pip install -e .