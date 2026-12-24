cd /tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/gen
export MAMBA_ROOT_PREFIX=$PWD/mamba
./micromamba create -y -n g -c conda-forge --override-channels python=3.12 "pytorch=*=cpu_*" torchvision transformers accelerate safetensors sentencepiece pillow numpy scipy protobuf ftfy pip > env.log 2>&1
$MAMBA_ROOT_PREFIX/envs/g/bin/pip install --no-input diffusers huggingface_hub soundfile >> env.log 2>&1
$MAMBA_ROOT_PREFIX/envs/g/bin/python -c "import torch,diffusers,transformers;print(torch.__version__,diffusers.__version__,transformers.__version__,torch.backends.mkldnn.is_available());print(torch.__config__.show())" >> env.log 2>&1; echo ENVDONE >> env.log
