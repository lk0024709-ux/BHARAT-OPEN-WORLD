// BHARAT: OPEN WORLD — C++20 Sculpted Mesh Optimizer & PBR Material Assigner
// Reads a raw untextured high-poly .glb (like white_mesh.glb), decimates it via
// 3D spatial vertex clustering for Android 30+ FPS mobile budgets (<15k tris),
// normalizes scale/pivot (1.78m tall, feet at Y=0), computes smooth area-weighted
// vertex normals, generates UVs, and partitions into realistic PBR material zones.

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

constexpr float kPi = 3.14159265358979323846f;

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

// Minimal JSON value extractor for standard trimesh glTF 2.0 header fields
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
    if (!f) {
        std::cerr << "Cannot open input GLB: " << inPath << "\n";
        return false;
    }
    std::vector<uint8_t> bytes((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    if (bytes.size() < 28) return false;

    uint32_t magic = 0, ver = 0, totalLen = 0;
    std::memcpy(&magic, bytes.data(), 4);
    std::memcpy(&ver, bytes.data() + 4, 4);
    std::memcpy(&totalLen, bytes.data() + 8, 4);
    if (magic != 0x46546C67 || ver != 2) {
        std::cerr << "Invalid GLB header\n";
        return false;
    }

    uint32_t jsonLen = 0, jsonType = 0;
    std::memcpy(&jsonLen, bytes.data() + 12, 4);
    std::memcpy(&jsonType, bytes.data() + 16, 4);
    std::string js(reinterpret_cast<const char*>(bytes.data() + 20), jsonLen);

    size_t binHdrOff = 20 + jsonLen;
    uint32_t binLen = 0;
    std::memcpy(&binLen, bytes.data() + binHdrOff, 4);
    const uint8_t* bin = bytes.data() + binHdrOff + 8;

    // Locate indices & POSITION accessors from first primitive
    size_t primPos = js.find("\"primitives\"");
    size_t idxAccId = findJsonIntAfter(js, "indices", primPos);
    size_t posAccId = findJsonIntAfter(js, "POSITION", primPos);

    // Parse accessors & bufferViews arrays cleanly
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
            } else if (js[i] == ']' && depth == 0) {
                break;
            }
        }
        return items;
    };

    auto accessors = parseArrayItems("accessors");
    auto bufferViews = parseArrayItems("bufferViews");
    if (idxAccId >= accessors.size() || posAccId >= accessors.size()) return false;

    auto readAccMeta = [&](const std::string& accStr) {
        struct Meta { size_t bv, compType, count, byteOff; };
        Meta m{};
        m.bv = findJsonIntAfter(accStr, "bufferView");
        m.compType = findJsonIntAfter(accStr, "componentType");
        m.count = findJsonIntAfter(accStr, "count");
        size_t bo = findJsonIntAfter(accStr, "byteOffset");
        m.byteOff = (bo == std::string::npos) ? 0 : bo;
        return m;
    };

    auto idxMeta = readAccMeta(accessors[idxAccId]);
    auto posMeta = readAccMeta(accessors[posAccId]);

    auto getBvOffset = [&](size_t bvId) -> size_t {
        size_t bo = findJsonIntAfter(bufferViews[bvId], "byteOffset");
        return (bo == std::string::npos) ? 0 : bo;
    };

    size_t posStart = getBvOffset(posMeta.bv) + posMeta.byteOff;
    out.positions.resize(posMeta.count);
    std::memcpy(out.positions.data(), bin + posStart, posMeta.count * sizeof(Vec3));

    size_t idxStart = getBvOffset(idxMeta.bv) + idxMeta.byteOff;
    out.indices.resize(idxMeta.count);
    if (idxMeta.compType == 5125) { // UNSIGNED_INT
        std::memcpy(out.indices.data(), bin + idxStart, idxMeta.count * sizeof(uint32_t));
    } else if (idxMeta.compType == 5123) { // UNSIGNED_SHORT
        std::vector<uint16_t> tmp(idxMeta.count);
        std::memcpy(tmp.data(), bin + idxStart, idxMeta.count * sizeof(uint16_t));
        for (size_t i = 0; i < idxMeta.count; ++i) out.indices[i] = tmp[i];
    } else {
        std::cerr << "Unsupported index componentType: " << idxMeta.compType << "\n";
        return false;
    }
    return true;
}

struct CellKey {
    int32_t x, y, z;
    bool operator==(const CellKey& o) const { return x == o.x && y == o.y && z == o.z; }
};

struct CellHash {
    size_t operator()(const CellKey& k) const {
        size_t h = static_cast<size_t>(k.x) * 73856093u;
        h ^= static_cast<size_t>(k.y) * 19349663u;
        h ^= static_cast<size_t>(k.z) * 83492791u;
        return h;
    }
};

static std::vector<uint8_t> readFileBytes(const fs::path& p) {
    std::ifstream f(p, std::ios::binary);
    if (!f) return {};
    return std::vector<uint8_t>((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
}

struct MaterialDef {
    std::string name;
    std::array<float, 4> baseColor;
    float metallic;
    float roughness;
    int baseColorTex = -1;
    int normalTex = -1;
    int ormTex = -1;
};

struct PartOut {
    int matIdx;
    std::vector<Vec3> positions;
    std::vector<Vec3> normals;
    std::vector<Vec2> uvs;
    std::vector<uint32_t> indices;
};

int main(int argc, char** argv) {
    if (argc < 3) {
        std::cerr << "Usage: optimize_ragav <input.glb> <output.glb> [cell_size_m=0.0175] [preset=ragav|female|ragav-tex] [tex_dir]\n";
        return 1;
    }
    fs::path inPath = argv[1];
    fs::path outPath = argv[2];
    float cellSize = (argc >= 4) ? std::stof(argv[3]) : 0.0175f;
    std::string preset = (argc >= 5) ? argv[4] : "ragav";
    fs::path texDir = (argc >= 6) ? fs::path(argv[5]) : (outPath.parent_path().parent_path() / "textures");
    bool isFemale = (preset == "female");
    bool isRagavTex = (preset == "ragav-tex");
    bool isCoupeTex = (preset == "coupe-tex");
    float targetHeight = isFemale ? 1.68f : (isCoupeTex ? 1.32f : 1.78f);

    RawMesh raw;
    if (!loadRawGlb(inPath, raw)) return 1;
    std::cout << "Loaded raw mesh: " << raw.positions.size() << " verts, " << (raw.indices.size() / 3) << " tris\n";

    // 1. Normalize scale & orientation
    Vec3 bmin = raw.positions[0], bmax = raw.positions[0];
    for (const auto& v : raw.positions) {
        bmin.x = std::min(bmin.x, v.x); bmin.y = std::min(bmin.y, v.y); bmin.z = std::min(bmin.z, v.z);
        bmax.x = std::max(bmax.x, v.x); bmax.y = std::max(bmax.y, v.y); bmax.z = std::max(bmax.z, v.z);
    }
    if (isCoupeTex) {
        float lenX = std::max(0.01f, bmax.x - bmin.x);
        float htY = std::max(0.01f, bmax.y - bmin.y);
        float widZ = std::max(0.01f, bmax.z - bmin.z);
        float sx = 1.92f / widZ;
        float sy = 1.32f / htY;
        float sz = 4.38f / lenX;
        float cx = 0.5f * (bmin.x + bmax.x);
        float cz = 0.5f * (bmin.z + bmax.z);
        for (auto& v : raw.positions) {
            float nx = (v.z - cz) * sx;
            float ny = (v.y - bmin.y) * sy;
            float nz = -(v.x - cx) * sz;
            v = {nx, ny, nz};
        }
    } else {
        float rawHeight = std::max(0.01f, bmax.y - bmin.y);
        float scale = targetHeight / rawHeight;
        float cx = 0.5f * (bmin.x + bmax.x);
        float cz = 0.5f * (bmin.z + bmax.z);
        for (auto& v : raw.positions) {
            v.x = (v.x - cx) * scale;
            v.y = (v.y - bmin.y) * scale;
            v.z = (v.z - cz) * scale;
        }
    }

    // 2. Spatial Vertex-Clustering Decimation (skipped when cellSize <= 0)
    std::vector<Vec3> decPos;
    std::vector<uint32_t> decIndices;
    if (cellSize > 0.0f) {
        std::unordered_map<CellKey, uint32_t, CellHash> cellToVert;
        struct Accum { Vec3 sum{0,0,0}; uint32_t count = 0; };
        std::vector<Accum> accums;
        std::vector<uint32_t> remap(raw.positions.size());

        for (size_t i = 0; i < raw.positions.size(); ++i) {
            const Vec3& p = raw.positions[i];
            CellKey key{
                static_cast<int32_t>(std::floor(p.x / cellSize)),
                static_cast<int32_t>(std::floor(p.y / cellSize)),
                static_cast<int32_t>(std::floor(p.z / cellSize))
            };
            auto it = cellToVert.find(key);
            if (it == cellToVert.end()) {
                uint32_t id = static_cast<uint32_t>(accums.size());
                cellToVert[key] = id;
                accums.push_back({p, 1});
                remap[i] = id;
            } else {
                uint32_t id = it->second;
                accums[id].sum = accums[id].sum + p;
                accums[id].count += 1;
                remap[i] = id;
            }
        }

        decPos.resize(accums.size());
        for (size_t i = 0; i < accums.size(); ++i) {
            decPos[i] = accums[i].sum * (1.0f / static_cast<float>(accums[i].count));
        }

        decIndices.reserve(raw.indices.size());
        for (size_t i = 0; i + 2 < raw.indices.size(); i += 3) {
            uint32_t a = remap[raw.indices[i]];
            uint32_t b = remap[raw.indices[i + 1]];
            uint32_t c = remap[raw.indices[i + 2]];
            if (a != b && b != c && a != c) {
                decIndices.push_back(a);
                decIndices.push_back(b);
                decIndices.push_back(c);
            }
        }
    } else {
        decPos = std::move(raw.positions);
        decIndices = std::move(raw.indices);
    }

    // 3. Area-weighted smooth vertex normals
    std::vector<Vec3> decNormals(decPos.size(), {0, 0, 0});
    for (size_t i = 0; i + 2 < decIndices.size(); i += 3) {
        uint32_t ia = decIndices[i], ib = decIndices[i + 1], ic = decIndices[i + 2];
        Vec3 fn = cross(decPos[ib] - decPos[ia], decPos[ic] - decPos[ia]);
        decNormals[ia] = decNormals[ia] + fn;
        decNormals[ib] = decNormals[ib] + fn;
        decNormals[ic] = decNormals[ic] + fn;
    }
    for (auto& n : decNormals) n = normalize(n);

    // Compute post-normalization bounds for exact planar orthographic UV mapping
    float normMinX = decPos[0].x, normMaxX = decPos[0].x;
    float normMinY = decPos[0].y, normMaxY = decPos[0].y;
    float normMinZ = decPos[0].z, normMaxZ = decPos[0].z;
    for (const auto& v : decPos) {
        normMinX = std::min(normMinX, v.x); normMaxX = std::max(normMaxX, v.x);
        normMinY = std::min(normMinY, v.y); normMaxY = std::max(normMaxY, v.y);
        normMinZ = std::min(normMinZ, v.z); normMaxZ = std::max(normMaxZ, v.z);
    }
    float spanX = std::max(0.01f, normMaxX - normMinX);
    float spanY = std::max(0.01f, normMaxY - normMinY);
    float spanZ = std::max(0.01f, normMaxZ - normMinZ);

    // 4. Partition triangles into PBR material zones
    int numMats = (isRagavTex || isCoupeTex) ? 2 : 5;
    std::vector<PartOut> parts(numMats);
    for (int m = 0; m < numMats; ++m) parts[m].matIdx = m;

    auto classifyTri = [&](Vec3 centroid, Vec3 triNormal) -> int {
        if (isCoupeTex) {
            if (centroid.y < 0.08f) return 1; // Tire contact / underbody
            return 0;                         // Textured PBR coupe body & wheels
        }
        float h = centroid.y / targetHeight;
        if (isRagavTex) {
            if (h > 0.855f && triNormal.z < -0.15f) return 1; // Back of head -> dark hair
            return 0;                                          // Textured PBR body & face
        }
        float ax = std::abs(centroid.x);
        float armThresh = isFemale ? 0.45f : 0.56f;
        if (h < 0.08f) return 3;                                // Footwear
        if (h < (isFemale ? 0.44f : 0.49f)) return 1;           // Trousers / Leggings
        if (h >= 0.935f || (h >= 0.890f && centroid.z < -0.01f)) return 3; // Hair
        if (h >= 0.845f) return 2;                              // Head / Face / Neck Skin
        if (h >= 0.72f && ax > armThresh) return 2;             // Exposed Hands Skin
        if (h >= 0.815f && h < 0.855f && ax < 0.16f) return 4;  // Collar / Dupatta Trim
        return 0;                                               // Top / Kurti / Jacket
    };

    std::vector<std::unordered_map<uint32_t, uint32_t>> partVertRemap(numMats);
    for (size_t i = 0; i + 2 < decIndices.size(); i += 3) {
        uint32_t ia = decIndices[i], ib = decIndices[i + 1], ic = decIndices[i + 2];
        Vec3 c = (decPos[ia] + decPos[ib] + decPos[ic]) * (1.0f / 3.0f);
        Vec3 fn = normalize(cross(decPos[ib] - decPos[ia], decPos[ic] - decPos[ia]));
        int m = classifyTri(c, fn);
        auto& p = parts[m];
        auto& vmap = partVertRemap[m];
        for (uint32_t idx : {ia, ib, ic}) {
            auto it = vmap.find(idx);
            if (it == vmap.end()) {
                uint32_t newId = static_cast<uint32_t>(p.positions.size());
                vmap[idx] = newId;
                const Vec3& vp = decPos[idx];
                p.positions.push_back(vp);
                p.normals.push_back(decNormals[idx]);
                float u = 0.0f, v = 0.0f;
                if (isCoupeTex) {
                    u = std::clamp(1.0f - (vp.z - normMinZ) / spanZ, 0.002f, 0.998f);
                    v = std::clamp(1.0f - (vp.y - normMinY) / spanY, 0.002f, 0.998f);
                } else if (isRagavTex) {
                    u = std::clamp((vp.x - normMinX) / spanX, 0.002f, 0.998f);
                    v = std::clamp(1.0f - (vp.y - normMinY) / spanY, 0.002f, 0.998f);
                } else {
                    u = std::atan2(vp.x, vp.z) / (2.0f * kPi) + 0.5f;
                    v = vp.y / targetHeight;
                }
                p.uvs.push_back({u, v});
                p.indices.push_back(newId);
            } else {
                p.indices.push_back(it->second);
            }
        }
    }

    // 5. Write optimized multi-material PBR glTF 2.0 .glb
    std::vector<std::vector<uint8_t>> imagesPng;
    std::vector<MaterialDef> mats;
    if (isCoupeTex) {
        auto alb = readFileBytes(texDir / "coupe_albedo.png");
        auto nrm = readFileBytes(texDir / "coupe_normal.png");
        auto orm = readFileBytes(texDir / "coupe_orm.png");
        if (alb.empty() || nrm.empty() || orm.empty()) {
            std::cerr << "Missing coupe_*.png textures in " << texDir << "\n";
            return 1;
        }
        imagesPng = {alb, nrm, orm};
        mats = {
            {"CoupeTexturedPBR",     {1.0f, 1.0f, 1.0f, 1.0f}, 1.0f, 1.0f, 0, 1, 2},
            {"CoupeUnderbodyTirePBR",{0.06f, 0.06f, 0.07f, 1.0f}, 0.05f, 0.88f, -1, -1, -1},
        };
    } else if (isRagavTex) {
        auto alb = readFileBytes(texDir / "ragav_albedo.png");
        auto nrm = readFileBytes(texDir / "ragav_normal.png");
        auto orm = readFileBytes(texDir / "ragav_orm.png");
        if (alb.empty() || nrm.empty() || orm.empty()) {
            std::cerr << "Missing ragav_*.png textures in " << texDir << "\n";
            return 1;
        }
        imagesPng = {alb, nrm, orm};
        mats = {
            {"RagavTexturedPBR", {1.0f, 1.0f, 1.0f, 1.0f}, 1.0f, 1.0f, 0, 1, 2},
            {"RagavBackHairPBR", {0.09f, 0.08f, 0.09f, 1.0f}, 0.05f, 0.45f, -1, -1, -1},
        };
    } else if (isFemale) {
        mats = {
            {"JaipurKurtiPBR",         {0.78f, 0.24f, 0.30f, 1.0f}, 0.04f, 0.72f},
            {"IndigoTrousersPBR",      {0.11f, 0.14f, 0.24f, 1.0f}, 0.00f, 0.80f},
            {"SkinTonePBR",            {0.74f, 0.52f, 0.39f, 1.0f}, 0.00f, 0.56f},
            {"HairFootwearPBR",        {0.07f, 0.06f, 0.07f, 1.0f}, 0.06f, 0.42f},
            {"SaffronDupattaTrimPBR",  {0.94f, 0.62f, 0.16f, 1.0f}, 0.10f, 0.58f},
        };
    } else {
        mats = {
            {"AlphaLeatherJacketPBR", {0.10f, 0.11f, 0.15f, 1.0f}, 0.14f, 0.42f},
            {"DarkDenimPBR",          {0.12f, 0.15f, 0.22f, 1.0f}, 0.00f, 0.82f},
            {"SkinTonePBR",           {0.72f, 0.50f, 0.37f, 1.0f}, 0.00f, 0.56f},
            {"AlphaBootsHairPBR",     {0.06f, 0.06f, 0.07f, 1.0f}, 0.10f, 0.38f},
            {"AlphaSaffronTrimPBR",   {0.92f, 0.45f, 0.12f, 1.0f}, 0.35f, 0.34f},
        };
    }
    std::string nodeName = outPath.stem().string();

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

    std::vector<int> imgViewIndices;
    for (const auto& img : imagesPng) {
        imgViewIndices.push_back(addView(img.data(), img.size(), 0));
    }

    size_t finalTris = 0, finalVerts = 0;
    for (const auto& p : parts) {
        if (p.positions.empty() || p.indices.empty()) continue;
        finalTris += p.indices.size() / 3;
        finalVerts += p.positions.size();
        Vec3 pmin = p.positions[0], pmax = p.positions[0];
        for (const auto& v : p.positions) {
            pmin.x = std::min(pmin.x, v.x); pmin.y = std::min(pmin.y, v.y); pmin.z = std::min(pmin.z, v.z);
            pmax.x = std::max(pmax.x, v.x); pmax.y = std::max(pmax.y, v.y); pmax.z = std::max(pmax.z, v.z);
        }
        int posBv = addView(p.positions.data(), p.positions.size() * sizeof(Vec3), 34962);
        int nrmBv = addView(p.normals.data(), p.normals.size() * sizeof(Vec3), 34962);
        int uvBv  = addView(p.uvs.data(), p.uvs.size() * sizeof(Vec2), 34962);
        int idxBv = addView(p.indices.data(), p.indices.size() * sizeof(uint32_t), 34963);

        int posAcc = static_cast<int>(accs.size());
        accs.push_back({posBv, 5126, p.positions.size(), "VEC3", true, pmin, pmax});
        int nrmAcc = static_cast<int>(accs.size());
        accs.push_back({nrmBv, 5126, p.normals.size(), "VEC3", false, {}, {}});
        int uvAcc  = static_cast<int>(accs.size());
        accs.push_back({uvBv,  5126, p.uvs.size(), "VEC2", false, {}, {}});
        int idxAcc = static_cast<int>(accs.size());
        accs.push_back({idxBv, 5125, p.indices.size(), "SCALAR", false, {}, {}});
        prims.push_back({posAcc, nrmAcc, uvAcc, idxAcc, p.matIdx});
    }
    pad4(bin, 0);

    std::ostringstream js;
    js << std::fixed << std::setprecision(5);
    js << "{\"asset\":{\"version\":\"2.0\",\"generator\":\"BHARAT C++20 Character PBR Optimizer\"},\"scene\":0,\"scenes\":[{\"nodes\":[0]}],";
    js << "\"nodes\":[{\"mesh\":0,\"name\":\"" << nodeName << "\"}],";
    js << "\"meshes\":[{\"name\":\"" << nodeName << "\",\"primitives\":[";
    for (size_t i = 0; i < prims.size(); ++i) {
        if (i) js << ",";
        js << "{\"attributes\":{\"POSITION\":" << prims[i].pos << ",\"NORMAL\":" << prims[i].nrm
           << ",\"TEXCOORD_0\":" << prims[i].uv << "},\"indices\":" << prims[i].idx
           << ",\"material\":" << prims[i].mat << "}";
    }
    js << "]}],\"materials\":[";
    for (size_t i = 0; i < mats.size(); ++i) {
        if (i) js << ",";
        const auto& m = mats[i];
        js << "{\"name\":\"" << m.name << "\",\"pbrMetallicRoughness\":{";
        if (m.baseColorTex >= 0) {
            js << "\"baseColorTexture\":{\"index\":" << m.baseColorTex << "},";
        } else {
            js << "\"baseColorFactor\":[" << m.baseColor[0] << "," << m.baseColor[1] << "," << m.baseColor[2] << "," << m.baseColor[3] << "],";
        }
        if (m.ormTex >= 0) {
            js << "\"metallicRoughnessTexture\":{\"index\":" << m.ormTex << "},";
        }
        js << "\"metallicFactor\":" << m.metallic << ",\"roughnessFactor\":" << m.roughness << "}";
        if (m.normalTex >= 0) {
            js << ",\"normalTexture\":{\"index\":" << m.normalTex << ",\"scale\":1.0}";
        }
        if (m.ormTex >= 0) {
            js << ",\"occlusionTexture\":{\"index\":" << m.ormTex << ",\"strength\":0.85}";
        }
        js << "}";
    }
    js << "]";
    if (!imgViewIndices.empty()) {
        js << ",\"textures\":[";
        for (size_t i = 0; i < imgViewIndices.size(); ++i) {
            if (i) js << ",";
            js << "{\"source\":" << i << "}";
        }
        js << "],\"images\":[";
        for (size_t i = 0; i < imgViewIndices.size(); ++i) {
            if (i) js << ",";
            js << "{\"bufferView\":" << imgViewIndices[i] << ",\"mimeType\":\"image/png\"}";
        }
        js << "]";
    }
    js << ",\"buffers\":[{\"byteLength\":" << bin.size() << "}],\"bufferViews\":[";
    for (size_t i = 0; i < bvs.size(); ++i) {
        if (i) js << ",";
        js << "{\"buffer\":0,\"byteOffset\":" << bvs[i].offset << ",\"byteLength\":" << bvs[i].length;
        if (bvs[i].target) js << ",\"target\":" << bvs[i].target;
        js << "}";
    }
    js << "],\"accessors\":[";
    for (size_t i = 0; i < accs.size(); ++i) {
        if (i) js << ",";
        const auto& a = accs[i];
        js << "{\"bufferView\":" << a.bv << ",\"componentType\":" << a.compType
           << ",\"count\":" << a.count << ",\"type\":\"" << a.type << "\"";
        if (a.hasMinMax) {
            js << ",\"min\":[" << a.bmin.x << "," << a.bmin.y << "," << a.bmin.z << "]"
               << ",\"max\":[" << a.bmax.x << "," << a.bmax.y << "," << a.bmax.z << "]";
        }
        js << "}";
    }
    js << "]}";

    std::string jstr = js.str();
    std::vector<uint8_t> jbytes(jstr.begin(), jstr.end());
    pad4(jbytes, ' ');
    uint32_t totalLen = static_cast<uint32_t>(12 + 8 + jbytes.size() + 8 + bin.size());

    fs::create_directories(outPath.parent_path());
    std::ofstream out(outPath, std::ios::binary);
    auto writeU32 = [&](uint32_t v) { out.write(reinterpret_cast<const char*>(&v), 4); };
    writeU32(0x46546C67);
    writeU32(2);
    writeU32(totalLen);
    writeU32(static_cast<uint32_t>(jbytes.size()));
    writeU32(0x4E4F534A);
    out.write(reinterpret_cast<const char*>(jbytes.data()), jbytes.size());
    writeU32(static_cast<uint32_t>(bin.size()));
    writeU32(0x004E4942);
    out.write(reinterpret_cast<const char*>(bin.data()), bin.size());

    std::cout << "Optimized Ragav -> " << outPath << " (" << finalVerts << " verts, " << finalTris << " tris, " << (totalLen / 1024) << " KB)\n";
    return 0;
}
