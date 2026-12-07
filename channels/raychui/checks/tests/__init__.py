# 测试的临时文件放本机工作目录（RAYCHUI_TMP）下本次专用的目录，跑完删掉，不写内置盘。
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "tools/workdir"))  # 本机工作目录的约定
from workroot import use_work_tmp  # noqa: E402

use_work_tmp("raychui-checks-test-")
