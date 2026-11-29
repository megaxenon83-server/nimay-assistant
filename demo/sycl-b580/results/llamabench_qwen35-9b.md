
## qwen35-9b - Qwen3.5-9B-Q4_K_M.gguf

### CPU (-ngl 0, SYCL-bygg)
llama-bench.exe : load_backend: loaded RPC backend from F:\nimay\bin\sycl\ggml-rpc.dll
At F:\nimay\bench\bench-cpu-gpu.ps1:29 char:14
+ ...        $o = & $cfg.exe -m $m.file -ngl $cfg.ngl -p 512 -n 128 -r 2 -o ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (load_backend: l...cl\ggml-rpc.dll:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
Build with Macros:
  GGML_SYCL_DNNL: yes
  GGML_SYCL_F16: no
  GGML_SYCL_FORCE_MMQ: no
  GGML_SYCL_SUPPORT_XMX: yes
  GGML_SYCL_GRAPH: yes
  GGML_SYCL_SUPPORT_LEVEL_ZERO_API: yes
  GGML_SYCL_SUPPORT_VMM: yes
Running with Environment Variables:
  GGML_SYCL_DEBUG: 0
  GGML_SYCL_DEV_DEBUG: 0
  GGML_SYCL_FA_TILE_DEBUG: 0
  GGML_SYCL_DEV2DEV_MEMCPY: 0 (SYCL API)
  GGML_SYCL_GET_MEM_API: 0 (Level Zero API)
  GGML_SYCL_ENABLE_DNN: 1
  GGML_SYCL_FA_ONEDNN: 1
  GGML_SYCL_FA_ONEDNN_MAX_KV: 0
  GGML_SYCL_ENABLE_MKL_FA: 1
  GGML_SYCL_FA_DPAS: 1
  GGML_SYCL_MEMTRACE: 0
  GGML_SYCL_MEMTRACE_STEP: 64
  GGML_SYCL_ENABLE_FLASH_ATTN: 1
  GGML_SYCL_ENABLE_GRAPH: 0
  GGML_SYCL_GRAPH_EVICTION_TIMEOUT: 10
  GGML_SYCL_ENABLE_OPT: 1
  GGML_SYCL_XMX_GATHER_TYPES: -1
  GGML_SYCL_MMID_SCHED: 1
  GGML_SYCL_MMID_ESIMD: 1
  GGML_SYCL_XMX_GATHER_SHAPES: 255
  GGML_SYCL_DYNAMIC_PRECISION: F32
  GGML_SYCL_DYNAMIC_REQUIRED_PRECISION: F32
  GGML_SYCL_ENABLE_VMM: 1
  GGML_SYCL_ENABLE_FUSION: 1
  GGML_SYCL_FUSE_CONV_WINDOW: 1
  GGML_SYCL_UPLOAD_STAGING_SLOTS: 4
  GGML_SYCL_ENABLE_ESIMD: 1
  GGML_SYCL_MMVQ_WIDE: 1
  GGML_SYCL_ENABLE_XMX_ESIMD: 1
  GGML_SYCL_XMX_MAX_COLS: 80
  GGML_SYCL_XMX_GLU_MAX_COLS: 16
  GGML_SYCL_PRIORITIZE_DMMV: 0
  GGML_SYCL_USE_ASYNC_MEM_OP: 1
  GGML_SYCL_USE_LEVEL_ZERO_API: 1
  GGML_SYCL_USM_SYSTEM: 0
  GGML_SYCL_BMG_VRAM_CHECK: 1
  GGML_SYCL_ENABLE_HOST_PINNED_MEM: 1
  GGML_SYCL_HOST_PINNED_MEM_2G: 0
  GGML_SYCL_SPARSE_FA: 0
  GGML_SYCL_SPARSE_FA_DEBUG: 0
  GGML_SYCL_SPARSE_FA_MARGIN: 256
Found 1 SYCL devices:
|  |                   |                                       |       |Max    |        |Max  |Global |                
     |
|  |                   |                                       |       |compute|Max work|sub  |mem    |                
     |
|ID|        Device Type|                                   Name|Version|units  |group   |group|size   |       Driver ve
rsion|
|--|-------------------|---------------------------------------|-------|-------|--------|-----|-------|----------------
-----|
| 0| [level_zero:gpu:0]|                Intel Arc B580 Graphics|   20.1|    160|    1024|   32| 12452M|         1.15.39
183+1|
SYCL Optimization Feature:
|ID|        Device Type|Reorder|
|--|-------------------|-------|
| 0| [level_zero:gpu:0]|      Y|
load_backend: loaded SYCL backend from F:\nimay\bin\sycl\ggml-sycl.dll
load_backend: loaded CPU backend from F:\nimay\bin\sycl\ggml-cpu-icelake.dll
| model                          |       size |     params | backend    | ngl |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --------------: | -------------------: |
| qwen35 9B Q4_K - Medium        |   5.28 GiB |     8.95 B | SYCL       |   0 |           pp512 |        388.04 ┬▒ 7.20 |
| qwen35 9B Q4_K - Medium        |   5.28 GiB |     8.95 B | SYCL       |   0 |           tg128 |          7.20 ┬▒ 0.04 |

build: 918fe468d (12843)


### SYCL (-ngl 99)
llama-bench.exe : load_backend: loaded RPC backend from F:\nimay\bin\sycl\ggml-rpc.dll
At F:\nimay\bench\bench-cpu-gpu.ps1:29 char:14
+ ...        $o = & $cfg.exe -m $m.file -ngl $cfg.ngl -p 512 -n 128 -r 2 -o ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (load_backend: l...cl\ggml-rpc.dll:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
Build with Macros:
  GGML_SYCL_DNNL: yes
  GGML_SYCL_F16: no
  GGML_SYCL_FORCE_MMQ: no
  GGML_SYCL_SUPPORT_XMX: yes
  GGML_SYCL_GRAPH: yes
  GGML_SYCL_SUPPORT_LEVEL_ZERO_API: yes
  GGML_SYCL_SUPPORT_VMM: yes
Running with Environment Variables:
  GGML_SYCL_DEBUG: 0
  GGML_SYCL_DEV_DEBUG: 0
  GGML_SYCL_FA_TILE_DEBUG: 0
  GGML_SYCL_DEV2DEV_MEMCPY: 0 (SYCL API)
  GGML_SYCL_GET_MEM_API: 0 (Level Zero API)
  GGML_SYCL_ENABLE_DNN: 1
  GGML_SYCL_FA_ONEDNN: 1
  GGML_SYCL_FA_ONEDNN_MAX_KV: 0
  GGML_SYCL_ENABLE_MKL_FA: 1
  GGML_SYCL_FA_DPAS: 1
  GGML_SYCL_MEMTRACE: 0
  GGML_SYCL_MEMTRACE_STEP: 64
  GGML_SYCL_ENABLE_FLASH_ATTN: 1
  GGML_SYCL_ENABLE_GRAPH: 0
  GGML_SYCL_GRAPH_EVICTION_TIMEOUT: 10
  GGML_SYCL_ENABLE_OPT: 1
  GGML_SYCL_XMX_GATHER_TYPES: -1
  GGML_SYCL_MMID_SCHED: 1
  GGML_SYCL_MMID_ESIMD: 1
  GGML_SYCL_XMX_GATHER_SHAPES: 255
  GGML_SYCL_DYNAMIC_PRECISION: F32
  GGML_SYCL_DYNAMIC_REQUIRED_PRECISION: F32
  GGML_SYCL_ENABLE_VMM: 1
  GGML_SYCL_ENABLE_FUSION: 1
  GGML_SYCL_FUSE_CONV_WINDOW: 1
  GGML_SYCL_UPLOAD_STAGING_SLOTS: 4
  GGML_SYCL_ENABLE_ESIMD: 1
  GGML_SYCL_MMVQ_WIDE: 1
  GGML_SYCL_ENABLE_XMX_ESIMD: 1
  GGML_SYCL_XMX_MAX_COLS: 80
  GGML_SYCL_XMX_GLU_MAX_COLS: 16
  GGML_SYCL_PRIORITIZE_DMMV: 0
  GGML_SYCL_USE_ASYNC_MEM_OP: 1
  GGML_SYCL_USE_LEVEL_ZERO_API: 1
  GGML_SYCL_USM_SYSTEM: 0
  GGML_SYCL_BMG_VRAM_CHECK: 1
  GGML_SYCL_ENABLE_HOST_PINNED_MEM: 1
  GGML_SYCL_HOST_PINNED_MEM_2G: 0
  GGML_SYCL_SPARSE_FA: 0
  GGML_SYCL_SPARSE_FA_DEBUG: 0
  GGML_SYCL_SPARSE_FA_MARGIN: 256
Found 1 SYCL devices:
|  |                   |                                       |       |Max    |        |Max  |Global |                
     |
|  |                   |                                       |       |compute|Max work|sub  |mem    |                
     |
|ID|        Device Type|                                   Name|Version|units  |group   |group|size   |       Driver ve
rsion|
|--|-------------------|---------------------------------------|-------|-------|--------|-----|-------|----------------
-----|
| 0| [level_zero:gpu:0]|                Intel Arc B580 Graphics|   20.1|    160|    1024|   32| 12452M|         1.15.39
183+1|
SYCL Optimization Feature:
|ID|        Device Type|Reorder|
|--|-------------------|-------|
| 0| [level_zero:gpu:0]|      Y|
load_backend: loaded SYCL backend from F:\nimay\bin\sycl\ggml-sycl.dll
load_backend: loaded CPU backend from F:\nimay\bin\sycl\ggml-cpu-icelake.dll
| model                          |       size |     params | backend    | ngl |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --------------: | -------------------: |
| qwen35 9B Q4_K - Medium        |   5.28 GiB |     8.95 B | SYCL       |  99 |           pp512 |        823.62 ┬▒ 0.94 |
| qwen35 9B Q4_K - Medium        |   5.28 GiB |     8.95 B | SYCL       |  99 |           tg128 |         67.69 ┬▒ 2.27 |

build: 918fe468d (12843)


### Vulkan (-ngl 99)
llama-bench.exe : load_backend: loaded RPC backend from F:\nimay\bin\vulkan\ggml-rpc.dll
At F:\nimay\bench\bench-cpu-gpu.ps1:29 char:14
+ ...        $o = & $cfg.exe -m $m.file -ngl $cfg.ngl -p 512 -n 128 -r 2 -o ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (load_backend: l...an\ggml-rpc.dll:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
ggml_vulkan: Found 1 Vulkan devices:
ggml_vulkan: 0 = Intel(R) Arc(TM) B580 Graphics (Intel Corporation) | uma: 0 | rebar: 1 | fp16: 1 | bf16: 0 | fp4: 0 | 
warp size: 32 | shared memory: 49152 | int dot: 1 | matrix cores: KHR_coopmat
load_backend: loaded Vulkan backend from F:\nimay\bin\vulkan\ggml-vulkan.dll
load_backend: loaded CPU backend from F:\nimay\bin\vulkan\ggml-cpu-icelake.dll
| model                          |       size |     params | backend    | ngl |            test |                  t/s |
| ------------------------------ | ---------: | ---------: | ---------- | --: | --------------: | -------------------: |
| qwen35 9B Q4_K - Medium        |   5.28 GiB |     8.95 B | Vulkan     |  99 |           pp512 |        692.26 ┬▒ 6.96 |
| qwen35 9B Q4_K - Medium        |   5.28 GiB |     8.95 B | Vulkan     |  99 |           tg128 |        51.55 ┬▒ 14.82 |

build: 918fe468d (12843)


