# MinerU CPU 版镜像
# 官方 opendatalab/mineru 镜像基于 vLLM（仅支持 NVIDIA GPU），本机无 GPU，
# 故基于 python:3.12-slim 安装 mineru[core]，使用 pipeline backend 解析。
# 国内网络下基础镜像走 DaoCloud 镜像源，pip 走清华源。
FROM docker.m.daocloud.io/library/python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MINERU_MODEL_SOURCE=modelscope

# libgl1 / libglib2.0-0 为图像处理依赖，curl 供健康检查使用
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# 优先安装 CPU 版 torch，避免拉取体积巨大的 CUDA 依赖
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision

RUN pip install --index-url https://pypi.tuna.tsinghua.edu.cn/simple \
    --extra-index-url https://download.pytorch.org/whl/cpu \
    "mineru[core]>=3.4,<4" six

EXPOSE 8000

# mineru-api 为 FastAPI 服务，提供 POST /file_parse 与 GET /health
# --allow-public-http-client 用于 3.4+ 绑定 0.0.0.0 时的 HTTP client backend 限制（pipeline 模式不受影响）
CMD ["mineru-api", "--host", "0.0.0.0", "--port", "8000", "--allow-public-http-client"]
