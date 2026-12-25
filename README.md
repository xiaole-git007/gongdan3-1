# 视衡 · 视觉缺陷检测与精密测量

公开版提供前后端、训练脚本、测试清单和评测报告。模型、原始图片及本地启动脚本未随仓库分发。请按 docs/models.sha256 核对模型并准备 datasets 后执行 python start.py。如果已经启动，直接访问 http://127.0.0.1:8311/ 。接口调试页为 /docs，OpenAPI 位于 /openapi.json。该服务仅监听本机，结果和上传后的可视化保存在 outputs/results。首轮加载权重需要几秒钟。请勿直接双击 web/index.html，页面依赖同源后端。

## 文件导航

|目录|内容|
|---|---|
|web|原生 HTML、CSS 和 JavaScript，无需 Node 构建，详见 docs/前端接入.md|
|src/api.py、src/schema.py|FastAPI 服务和统一数据模型|
|src/detection、src/anomaly、src/classification|三类模型的训练、推理和热图生成|
|src/measurement|相机标定、平面映射、边缘拟合和公差判定|
|scripts|检查划分、验证集校准、指标复算、实拍测量、重复性统计|
|models|独立管理的权重、分类头和记忆库，摘要见 docs/models.sha256|
|datasets|本机完整解析图像及原包，公开测量资料位于 measurement 子目录|
|tests|单元测试、HTTP 集成测试与黄金样本清单|
|docs|报告、错误清单、接口 Schema、逐轮训练和验收记录|

## 迁移和运行

Windows 64 位 Python 3.9，使用匹配的 PyTorch 和 torchvision。当前验证环境为 Python 3.9、Torch 2.3.0 CUDA 12.1、OpenCV 5.0.0、RTX 4060 Laptop。requirements.txt 提供 NumPy 1.x 对应的 OpenCV 4.10 安装组合，其他环境需重新核验。本地运行包包含模型与 459 张黄金样本所需数据、公开实拍图、缓存预测及源码。完整训练数据留在本机项目中。独立前端包需连接项目服务，源码包未嵌入权重。虚拟环境不打包。

在项目根目录用 PowerShell 执行下列命令。当前电脑可直接使用现成环境。

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:PYTHONPATH="."
$env:PYTHONUTF8="1"
$env:YOLO_OFFLINE="true"
python start.py
~~~

## 复现实验

训练命令会写入同名模型，建议在项目副本运行。工单 02 原版图像清单及原始压缩包已复制到本机 datasets。用 python -m src.prepare 可从 raw/pcb.zip、raw/screw.tar.xz、raw/cast 和 split_v1.csv 重建视觉样本。D01 训练标签采用 DeepPCB 原始标注 1 至 6，写入 YOLO 时转成 0 至 5。项目只依赖相对路径。

~~~powershell
$env:PYTHONPATH="."
$env:PYTHONUTF8="1"
$env:YOLO_OFFLINE="true"
python scripts/audit.py
python -m src.detection.train --enhanced
python -m src.anomaly.model
python -m src.classification.model
python scripts/calibrate_cast.py
python scripts/evaluate.py
python scripts/strict_eval.py
python tests/unit/geometry.py
python tests/integration/check.py
python tests/golden/regression.py
~~~

基线可通过 python -m src.detection.train 和 python -m src.vision 重建。评测时以工单 02 留存权重为对照。python scripts/evaluate.py --cached 只读缓存预测并重写报告。训练曲线来自 YOLO 验证集，独立黄金集使用自定义 AP 积分，两者数值不可混用。重新训练后重启服务以加载新权重。

## 测量

进入「精密尺寸测量」选择实拍样例，会自动载入对应参考尺寸、标定参数和测量区域。公开图片仅用于教学，不能套用到用户相机。自行测量时先选回空白项，上传 6 至 30 张同相机、同分辨率、不同角度的棋盘照片，填写内角点数、实测格边长和来源。再上传含同平面棋盘及目标的图片，点校正预览，拖框保留背景边界，选择深浅前景、项目、实测真值及绝对尺寸上下限。按「开始检测」。记录结果后按 configs/measurement/standard.csv 模板填入同件重复测量数据，用 python scripts/repeatability.py 文件名 统计。

公开实拍数据可用 python scripts/download_measurement.py 重新获取，再运行 python scripts/public_measure.py。服务启动后另开终端运行 python tests/integration/public.py。来源与限制见 docs/实拍数据.md。

## 验收状态

参阅 docs/评测与误判分析.md、docs/实拍数据.md、docs/工程记录.md。当前版本供教学和人工复核。缺少工位标准件溯源、独立人工审核与正式发布验收。

如需在其他目录重建训练数据，将 training-data.zip 和 vision-inspection.zip 解压到同一父目录，进入 vision-inspection 执行 python -m src.prepare，然后运行 scripts/audit.py。原始训练素材和公开实拍文件仅供本机复现，分发和再利用请核对各自许可。
