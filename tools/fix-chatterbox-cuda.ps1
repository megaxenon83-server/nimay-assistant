# Reinstaller CUDA-bygg av torch i chatterbox-miljoet (chatterbox pinnet torch==2.6.0 CPU)
$ErrorActionPreference = 'Continue'
$py = 'C:\Prosjekter\nimay-assistant\envs\chatterbox\Scripts\python.exe'
& $py -m pip install --disable-pip-version-check --no-input "torch==2.6.0+cu126" "torchaudio==2.6.0+cu126" --index-url https://download.pytorch.org/whl/cu126
& $py -c "import torch; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())"
Write-Output "FERDIG chatterbox-cuda"
