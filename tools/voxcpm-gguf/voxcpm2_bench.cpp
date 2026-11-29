// Nimay benchmark harness for VoxCPM2 GGUF (llama.cpp-omni runtime).
//
// Measures, per sentence: non-streaming generation time / audio duration / RTF,
// streaming time-to-first-audio (TTFA) and streaming total. Writes 32-bit float WAVs.
//
// Usage:
//   voxcpm2-bench <base_lm.gguf> <acoustic.gguf> <texts.tsv> <outdir>
//                 [--cpu] [--steps N] [--timesteps N] [--cfg F] [--seed N]
//
// texts.tsv: one "id<TAB>text" per line, UTF-8.

#include "voxcpm2_runtime.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

namespace {

double now_ms() {
    using namespace std::chrono;
    return duration<double, std::milli>(steady_clock::now().time_since_epoch()).count();
}

struct Utterance {
    std::string id;
    std::string text;
};

std::vector<Utterance> load_tsv(const char * path) {
    std::ifstream f(path, std::ios::binary);
    std::vector<Utterance> out;
    if (!f) {
        std::fprintf(stderr, "cannot open %s\n", path);
        return out;
    }
    std::string line;
    while (std::getline(f, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty() || line[0] == '#') continue;
        const auto tab = line.find('\t');
        if (tab == std::string::npos) continue;
        out.push_back({line.substr(0, tab), line.substr(tab + 1)});
    }
    return out;
}

// 32-bit IEEE float mono WAV so the audio is bit-comparable with the PyTorch runs.
bool write_wav_f32(const std::string & path, const std::vector<float> & pcm, int sample_rate) {
    std::ofstream f(path, std::ios::binary);
    if (!f) return false;
    const int32_t n_samples = static_cast<int32_t>(pcm.size());
    const int32_t data_size = n_samples * 4;
    const int32_t byte_rate = sample_rate * 4;
    const int32_t chunk_size = 36 + data_size;

    auto w32 = [&](int32_t v) { f.write(reinterpret_cast<const char *>(&v), 4); };
    auto w16 = [&](int16_t v) { f.write(reinterpret_cast<const char *>(&v), 2); };

    f.write("RIFF", 4); w32(chunk_size); f.write("WAVE", 4);
    f.write("fmt ", 4); w32(16); w16(3); w16(1); w32(sample_rate); w32(byte_rate); w16(4); w16(32);
    f.write("data", 4); w32(data_size);
    f.write(reinterpret_cast<const char *>(pcm.data()), data_size);
    return true;
}

void audio_stats(const std::vector<float> & pcm, double & rms, double & peak) {
    double acc = 0.0;
    peak = 0.0;
    for (float v : pcm) {
        acc += static_cast<double>(v) * v;
        peak = std::max(peak, std::fabs(static_cast<double>(v)));
    }
    rms = pcm.empty() ? 0.0 : std::sqrt(acc / static_cast<double>(pcm.size()));
}

}  // namespace

int main(int argc, char ** argv) {
    ggml_time_init();

    std::vector<std::string> pos;
    bool use_gpu = true;
    int max_steps = 200;
    int timesteps = 10;
    float cfg = 2.0f;
    int seed = 42;

    for (int i = 1; i < argc; ++i) {
        const std::string a = argv[i];
        if (a == "--cpu") { use_gpu = false; }
        else if (a == "--steps" && i + 1 < argc) { max_steps = std::atoi(argv[++i]); }
        else if (a == "--timesteps" && i + 1 < argc) { timesteps = std::atoi(argv[++i]); }
        else if (a == "--cfg" && i + 1 < argc) { cfg = static_cast<float>(std::atof(argv[++i])); }
        else if (a == "--seed" && i + 1 < argc) { seed = std::atoi(argv[++i]); }
        else { pos.push_back(a); }
    }
    if (pos.size() < 4) {
        std::fprintf(stderr, "usage: %s <base_lm.gguf> <acoustic.gguf> <texts.tsv> <outdir> [--cpu]\n", argv[0]);
        return 2;
    }

    const std::string base_lm   = pos[0];
    const std::string acoustic  = pos[1];
    const std::string texts     = pos[2];
    const std::string outdir    = pos[3];

    const double t_proc = now_ms();

    VoxCPM2Runtime runtime;
    if (!runtime.init(base_lm, acoustic, -1, use_gpu)) {
        std::fprintf(stderr, "init failed: %s\n", runtime.last_error().c_str());
        return 1;
    }
    const double load_ms = now_ms() - t_proc;
    const int sr = runtime.sample_rate();

    std::printf("{\"ev\":\"init\",\"backend\":\"%s\",\"load_ms\":%.1f,\"sample_rate\":%d,"
                "\"feat_dim\":%d,\"patch_size\":%d}\n",
                use_gpu ? "gpu" : "cpu", load_ms, sr, runtime.feat_dim(), runtime.patch_size());
    std::fflush(stdout);

    auto utterances = load_tsv(texts.c_str());
    if (utterances.empty()) {
        std::fprintf(stderr, "no utterances in %s\n", texts.c_str());
        return 1;
    }

    VoxCPM2GenerateParams params;
    params.max_steps           = max_steps;
    params.inference_timesteps = timesteps;
    params.cfg_value           = cfg;
    params.temperature         = 1.0f;
    params.seed                = static_cast<uint32_t>(seed);

    // Warmup (excluded from statistics), mirrors the PyTorch bench.
    {
        const double t0 = now_ms();
        auto wav = runtime.generate("Hei, dette er en kort oppvarming.", params);
        const double dt = now_ms() - t0;
        const double dur = sr > 0 ? static_cast<double>(wav.size()) / sr : 0.0;
        std::printf("{\"ev\":\"warmup\",\"ms\":%.1f,\"audio_s\":%.3f}\n", dt, dur);
        std::fflush(stdout);
    }

    for (const auto & u : utterances) {
        const double t0 = now_ms();
        std::vector<float> wav = runtime.generate(u.text, params);
        const double dt = now_ms() - t0;
        const double dur = sr > 0 ? static_cast<double>(wav.size()) / sr : 0.0;
        double rms = 0.0, peak = 0.0;
        audio_stats(wav, rms, peak);
        write_wav_f32(outdir + "\\" + u.id + ".wav", wav, sr);
        std::printf("{\"ev\":\"utt\",\"id\":\"%s\",\"gen_ms\":%.1f,\"audio_s\":%.3f,"
                    "\"rtf\":%.4f,\"rms\":%.5f,\"peak\":%.5f,\"n_samples\":%zu}\n",
                    u.id.c_str(), dt, dur, dur > 0 ? dt / 1000.0 / dur : 0.0, rms, peak, wav.size());
        std::fflush(stdout);
    }

    for (const auto & u : utterances) {
        const double t0 = now_ms();
        double ttfa = -1.0;
        size_t total_samples = 0;
        std::vector<float> all;
        const bool ok = runtime.generate_streaming(
            u.text,
            [&](const std::vector<float> & chunk, bool /*is_final*/) {
                if (ttfa < 0.0) ttfa = now_ms() - t0;
                total_samples += chunk.size();
                all.insert(all.end(), chunk.begin(), chunk.end());
                return true;
            },
            params);
        const double dt = now_ms() - t0;
        const double dur = sr > 0 ? static_cast<double>(total_samples) / sr : 0.0;
        std::printf("{\"ev\":\"stream\",\"id\":\"%s\",\"ok\":%s,\"ttfa_ms\":%.1f,\"total_ms\":%.1f,"
                    "\"audio_s\":%.3f,\"rtf\":%.4f}\n",
                    u.id.c_str(), ok ? "true" : "false", ttfa, dt, dur,
                    dur > 0 ? dt / 1000.0 / dur : 0.0);
        std::fflush(stdout);
    }

    std::printf("{\"ev\":\"done\",\"total_ms\":%.1f}\n", now_ms() - t_proc);
    std::fflush(stdout);
    runtime.free();
    std::_Exit(0);
}
