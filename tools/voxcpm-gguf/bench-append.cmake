
# --- Nimay: VoxCPM2 benchmark harness (added for the Q8 GGUF / Arc B580 evaluation) ---
set(TARGET_VOXCPM2_BENCH voxcpm2-bench)
add_executable         (${TARGET_VOXCPM2_BENCH} voxcpm2/voxcpm2_bench.cpp)
set_target_properties  (${TARGET_VOXCPM2_BENCH} PROPERTIES OUTPUT_NAME voxcpm2-bench)
target_link_libraries  (${TARGET_VOXCPM2_BENCH} PRIVATE voxcpm2_runtime llama-common ggml Threads::Threads)
target_include_directories(${TARGET_VOXCPM2_BENCH} PRIVATE voxcpm2)
target_compile_features(${TARGET_VOXCPM2_BENCH} PRIVATE cxx_std_17)
