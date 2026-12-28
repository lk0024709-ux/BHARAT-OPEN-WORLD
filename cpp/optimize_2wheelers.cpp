// BHARAT: OPEN WORLD — C++20 Two-Wheeler GLB Normalizer & Multi-Zone PBR Assigner
// Preserves full sculpted geometry of Jupiter_fixed.glb & Splender_no_land.glb,
// rotates +X (front) -> -Z (Godot forward), scales to realistic Indian vehicle dims,
// grounds tires at Y=0, computes smooth area-weighted normals + UVs, and assigns PBR zones.

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>

namespace fs = std::filesystem;

struct Vec2 { float x, y; };
struct Vec3 {
    float x, y, z;
    Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator*(float s) const { return {x * s, y * s, z * s}; }
};

static Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}

static Vec3 normalize(const Vec3& v) {
    float len = std::sqrt(v.x * v.x + v.y * v.y + v.z * v.z);
    if (len < 1e-8f) return {0.0f, 1.0f, 0.0f};
    return {v.x / len, v.y / len, v.z / len};
}

static size_t findJsonIntAfter(const std::string& js, const std::string& key, size_t startPos = 0) {
    size_t k = js.find("\"" + key + "\"", startPos);
    if (k == std::string::npos) return std::string::npos;
    size_t colon = js.find(':', k);
    if (colon == std::string::npos) return std::string::npos;
    size_t p = colon + 1;
    while (p < js.size() && (js[p] == ' ' || js[p] == '\t' || js[p] == '\n' || js[p] == '\r')) ++p;
    return std::stoull(js.substr(p));
}

struct RawMesh {
    std::vector<Vec3> positions;
    std::vector<uint32_t> indices;
};

static bool loadRawGlb(const fs::path& inPath, RawMesh& out) {
    std::ifstream f(inPath, std::ios::binary);
    if (!f) return false;
    std::vector<uint8_t> bytes((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    if (bytes.size() < 28) return false;
    uint32_t magic = 0, ver = 0;
    std::memcpy(&magic, bytes.data(), 4);
    std::memcpy(&ver, bytes.data() + 4, 4);
    if (magic != 0x46546C67 || ver != 2) return false;

    uint32_t jsonLen = 0;
    std::memcpy(&jsonLen, bytes.data() + 12, 4);
    std::string js(reinterpret_cast<const char*>(bytes.data() + 20), jsonLen);
    const uint8_t* bin = bytes.data() + 20 + jsonLen + 8;

    auto parseArrayItems = [&](const std::string& arrName) -> std::vector<std::string> {
        std::vector<std::string> items;
        size_t pos = js.find("\"" + arrName + "\"");
        if (pos == std::string::npos) return items;
        size_t lb = js.find('[', pos);
        int depth = 0;
        size_t objStart = std::string::npos;
        for (size_t i = lb + 1; i < js.size(); ++i) {
            if (js[i] == '{') {
                if (depth == 0) objStart = i;
                ++depth;
            } else if (js[i] == '}') {
                --depth;
                if (depth == 0 && objStart != std::string::npos) {
                    items.push_back(js.substr(objStart, i - objStart + 1));
                    objStart = std::string::npos;
                }
            } else if (js[i] == ']' && depth == 0) break;
        }
        return items;
    };

    size_t primPos = js.find("\"primitives\"");
    size_t idxAccId = findJsonIntAfter(js, "indices", primPos);
    size_t posAccId = findJsonIntAfter(js, "POSITION", primPos);
    auto accessors = parseArrayItems("accessors");
    auto bufferViews = parseArrayItems("bufferViews");
    if (idxAccId >= accessors.size() || posAccId >= accessors.size()) return false;

    auto readAccMeta = [&](const std::string& s) {
        struct M { size_t bv, compType, count, byteOff; } m{};
        m.bv = findJsonIntAfter(s, "bufferView");
        m.compType = findJsonIntAfter(s, "componentType");
        m.count = findJsonIntAfter(s, "count");
        size_t bo = findJsonIntAfter(s, "byteOffset");
        m.byteOff = (bo == std::string::npos) ? 0 : bo;
        return m;
    };
    auto idxMeta = readAccMeta(accessors[idxAccId]);
    auto posMeta = readAccMeta(accessors[posAccId]);
    auto getBvOff = [&](size_t id) -> size_t {
        size_t bo = findJsonIntAfter(bufferViews[id], "byteOffset");
        return (bo == std::string::npos) ? 0 : bo;
    };

    out.positions.resize(posMeta.count);
    std::memcpy(out.positions.data(), bin + getBvOff(posMeta.bv) + posMeta.byteOff, posMeta.count * sizeof(Vec3));
    out.indices.resize(idxMeta.count);
    if (idxMeta.compType == 5125) {
        std::memcpy(out.indices.data(), bin + getBvOff(idxMeta.bv) + idxMeta.byteOff, idxMeta.count * sizeof(uint32_t));
    } else if (idxMeta.compType == 5123) {
        std::vector<uint16_t> tmp(idxMeta.count);
        std::memcpy(tmp.data(), bin + getBvOff(idxMeta.bv) + idxMeta.byteOff, idxMeta.count * sizeof(uint16_t));
        for (size_t i = 0; i < idxMeta.count; ++i) out.indices[i] = tmp[i];
    } else return false;
    return true;
}

struct MaterialDef {
    std::string name;
    std::array<float, 4> baseColor;
    float metallic;
    float roughness;
    std::array<float, 3> emissive{0, 0, 0};
    int baseColorTex = -1;
    int normalTex = -1;
    int ormTex = -1;
};

static bool readFileBytes(const fs::path& p, std::vector<uint8_t>& out) {
    std::ifstream f(p, std::ios::binary | std::ios::ate);
    if (!f) return false;
    auto sz = f.tellg();
    if (sz <= 0) return false;
    out.resize(static_cast<size_t>(sz));
    f.seekg(0);
    return static_cast<bool>(f.read(reinterpret_cast<char*>(out.data()), sz));
}

struct PartOut {
    int matIdx = 0;
    std::vector<Vec3> positions;
    std::vector<Vec3> normals;
    std::vector<Vec2> uvs;
    std::vector<uint32_t> indices;
};

int main(int argc, char** argv) {
    if (argc < 4) {
        std::cerr << "Usage: optimize_2wheelers <input.glb> <output.glb> <preset: jupiter|splendor> [tex_prefix]\n";
        return 1;
    }
    fs::path inPath = argv[1];
    fs::path outPath = argv[2];
    std::string preset = argv[3];
    std::string texPrefix = (argc >= 5) ? argv[4] : "";
    bool isJupiter = (preset == "jupiter");
    bool hasTextures = !texPrefix.empty();

    RawMesh raw;
    if (!loadRawGlb(inPath, raw)) {
        std::cerr << "Failed to load " << inPath << "\n";
        return 1;
    }

    // Rotate +X (front) -> -Z (Godot forward), Z -> X (width), scale uniformly to realistic height/length
    Vec3 bmin = raw.positions[0], bmax = raw.positions[0];
    for (const auto& v : raw.positions) {
        bmin.x = std::min(bmin.x, v.x); bmin.y = std::min(bmin.y, v.y); bmin.z = std::min(bmin.z, v.z);
        bmax.x = std::max(bmax.x, v.x); bmax.y = std::max(bmax.y, v.y); bmax.z = std::max(bmax.z, v.z);
    }
    float targetLen = isJupiter ? 1.83f : 2.00f;
    float targetHt  = isJupiter ? 1.16f : 1.08f;
    float targetWid = isJupiter ? 0.68f : 0.72f;
    float sx = targetWid / std::max(0.01f, bmax.z - bmin.z);
    float sy = targetHt  / std::max(0.01f, bmax.y - bmin.y);
    float sz = targetLen / std::max(0.01f, bmax.x - bmin.x);
    // Keep aspect nearly uniform while hitting target length/height cleanly
    float sUniform = 0.5f * (sy + sz);
    sx = std::min(sx, sUniform * 1.15f);
    float cx = 0.5f * (bmin.x + bmax.x);
    float cz = 0.5f * (bmin.z + bmax.z);

    float normMinY = 1e9f, normMaxY = -1e9f, normMinZ = 1e9f, normMaxZ = -1e9f;
    for (auto& v : raw.positions) {
        float nx = (v.z - cz) * sx;
        float ny = (v.y - bmin.y) * sy;
        float nz = -(v.x - cx) * sz;
        v = {nx, ny, nz};
        normMinY = std::min(normMinY, ny);
        normMaxY = std::max(normMaxY, ny);
        normMinZ = std::min(normMinZ, nz);
        normMaxZ = std::max(normMaxZ, nz);
    }
    float spanY = std::max(0.01f, normMaxY - normMinY);
    float spanZ = std::max(0.01f, normMaxZ - normMinZ);

    // Smooth area-weighted vertex normals
    std::vector<Vec3> normals(raw.positions.size(), {0, 0, 0});
    for (size_t i = 0; i + 2 < raw.indices.size(); i += 3) {
        uint32_t ia = raw.indices[i], ib = raw.indices[i + 1], ic = raw.indices[i + 2];
        Vec3 fn = cross(raw.positions[ib] - raw.positions[ia], raw.positions[ic] - raw.positions[ia]);
        normals[ia] = normals[ia] + fn;
        normals[ib] = normals[ib] + fn;
        normals[ic] = normals[ic] + fn;
    }
    for (auto& n : normals) n = normalize(n);

    std::vector<MaterialDef> mats;
    if (hasTextures) {
        std::string label = isJupiter ? "JupiterTexturedBodyPBR" : "SplendorTexturedBodyPBR";
        mats = {
            {label, {1.0f, 1.0f, 1.0f, 1.0f}, 1.0f, 1.0f, {0, 0, 0}, 0, 1, 2},
            {isJupiter ? "JupiterHeadlampPBR" : "SplendorHeadlampPBR",
             {1.00f, 0.96f, 0.85f, 1.0f}, 0.10f, 0.08f, {1.0f, 0.93f, 0.78f}},
            {isJupiter ? "JupiterTaillightPBR" : "SplendorTaillightPBR",
             {0.88f, 0.06f, 0.06f, 1.0f}, 0.10f, 0.12f, {0.9f, 0.06f, 0.06f}},
        };
    } else if (isJupiter) {
        mats = {
            {"JupiterMidnightBodyPBR", {0.22f, 0.25f, 0.31f, 1.0f}, 0.65f, 0.22f},
            {"JupiterMatteTrimPBR",    {0.08f, 0.09f, 0.11f, 1.0f}, 0.04f, 0.68f},
            {"JupiterSeatLeatherPBR",  {0.20f, 0.12f, 0.08f, 1.0f}, 0.00f, 0.56f},
            {"JupiterTireRubberPBR",   {0.05f, 0.05f, 0.06f, 1.0f}, 0.00f, 0.88f},
            {"JupiterAlloyChromePBR",  {0.78f, 0.80f, 0.84f, 1.0f}, 0.94f, 0.20f},
            {"JupiterHeadlampPBR",     {1.00f, 0.97f, 0.88f, 1.0f}, 0.10f, 0.08f, {1.0f, 0.94f, 0.80f}},
            {"JupiterTaillightPBR",    {0.88f, 0.06f, 0.06f, 1.0f}, 0.10f, 0.12f, {0.9f, 0.06f, 0.06f}},
        };
    } else {
        mats = {
            {"SplendorGlossBlackPBR",  {0.07f, 0.08f, 0.10f, 1.0f}, 0.58f, 0.18f},
            {"SplendorCrimsonDecalPBR",{0.76f, 0.07f, 0.07f, 1.0f}, 0.45f, 0.22f},
            {"SplendorChromeAlloyPBR", {0.80f, 0.82f, 0.86f, 1.0f}, 0.95f, 0.18f},
            {"SplendorEngineMetalPBR", {0.26f, 0.28f, 0.32f, 1.0f}, 0.80f, 0.36f},
            {"SplendorSeatLeatherPBR", {0.10f, 0.10f, 0.12f, 1.0f}, 0.00f, 0.56f},
            {"SplendorTireRubberPBR",  {0.05f, 0.05f, 0.06f, 1.0f}, 0.00f, 0.88f},
            {"SplendorPolymerTrimPBR", {0.09f, 0.09f, 0.11f, 1.0f}, 0.04f, 0.65f},
            {"SplendorHeadlampPBR",    {1.00f, 0.95f, 0.82f, 1.0f}, 0.10f, 0.08f, {1.0f, 0.92f, 0.72f}},
            {"SplendorTaillightPBR",   {0.88f, 0.06f, 0.06f, 1.0f}, 0.10f, 0.12f, {0.9f, 0.06f, 0.06f}},
        };
    }

    auto classifyJupiter = [&](Vec3 c) -> int {
        // Wheels: front around z=-0.62, rear around z=+0.58, y ~ 0.21
        float df = std::hypot(c.z + 0.62f, c.y - 0.21f);
        float dr = std::hypot(c.z - 0.58f, c.y - 0.21f);
        if (df < 0.13f || dr < 0.13f) return 4;               // Alloy wheel hub
        if ((df < 0.25f || dr < 0.25f) && c.y < 0.42f) return 3; // Rubber tires
        if (c.x > 0.13f && c.y < 0.38f && c.z > 0.15f) return 4; // Chrome exhaust muffler
        if (c.z < -0.58f && c.y > 0.84f && c.y < 1.08f && std::abs(c.x) < 0.10f) return 5; // Headlamp
        if (c.z >  0.80f && c.y > 0.60f && c.y < 0.78f && std::abs(c.x) < 0.10f) return 6; // Taillight
        if (c.y > 0.66f && c.y < 0.85f && c.z > -0.08f && c.z < 0.72f) return 2; // Seat leather
        if (c.y < 0.36f && c.z > -0.35f && c.z < 0.35f) return 1; // Floorboard matte black
        if (std::abs(c.x) > 0.22f && c.y > 0.88f) return 1;       // Grips / mirrors
        return 0;                                                 // Midnight Metallic Body
    };

    auto classifySplendor = [&](Vec3 c) -> int {
        float df = std::hypot(c.z + 0.68f, c.y - 0.28f);
        float dr = std::hypot(c.z - 0.68f, c.y - 0.28f);
        if (df < 0.16f || dr < 0.16f) return 2;               // Silver alloy rims
        if ((df < 0.31f || dr < 0.31f) && c.y < 0.56f) return 5; // Tires
        if (c.x > 0.08f && c.y < 0.34f && c.z > 0.02f) return 2; // Chrome exhaust
        if (c.z < -0.60f && c.y > 0.72f && c.y < 0.92f && std::abs(c.x) < 0.10f) return 7; // Headlamp
        if (c.z >  0.84f && c.y > 0.62f && c.y < 0.80f && std::abs(c.x) < 0.09f) return 8; // Taillight
        if (c.y > 0.66f && c.y < 0.85f && c.z > -0.02f && c.z < 0.78f) return 4; // Long seat
        if (c.y > 0.18f && c.y < 0.52f && std::abs(c.z) < 0.28f) return 3;       // Engine block
        if (c.y > 0.84f && std::abs(c.x) > 0.15f) return 6;                      // Handlebars/mirrors
        if (c.y > 0.60f && c.y < 0.76f && c.z > -0.45f && c.z < -0.06f && std::abs(c.x) > 0.09f) return 1; // Crimson tank accent
        return 0;                                                                // Gloss black body
    };

    int numMats = static_cast<int>(mats.size());
    std::vector<PartOut> parts(numMats);
    for (int m = 0; m < numMats; ++m) parts[m].matIdx = m;
    std::vector<std::unordered_map<uint32_t, uint32_t>> vmaps(numMats);

    for (size_t i = 0; i + 2 < raw.indices.size(); i += 3) {
        uint32_t ia = raw.indices[i], ib = raw.indices[i + 1], ic = raw.indices[i + 2];
        Vec3 c = (raw.positions[ia] + raw.positions[ib] + raw.positions[ic]) * (1.0f / 3.0f);
        int m = 0;
        if (hasTextures) {
            int rawZone = isJupiter ? classifyJupiter(c) : classifySplendor(c);
            int headZone = isJupiter ? 5 : 7;
            int tailZone = isJupiter ? 6 : 8;
            m = (rawZone == headZone) ? 1 : (rawZone == tailZone ? 2 : 0);
        } else {
            m = isJupiter ? classifyJupiter(c) : classifySplendor(c);
        }
        auto& p = parts[m];
        auto& vm = vmaps[m];
        for (uint32_t idx : {ia, ib, ic}) {
            auto it = vm.find(idx);
            if (it == vm.end()) {
                uint32_t nid = static_cast<uint32_t>(p.positions.size());
                vm[idx] = nid;
                const Vec3& vp = raw.positions[idx];
                p.positions.push_back(vp);
                p.normals.push_back(normals[idx]);
                // Side-projected planar UVs matching right-facing (+X in PNG -> -Z front in GLB) PBR sheets
                float u = std::clamp(1.0f - (vp.z - normMinZ) / spanZ, 0.002f, 0.998f);
                float v = std::clamp(1.0f - (vp.y - normMinY) / spanY, 0.002f, 0.998f);
                p.uvs.push_back({u, v});
                p.indices.push_back(nid);
            } else {
                p.indices.push_back(it->second);
            }
        }
    }

    // Write glTF 2.0 .glb
    std::vector<uint8_t> bin;
    struct BV { size_t offset, length; int target; };
    struct Acc { int bv, compType; size_t count; std::string type; bool hasMinMax; Vec3 bmin, bmax; };
    std::vector<BV> bvs;
    std::vector<Acc> accs;
    struct PrimJson { int pos, nrm, uv, idx, mat; };
    std::vector<PrimJson> prims;

    auto pad4 = [](std::vector<uint8_t>& b, uint8_t fill) { while (b.size() % 4 != 0) b.push_back(fill); };
    auto addView = [&](const void* ptr, size_t bytes, int target) -> int {
        pad4(bin, 0);
        size_t off = bin.size();
        const uint8_t* p = reinterpret_cast<const uint8_t*>(ptr);
        bin.insert(bin.end(), p, p + bytes);
        bvs.push_back({off, bytes, target});
        return static_cast<int>(bvs.size()) - 1;
    };

    size_t totalTris = 0;
    for (const auto& p : parts) {
        if (p.positions.empty() || p.indices.empty()) continue;
        totalTris += p.indices.size() / 3;
        Vec3 pmin = p.positions[0], pmax = p.positions[0];
        for (const auto& v : p.positions) {
            pmin.x = std::min(pmin.x, v.x); pmin.y = std::min(pmin.y, v.y); pmin.z = std::min(pmin.z, v.z);
            pmax.x = std::max(pmax.x, v.x); pmax.y = std::max(pmax.y, v.y); pmax.z = std::max(pmax.z, v.z);
        }
        int pbv = addView(p.positions.data(), p.positions.size() * sizeof(Vec3), 34962);
        int nbv = addView(p.normals.data(),   p.normals.size() * sizeof(Vec3),   34962);
        int ubv = addView(p.uvs.data(),       p.uvs.size() * sizeof(Vec2),       34962);
        int ibv = addView(p.indices.data(),   p.indices.size() * sizeof(uint32_t), 34963);

        int pa = static_cast<int>(accs.size()); accs.push_back({pbv, 5126, p.positions.size(), "VEC3", true, pmin, pmax});
        int na = static_cast<int>(accs.size()); accs.push_back({nbv, 5126, p.normals.size(),   "VEC3", false, {}, {}});
        int ua = static_cast<int>(accs.size()); accs.push_back({ubv, 5126, p.uvs.size(),       "VEC2", false, {}, {}});
        int ia = static_cast<int>(accs.size()); accs.push_back({ibv, 5125, p.indices.size(),   "SCALAR", false, {}, {}});
        prims.push_back({pa, na, ua, ia, p.matIdx});
    }
    std::vector<int> imgBvs;
    if (hasTextures) {
        const std::array<std::string, 3> suffixes = {"_albedo.png", "_normal.png", "_orm.png"};
        for (const auto& sfx : suffixes) {
            std::vector<uint8_t> png;
            fs::path tp = texPrefix + sfx;
            if (!readFileBytes(tp, png)) {
                std::cerr << "Failed to read texture: " << tp << "\n";
                return 1;
            }
            imgBvs.push_back(addView(png.data(), png.size(), 0));
        }
    }
    pad4(bin, 0);

    std::string nodeName = outPath.stem().string();
    std::ostringstream js;
    js << std::fixed << std::setprecision(5);
    js << "{\"asset\":{\"version\":\"2.0\",\"generator\":\"BHARAT C++20 2-Wheeler PBR\"},\"scene\":0,\"scenes\":[{\"nodes\":[0]}],";
    js << "\"nodes\":[{\"mesh\":0,\"name\":\"" << nodeName << "\"}],\"meshes\":[{\"name\":\"" << nodeName << "\",\"primitives\":[";
    for (size_t i = 0; i < prims.size(); ++i) {
        if (i) js << ",";
        js << "{\"attributes\":{\"POSITION\":" << prims[i].pos << ",\"NORMAL\":" << prims[i].nrm
           << ",\"TEXCOORD_0\":" << prims[i].uv << "},\"indices\":" << prims[i].idx << ",\"material\":" << prims[i].mat << "}";
    }
    js << "]}],\"materials\":[";
    for (size_t i = 0; i < mats.size(); ++i) {
        if (i) js << ",";
        const auto& m = mats[i];
        js << "{\"name\":\"" << m.name << "\",\"pbrMetallicRoughness\":{\"baseColorFactor\":["
           << m.baseColor[0] << "," << m.baseColor[1] << "," << m.baseColor[2] << "," << m.baseColor[3]
           << "],\"metallicFactor\":" << m.metallic << ",\"roughnessFactor\":" << m.roughness;
        if (m.baseColorTex >= 0) js << ",\"baseColorTexture\":{\"index\":" << m.baseColorTex << "}";
        if (m.ormTex >= 0)       js << ",\"metallicRoughnessTexture\":{\"index\":" << m.ormTex << "}";
        js << "}";
        if (m.normalTex >= 0) js << ",\"normalTexture\":{\"index\":" << m.normalTex << ",\"scale\":1.0}";
        if (m.ormTex >= 0)    js << ",\"occlusionTexture\":{\"index\":" << m.ormTex << ",\"strength\":1.0}";
        if (m.emissive[0] > 0 || m.emissive[1] > 0 || m.emissive[2] > 0) {
            js << ",\"emissiveFactor\":[" << m.emissive[0] << "," << m.emissive[1] << "," << m.emissive[2] << "]";
        }
        js << "}";
    }
    js << "]";
    if (!imgBvs.empty()) {
        js << ",\"samplers\":[{\"magFilter\":9729,\"minFilter\":9987,\"wrapS\":33071,\"wrapT\":33071}]";
        js << ",\"images\":[";
        for (size_t i = 0; i < imgBvs.size(); ++i) {
            if (i) js << ",";
            js << "{\"bufferView\":" << imgBvs[i] << ",\"mimeType\":\"image/png\"}";
        }
        js << "],\"textures\":[";
        for (size_t i = 0; i < imgBvs.size(); ++i) {
            if (i) js << ",";
            js << "{\"sampler\":0,\"source\":" << i << "}";
        }
        js << "]";
    }
    js << ",\"buffers\":[{\"byteLength\":" << bin.size() << "}],\"bufferViews\":[";
    for (size_t i = 0; i < bvs.size(); ++i) {
        if (i) js << ",";
        js << "{\"buffer\":0,\"byteOffset\":" << bvs[i].offset << ",\"byteLength\":" << bvs[i].length;
        if (bvs[i].target != 0) js << ",\"target\":" << bvs[i].target;
        js << "}";
    }
    js << "],\"accessors\":[";
    for (size_t i = 0; i < accs.size(); ++i) {
        if (i) js << ",";
        const auto& a = accs[i];
        js << "{\"bufferView\":" << a.bv << ",\"componentType\":" << a.compType << ",\"count\":" << a.count << ",\"type\":\"" << a.type << "\"";
        if (a.hasMinMax) {
            js << ",\"min\":[" << a.bmin.x << "," << a.bmin.y << "," << a.bmin.z << "]"
               << ",\"max\":[" << a.bmax.x << "," << a.bmax.y << "," << a.bmax.z << "]";
        }
        js << "}";
    }
    js << "]}";

    std::string jstr = js.str();
    std::vector<uint8_t> jb(jstr.begin(), jstr.end());
    pad4(jb, ' ');
    uint32_t totalLen = static_cast<uint32_t>(12 + 8 + jb.size() + 8 + bin.size());
    fs::create_directories(outPath.parent_path());
    std::ofstream out(outPath, std::ios::binary);
    auto wu32 = [&](uint32_t v) { out.write(reinterpret_cast<const char*>(&v), 4); };
    wu32(0x46546C67); wu32(2); wu32(totalLen);
    wu32(static_cast<uint32_t>(jb.size())); wu32(0x4E4F534A);
    out.write(reinterpret_cast<const char*>(jb.data()), jb.size());
    wu32(static_cast<uint32_t>(bin.size())); wu32(0x004E4942);
    out.write(reinterpret_cast<const char*>(bin.data()), bin.size());

    std::cout << "Built " << outPath << " (" << totalTris << " tris, " << (totalLen / 1024) << " KB, " << prims.size() << " PBR zones)\n";
    return 0;
}
