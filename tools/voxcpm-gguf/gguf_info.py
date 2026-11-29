"""Minimal GGUF header/tensor-type inspector (no third-party deps).

Prints metadata key/values that matter for quant verification plus a count of
tensors per ggml type, so a "Q8_0" filename can be checked against the file.
"""
import struct
import sys

GGML_TYPE_NAMES = {
    0: "F32", 1: "F16", 2: "Q4_0", 3: "Q4_1", 6: "Q5_0", 7: "Q5_1",
    8: "Q8_0", 9: "Q8_1", 10: "Q2_K", 11: "Q3_K", 12: "Q4_K", 13: "Q5_K",
    14: "Q6_K", 15: "Q8_K", 16: "IQ2_XXS", 17: "IQ2_XS", 18: "IQ3_XXS",
    19: "IQ1_S", 20: "IQ4_NL", 21: "IQ3_S", 22: "IQ2_S", 23: "IQ4_XS",
    24: "I8", 25: "I16", 26: "I32", 27: "I64", 28: "F64", 29: "IQ1_M",
    30: "BF16", 31: "Q4_0_4_4", 32: "Q4_0_4_8", 33: "Q4_0_8_8",
    34: "TQ1_0", 35: "TQ2_0", 36: "IQ4_NL_4_4", 37: "IQ4_NL_4_8",
    38: "IQ4_NL_8_8", 39: "MXFP4",
}

# ggml type sizes (block_size, type_size)
GGML_TYPE_SIZE = {
    0: (1, 4), 1: (1, 2), 2: (32, 18), 3: (32, 20), 6: (32, 22), 7: (32, 24),
    8: (32, 34), 9: (32, 40), 10: (256, 84), 11: (256, 110), 12: (256, 144),
    13: (256, 176), 14: (256, 210), 15: (256, 292), 30: (1, 2),
}


class Reader:
    def __init__(self, f):
        self.f = f

    def read(self, n):
        b = self.f.read(n)
        if len(b) != n:
            raise EOFError("short read")
        return b

    def u32(self):
        return struct.unpack("<I", self.read(4))[0]

    def u64(self):
        return struct.unpack("<Q", self.read(8))[0]

    def i32(self):
        return struct.unpack("<i", self.read(4))[0]

    def i64(self):
        return struct.unpack("<q", self.read(8))[0]

    def f32(self):
        return struct.unpack("<f", self.read(4))[0]

    def f64(self):
        return struct.unpack("<d", self.read(8))[0]

    def string(self):
        n = self.u64()
        return self.read(n).decode("utf-8", "replace")

    def value(self, t):
        if t == 0: return self.read(1)[0]
        if t == 1: return struct.unpack("<b", self.read(1))[0]
        if t == 2: return struct.unpack("<H", self.read(2))[0]
        if t == 3: return struct.unpack("<h", self.read(2))[0]
        if t == 4: return self.u32()
        if t == 5: return self.i32()
        if t == 6: return self.f32()
        if t == 7: return bool(self.read(1)[0])
        if t == 8: return self.string()
        if t == 9:
            et = self.u32(); n = self.u64()
            return [self.value(et) for _ in range(n)]
        if t == 10: return self.u64()
        if t == 11: return self.i64()
        if t == 12: return self.f64()
        raise ValueError("unknown kv type %d" % t)


def main(path):
    with open(path, "rb") as f:
        r = Reader(f)
        magic = r.read(4)
        if magic != b"GGUF":
            print("not a GGUF file:", magic)
            return 1
        version = r.u32()
        n_tensors = r.u64()
        n_kv = r.u64()
        print("file: %s" % path)
        print("gguf version: %d  tensors: %d  kv: %d" % (version, n_tensors, n_kv))
        kv = {}
        for _ in range(n_kv):
            key = r.string()
            typ = r.u32()
            kv[key] = r.value(typ)
        keys = [k for k in kv if k.startswith("general.") or k.startswith("voxcpm")]
        for k in sorted(keys):
            v = kv[k]
            if isinstance(v, list) and len(v) > 12:
                v = v[:12] + ["..."]
            print("  %-40s = %s" % (k, v))
        type_counts = {}
        total_bytes = 0
        for _ in range(n_tensors):
            name = r.string()
            n_dims = r.u32()
            dims = [r.u64() for _ in range(n_dims)]
            ttype = r.u32()
            offset = r.u64()
            type_counts[ttype] = type_counts.get(ttype, 0) + 1
            if ttype in GGML_TYPE_SIZE:
                bs, ts = GGML_TYPE_SIZE[ttype]
                ne = 1
                for d in dims:
                    ne *= d
                total_bytes += ne // bs * ts
            if ttype not in GGML_TYPE_NAMES:
                print("  ? tensor %-50s type=%d dims=%s" % (name, ttype, dims))
        print("tensor types:")
        for t, c in sorted(type_counts.items(), key=lambda x: -x[1]):
            print("  %-8s %5d tensors" % (GGML_TYPE_NAMES.get(t, str(t)), c))
        print("approx tensor bytes: %.3f GB" % (total_bytes / 1e9))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
