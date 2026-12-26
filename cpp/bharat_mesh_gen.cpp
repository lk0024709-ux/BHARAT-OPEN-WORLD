// BHARAT: OPEN WORLD — C++20 Procedural PBR glTF 2.0 (.glb) Generator
// Builds smooth lathed, lofted, arched & multi-part PBR 3D assets for Godot 4 Android.
// Compile & run: clang++ -std=c++20 -O3 cpp/bharat_mesh_gen.cpp -o cpp/bharat_mesh_gen && ./cpp/bharat_mesh_gen .

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;

constexpr float kPi = 3.14159265358979323846f;

struct Vec2 {
    float x, y;
};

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
    if (len < 1e-7f) return {0.0f, 1.0f, 0.0f};
    return {v.x / len, v.y / len, v.z / len};
}

struct MeshData {
    int materialIndex = 0;
    std::vector<Vec3> positions{};
    std::vector<Vec3> normals{};
    std::vector<Vec2> uvs{};
    std::vector<uint32_t> indices{};

    explicit MeshData(int matIdx = 0) : materialIndex(matIdx) {}

    void addTri(uint32_t a, uint32_t b, uint32_t c) {
        indices.push_back(a);
        indices.push_back(b);
        indices.push_back(c);
    }

    void addQuad(uint32_t a, uint32_t b, uint32_t c, uint32_t d) {
        addTri(a, b, c);
        addTri(a, c, d);
    }

    // Flat-shaded UV-mapped box
    void addBox(Vec3 center, Vec3 size, float uvScale = 0.25f) {
        float hx = size.x * 0.5f, hy = size.y * 0.5f, hz = size.z * 0.5f;
        struct Face { Vec3 v[4]; Vec3 n; float uw, vh; };
        Face faces[6] = {
            {{{-hx,-hy, hz},{ hx,-hy, hz},{ hx, hy, hz},{-hx, hy, hz}}, { 0, 0, 1}, size.x, size.y},
            {{{ hx,-hy,-hz},{-hx,-hy,-hz},{-hx, hy,-hz},{ hx, hy,-hz}}, { 0, 0,-1}, size.x, size.y},
            {{{ hx,-hy, hz},{ hx,-hy,-hz},{ hx, hy,-hz},{ hx, hy, hz}}, { 1, 0, 0}, size.z, size.y},
            {{{-hx,-hy,-hz},{-hx,-hy, hz},{-hx, hy, hz},{-hx, hy,-hz}}, {-1, 0, 0}, size.z, size.y},
            {{{-hx, hy, hz},{ hx, hy, hz},{ hx, hy,-hz},{-hx, hy,-hz}}, { 0, 1, 0}, size.x, size.z},
            {{{-hx,-hy,-hz},{ hx,-hy,-hz},{ hx,-hy, hz},{-hx,-hy, hz}}, { 0,-1, 0}, size.x, size.z},
        };
        for (const auto& f : faces) {
            uint32_t base = static_cast<uint32_t>(positions.size());
            float uMax = std::max(0.2f, f.uw * uvScale);
            float vMax = std::max(0.2f, f.vh * uvScale);
            Vec2 fuv[4] = {{0, vMax}, {uMax, vMax}, {uMax, 0}, {0, 0}};
            for (int i = 0; i < 4; ++i) {
                positions.push_back(center + f.v[i]);
                normals.push_back(f.n);
                uvs.push_back(fuv[i]);
            }
            addQuad(base, base + 1, base + 2, base + 3);
        }
    }

    // Smooth-shaded lathe surface around Y axis; profile points are (radius, y_local)
    void addLatheY(Vec3 center, const std::vector<Vec2>& profile, int segs, float uvScale = 0.5f) {
        if (profile.size() < 2) return;
        int rows = static_cast<int>(profile.size());
        std::vector<Vec3> rowNormals(rows);
        for (int r = 0; r < rows; ++r) {
            Vec2 p0 = profile[std::max(0, r - 1)];
            Vec2 p1 = profile[std::min(rows - 1, r + 1)];
            float dr = p1.x - p0.x;
            float dy = p1.y - p0.y;
            rowNormals[r] = normalize({dy, -dr, 0.0f});
        }

        uint32_t base = static_cast<uint32_t>(positions.size());
        for (int r = 0; r < rows; ++r) {
            float rad = std::max(0.0f, profile[r].x);
            float y = profile[r].y;
            Vec3 rn = rowNormals[r];
            for (int s = 0; s <= segs; ++s) {
                float theta = (static_cast<float>(s) / segs) * 2.0f * kPi;
                float ct = std::cos(theta);
                float st = std::sin(theta);
                positions.push_back({center.x + rad * ct, center.y + y, center.z + rad * st});
                normals.push_back(normalize({rn.x * ct, rn.y, rn.x * st}));
                uvs.push_back({static_cast<float>(s) / segs * uvScale * 4.0f, static_cast<float>(r) / (rows - 1) * uvScale * 2.0f});
            }
        }
        int stride = segs + 1;
        for (int r = 0; r < rows - 1; ++r) {
            for (int s = 0; s < segs; ++s) {
                uint32_t i0 = base + r * stride + s;
                uint32_t i1 = i0 + 1;
                uint32_t i2 = i0 + stride + 1;
                uint32_t i3 = i0 + stride;
                addQuad(i0, i3, i2, i1);
            }
        }
    }

    // Smooth-shaded lathe surface around X axis (ideal for wheels/tires facing +Z/-Z)
    // Profile points are (radius, x_local)
    void addLatheX(Vec3 center, const std::vector<Vec2>& profile, int segs) {
        int rows = static_cast<int>(profile.size());
        std::vector<Vec3> rowNormals(rows);
        for (int r = 0; r < rows; ++r) {
            Vec2 p0 = profile[std::max(0, r - 1)];
            Vec2 p1 = profile[std::min(rows - 1, r + 1)];
            float dr = p1.x - p0.x;
            float dx = p1.y - p0.y;
            rowNormals[r] = normalize({-dr, dx, 0.0f});
        }
        uint32_t base = static_cast<uint32_t>(positions.size());
        for (int r = 0; r < rows; ++r) {
            float rad = std::max(0.0f, profile[r].x);
            float x = profile[r].y;
            Vec3 rn = rowNormals[r];
            for (int s = 0; s <= segs; ++s) {
                float theta = (static_cast<float>(s) / segs) * 2.0f * kPi;
                float ct = std::cos(theta);
                float st = std::sin(theta);
                positions.push_back({center.x + x, center.y + rad * ct, center.z + rad * st});
                normals.push_back(normalize({rn.y, rn.x * ct, rn.x * st}));
                uvs.push_back({static_cast<float>(s) / segs, static_cast<float>(r) / (rows - 1)});
            }
        }
        int stride = segs + 1;
        for (int r = 0; r < rows - 1; ++r) {
            for (int s = 0; s < segs; ++s) {
                uint32_t i0 = base + r * stride + s;
                uint32_t i1 = i0 + 1;
                uint32_t i2 = i0 + stride + 1;
                uint32_t i3 = i0 + stride;
                addQuad(i0, i1, i2, i3);
            }
        }
    }

    // Tapered cylinder along arbitrary direction (start -> end)
    void addCylinderSegment(Vec3 a, Vec3 b, float rA, float rB, int segs) {
        Vec3 axis = b - a;
        float len = std::sqrt(axis.x * axis.x + axis.y * axis.y + axis.z * axis.z);
        if (len < 1e-5f) return;
        Vec3 dir = axis * (1.0f / len);
        Vec3 up = std::abs(dir.y) < 0.95f ? Vec3{0, 1, 0} : Vec3{1, 0, 0};
        Vec3 u = normalize(cross(up, dir));
        Vec3 v = cross(dir, u);

        uint32_t base = static_cast<uint32_t>(positions.size());
        for (int ring = 0; ring <= 1; ++ring) {
            Vec3 c = ring == 0 ? a : b;
            float r = ring == 0 ? rA : rB;
            for (int s = 0; s <= segs; ++s) {
                float t = (static_cast<float>(s) / segs) * 2.0f * kPi;
                Vec3 n = normalize(u * std::cos(t) + v * std::sin(t));
                positions.push_back(c + n * r);
                normals.push_back(n);
                uvs.push_back({static_cast<float>(s) / segs, static_cast<float>(ring)});
            }
        }
        int stride = segs + 1;
        for (int s = 0; s < segs; ++s) {
            uint32_t i0 = base + s;
            uint32_t i1 = i0 + 1;
            uint32_t i2 = i0 + stride + 1;
            uint32_t i3 = i0 + stride;
            addQuad(i0, i1, i2, i3);
        }
        // Caps
        for (int ring = 0; ring <= 1; ++ring) {
            Vec3 c = ring == 0 ? a : b;
            Vec3 cn = ring == 0 ? dir * -1.0f : dir;
            float r = ring == 0 ? rA : rB;
            if (r < 1e-4f) continue;
            uint32_t centerIdx = static_cast<uint32_t>(positions.size());
            positions.push_back(c);
            normals.push_back(cn);
            uvs.push_back({0.5f, 0.5f});
            for (int s = 0; s <= segs; ++s) {
                float t = (static_cast<float>(s) / segs) * 2.0f * kPi;
                Vec3 radial = u * std::cos(t) + v * std::sin(t);
                positions.push_back(c + radial * r);
                normals.push_back(cn);
                uvs.push_back({0.5f + 0.5f * std::cos(t), 0.5f + 0.5f * std::sin(t)});
            }
            for (int s = 0; s < segs; ++s) {
                if (ring == 0) addTri(centerIdx, centerIdx + 1 + s + 1, centerIdx + 1 + s);
                else addTri(centerIdx, centerIdx + 1 + s, centerIdx + 1 + s + 1);
            }
        }
    }

    // Extrude a closed 2D (y, z) silhouette symmetrically along X with beveled edges
    void addCarLoftX(const std::vector<Vec2>& yzPoly, float halfWidth, float bevelInset, float bevelWidth) {
        int n = static_cast<int>(yzPoly.size());
        if (n < 3) return;
        // 4 X slices: -halfWidth, -(halfWidth-bevelWidth), +(halfWidth-bevelWidth), +halfWidth
        float xs[4] = {-halfWidth, -(halfWidth - bevelWidth), (halfWidth - bevelWidth), halfWidth};
        float cy = 0.0f, cz = 0.0f;
        for (const auto& p : yzPoly) { cy += p.x; cz += p.y; }
        cy /= n; cz /= n;

        auto slicePoint = [&](int slice, int idx) -> Vec3 {
            Vec2 p = yzPoly[idx];
            if (slice == 0 || slice == 3) {
                p.x = cy + (p.x - cy) * (1.0f - bevelInset);
                p.y = cz + (p.y - cz) * (1.0f - bevelInset * 0.4f);
            }
            return {xs[slice], p.x, p.y};
        };

        // Side walls across slices
        for (int sl = 0; sl < 3; ++sl) {
            for (int i = 0; i < n; ++i) {
                int j = (i + 1) % n;
                Vec3 p00 = slicePoint(sl, i);
                Vec3 p01 = slicePoint(sl, j);
                Vec3 p11 = slicePoint(sl + 1, j);
                Vec3 p10 = slicePoint(sl + 1, i);
                Vec3 fn = normalize(cross(p01 - p00, p10 - p00));
                uint32_t b = static_cast<uint32_t>(positions.size());
                positions.push_back(p00); normals.push_back(fn); uvs.push_back({0, 0});
                positions.push_back(p01); normals.push_back(fn); uvs.push_back({1, 0});
                positions.push_back(p11); normals.push_back(fn); uvs.push_back({1, 1});
                positions.push_back(p10); normals.push_back(fn); uvs.push_back({0, 1});
                addQuad(b, b + 1, b + 2, b + 3);
            }
        }
        // Left & Right side caps
        for (int side = 0; side < 2; ++side) {
            int sl = side == 0 ? 0 : 3;
            Vec3 cn = side == 0 ? Vec3{-1, 0, 0} : Vec3{1, 0, 0};
            uint32_t cIdx = static_cast<uint32_t>(positions.size());
            positions.push_back({xs[sl], cy, cz});
            normals.push_back(cn);
            uvs.push_back({0.5f, 0.5f});
            for (int i = 0; i < n; ++i) {
                Vec3 sp = slicePoint(sl, i);
                positions.push_back(sp);
                normals.push_back(cn);
                uvs.push_back({sp.z * 0.25f + 0.5f, sp.y * 0.25f + 0.5f});
            }
            for (int i = 0; i < n; ++i) {
                int j = (i + 1) % n;
                if (side == 0) addTri(cIdx, cIdx + 1 + i, cIdx + 1 + j);
                else addTri(cIdx, cIdx + 1 + j, cIdx + 1 + i);
            }
        }
    }

    // True walkable/driveable Rajasthani arch span between -halfSpan and +halfSpan
    void addArchSpan(Vec3 center, float halfSpan, float archSpringY, float archPeakY, float topY, float depthZ, int segs, float uvScale = 0.14f) {
        float hz = depthZ * 0.5f;
        for (int i = 0; i < segs; ++i) {
            float t0 = static_cast<float>(i) / segs;
            float t1 = static_cast<float>(i + 1) / segs;
            float a0 = kPi * (1.0f - t0);
            float a1 = kPi * (1.0f - t1);

            float x0 = std::cos(a0) * halfSpan;
            float x1 = std::cos(a1) * halfSpan;
            // Pointed Mughal/Rajput ogee inflection
            float s0 = std::sin(a0);
            float s1 = std::sin(a1);
            float y0 = archSpringY + (archPeakY - archSpringY) * std::pow(s0, 0.82f);
            float y1 = archSpringY + (archPeakY - archSpringY) * std::pow(s1, 0.82f);

            auto pushQuad = [&](Vec3 p0, Vec3 p1, Vec3 p2, Vec3 p3, Vec3 n) {
                uint32_t b = static_cast<uint32_t>(positions.size());
                positions.push_back(center + p0); normals.push_back(n); uvs.push_back({p0.x * uvScale, p0.y * uvScale});
                positions.push_back(center + p1); normals.push_back(n); uvs.push_back({p1.x * uvScale, p1.y * uvScale});
                positions.push_back(center + p2); normals.push_back(n); uvs.push_back({p2.x * uvScale, p2.y * uvScale});
                positions.push_back(center + p3); normals.push_back(n); uvs.push_back({p3.x * uvScale, p3.y * uvScale});
                addQuad(b, b + 1, b + 2, b + 3);
            };

            // Front (+Z) & Back (-Z) spandrel walls
            pushQuad({x0, y0, hz}, {x1, y1, hz}, {x1, topY, hz}, {x0, topY, hz}, {0, 0, 1});
            pushQuad({x1, y1, -hz}, {x0, y0, -hz}, {x0, topY, -hz}, {x1, topY, -hz}, {0, 0, -1});
            // Underside arch soffit
            Vec3 soffitN = normalize(cross(Vec3{x1 - x0, y1 - y0, 0}, Vec3{0, 0, -depthZ}));
            pushQuad({x0, y0, -hz}, {x1, y1, -hz}, {x1, y1, hz}, {x0, y0, hz}, soffitN);
            // Top flat roof deck
            pushQuad({x0, topY, hz}, {x1, topY, hz}, {x1, topY, -hz}, {x0, topY, -hz}, {0, 1, 0});
        }
    }
};

struct MaterialDef {
    std::string name;
    std::array<float, 4> baseColor{1, 1, 1, 1};
    float metallic = 0.0f;
    float roughness = 0.5f;
    std::array<float, 3> emissive{0, 0, 0};
    int baseColorTex = -1;
    int normalTex = -1;
    int ormTex = -1;
};

static std::vector<uint8_t> readFileBytes(const fs::path& p) {
    std::ifstream f(p, std::ios::binary);
    if (!f) return {};
    return std::vector<uint8_t>((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
}

static void writeGlb(
    const fs::path& outPath,
    const std::vector<MeshData>& parts,
    const std::vector<MaterialDef>& materials,
    const std::vector<std::vector<uint8_t>>& imagesPng
) {
    std::vector<uint8_t> bin;
    struct BV { size_t offset, length; int target; };
    struct Acc { int bv, compType; size_t count; std::string type; bool hasMinMax; Vec3 bmin, bmax; };
    std::vector<BV> bvs;
    std::vector<Acc> accs;

    auto pad4 = [](std::vector<uint8_t>& buf, uint8_t fill) {
        while (buf.size() % 4 != 0) buf.push_back(fill);
    };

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

    struct PrimJson { int posAcc, nrmAcc, uvAcc, idxAcc, matIdx; };
    std::vector<PrimJson> prims;

    for (const auto& part : parts) {
        if (part.positions.empty() || part.indices.empty()) continue;
        Vec3 pmin = part.positions[0], pmax = part.positions[0];
        for (const auto& v : part.positions) {
            pmin.x = std::min(pmin.x, v.x); pmin.y = std::min(pmin.y, v.y); pmin.z = std::min(pmin.z, v.z);
            pmax.x = std::max(pmax.x, v.x); pmax.y = std::max(pmax.y, v.y); pmax.z = std::max(pmax.z, v.z);
        }
        int posBv = addView(part.positions.data(), part.positions.size() * sizeof(Vec3), 34962);
        int nrmBv = addView(part.normals.data(), part.normals.size() * sizeof(Vec3), 34962);
        int uvBv = addView(part.uvs.data(), part.uvs.size() * sizeof(Vec2), 34962);
        int idxBv = addView(part.indices.data(), part.indices.size() * sizeof(uint32_t), 34963);

        int posAcc = static_cast<int>(accs.size());
        accs.push_back({posBv, 5126, part.positions.size(), "VEC3", true, pmin, pmax});
        int nrmAcc = static_cast<int>(accs.size());
        accs.push_back({nrmBv, 5126, part.normals.size(), "VEC3", false, {}, {}});
        int uvAcc = static_cast<int>(accs.size());
        accs.push_back({uvBv, 5126, part.uvs.size(), "VEC2", false, {}, {}});
        int idxAcc = static_cast<int>(accs.size());
        accs.push_back({idxBv, 5125, part.indices.size(), "SCALAR", false, {}, {}});

        prims.push_back({posAcc, nrmAcc, uvAcc, idxAcc, part.materialIndex});
    }
    pad4(bin, 0);

    std::ostringstream js;
    js << std::fixed << std::setprecision(5);
    js << "{\"asset\":{\"version\":\"2.0\",\"generator\":\"BHARAT C++20 PBR Generator\"},\"scene\":0,\"scenes\":[{\"nodes\":[0]}],";
    js << "\"nodes\":[{\"mesh\":0,\"name\":\"" << outPath.stem().string() << "\"}],";
    js << "\"meshes\":[{\"name\":\"" << outPath.stem().string() << "\",\"primitives\":[";
    for (size_t i = 0; i < prims.size(); ++i) {
        if (i) js << ",";
        js << "{\"attributes\":{\"POSITION\":" << prims[i].posAcc
           << ",\"NORMAL\":" << prims[i].nrmAcc
           << ",\"TEXCOORD_0\":" << prims[i].uvAcc
           << "},\"indices\":" << prims[i].idxAcc
           << ",\"material\":" << prims[i].matIdx << "}";
    }
    js << "]}],\"materials\":[";
    for (size_t i = 0; i < materials.size(); ++i) {
        if (i) js << ",";
        const auto& m = materials[i];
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
            js << ",\"normalTexture\":{\"index\":" << m.normalTex << ",\"scale\":1.1}";
        }
        if (m.emissive[0] > 0 || m.emissive[1] > 0 || m.emissive[2] > 0) {
            js << ",\"emissiveFactor\":[" << m.emissive[0] << "," << m.emissive[1] << "," << m.emissive[2] << "]";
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

    std::string jsonStr = js.str();
    std::vector<uint8_t> jsonBytes(jsonStr.begin(), jsonStr.end());
    pad4(jsonBytes, ' ');

    uint32_t totalLen = static_cast<uint32_t>(12 + 8 + jsonBytes.size() + 8 + bin.size());
    fs::create_directories(outPath.parent_path());
    std::ofstream out(outPath, std::ios::binary);
    auto writeU32 = [&](uint32_t v) { out.write(reinterpret_cast<const char*>(&v), 4); };
    writeU32(0x46546C67); // "glTF"
    writeU32(2);
    writeU32(totalLen);
    writeU32(static_cast<uint32_t>(jsonBytes.size()));
    writeU32(0x4E4F534A); // "JSON"
    out.write(reinterpret_cast<const char*>(jsonBytes.data()), jsonBytes.size());
    writeU32(static_cast<uint32_t>(bin.size()));
    writeU32(0x004E4942); // "BIN\0"
    out.write(reinterpret_cast<const char*>(bin.data()), bin.size());

    size_t totalTris = 0;
    for (const auto& p : parts) totalTris += p.indices.size() / 3;
    std::cout << "Built " << outPath.filename().string() << " (" << totalTris << " tris, " << (totalLen / 1024) << " KB)\n";
}

// Helper: lathed tire + alloy rim
static void addCarWheel(MeshData& tire, MeshData& rim, Vec3 center, float radius, float width) {
    float hw = width * 0.5f;
    float rimR = radius * 0.62f;
    tire.addLatheX(center, {
        {rimR, -hw * 0.85f}, {radius * 0.94f, -hw}, {radius, -hw * 0.7f},
        {radius, hw * 0.7f}, {radius * 0.94f, hw}, {rimR, hw * 0.85f}
    }, 24);
    rim.addLatheX(center, {
        {0.02f, -hw * 0.55f}, {rimR, -hw * 0.72f}, {rimR * 0.9f, 0.0f},
        {rimR, hw * 0.72f}, {0.02f, hw * 0.55f}
    }, 18);
    // 5 spokes
    for (int i = 0; i < 5; ++i) {
        float ang = (static_cast<float>(i) / 5.0f) * 2.0f * kPi;
        Vec3 dir{0.0f, std::cos(ang), std::sin(ang)};
        float xSign = center.x >= 0 ? 1.0f : -1.0f;
        Vec3 hub{center.x + xSign * hw * 0.45f, center.y, center.z};
        rim.addCylinderSegment(hub, hub + dir * (rimR * 0.92f), 0.032f, 0.024f, 8);
    }
}

// Helper: Rajputana Chhatri dome with pillars & brass finial
static void addChhatriDome(MeshData& stone, MeshData& trim, MeshData& brass, Vec3 baseCenter, float radius) {
    // 4 octagonal corner pillars
    for (int i = 0; i < 4; ++i) {
        float ang = kPi * 0.25f + static_cast<float>(i) * kPi * 0.5f;
        Vec3 p{baseCenter.x + std::cos(ang) * radius * 0.76f, baseCenter.y, baseCenter.z + std::sin(ang) * radius * 0.76f};
        stone.addCylinderSegment(p, p + Vec3{0, radius * 1.35f, 0}, radius * 0.12f, radius * 0.10f, 10);
    }
    // Chhajja cornice ring
    trim.addLatheY(baseCenter + Vec3{0, radius * 1.35f, 0}, {
        {radius * 0.55f, 0.0f}, {radius * 1.18f, 0.05f}, {radius * 1.22f, 0.18f}, {radius * 0.98f, 0.28f}
    }, 16);
    // Fluted onion dome
    stone.addLatheY(baseCenter + Vec3{0, radius * 1.62f, 0}, {
        {radius * 0.94f, 0.0f}, {radius * 1.04f, radius * 0.35f}, {radius * 0.92f, radius * 0.78f},
        {radius * 0.58f, radius * 1.18f}, {radius * 0.20f, radius * 1.44f}, {0.0f, radius * 1.56f}
    }, 20);
    // Brass Kalash spire
    brass.addLatheY(baseCenter + Vec3{0, radius * 3.16f, 0}, {
        {radius * 0.14f, 0.0f}, {radius * 0.18f, radius * 0.14f}, {radius * 0.06f, radius * 0.32f},
        {radius * 0.10f, radius * 0.44f}, {0.01f, radius * 0.70f}
    }, 12);
}

static void buildSedanAmber(const fs::path& root, const std::vector<uint8_t>& paintAlb, const std::vector<uint8_t>& paintNrm, const std::vector<uint8_t>& paintOrm) {
    MeshData body(0), cabin(1), tire(2), chrome(3), lights(4), tailLights(5);
    // Sculpted fastback sedan body (YZ silhouette: y=height, z=-front..+back)
    std::vector<Vec2> bodyProfile = {
        {0.26f, -2.18f}, {0.66f, -2.16f}, {0.82f, -1.92f}, {0.90f, -1.02f},
        {0.92f,  1.20f}, {0.88f,  2.10f}, {0.72f,  2.20f}, {0.28f,  2.18f},
        {0.24f,  1.65f}, {0.24f, -1.65f}
    };
    body.addCarLoftX(bodyProfile, 0.94f, 0.08f, 0.16f);
    // Front & rear bumpers
    body.addBox({0, 0.34f, -2.18f}, {1.84f, 0.22f, 0.18f}, 0.5f);
    body.addBox({0, 0.36f,  2.18f}, {1.84f, 0.24f, 0.18f}, 0.5f);
    // Side mirrors
    body.addBox({-1.02f, 0.98f, -0.58f}, {0.20f, 0.12f, 0.16f}, 0.5f);
    body.addBox({ 1.02f, 0.98f, -0.58f}, {0.20f, 0.12f, 0.16f}, 0.5f);

    // Sleek greenhouse cabin glass
    std::vector<Vec2> cabinProfile = {
        {0.88f, -1.00f}, {1.36f, -0.32f}, {1.38f, 0.78f}, {0.88f, 1.56f}
    };
    cabin.addCarLoftX(cabinProfile, 0.78f, 0.14f, 0.20f);

    // 4 detailed wheels + alloy rims
    addCarWheel(tire, chrome, {-0.88f, 0.34f, -1.34f}, 0.34f, 0.24f);
    addCarWheel(tire, chrome, { 0.88f, 0.34f, -1.34f}, 0.34f, 0.24f);
    addCarWheel(tire, chrome, {-0.88f, 0.34f,  1.34f}, 0.34f, 0.24f);
    addCarWheel(tire, chrome, { 0.88f, 0.34f,  1.34f}, 0.34f, 0.24f);

    // Front grille + exhausts
    chrome.addBox({0, 0.54f, -2.20f}, {1.05f, 0.22f, 0.06f}, 1.0f);
    chrome.addCylinderSegment({-0.55f, 0.26f, 2.12f}, {-0.55f, 0.26f, 2.28f}, 0.045f, 0.045f, 10);
    chrome.addCylinderSegment({ 0.55f, 0.26f, 2.12f}, { 0.55f, 0.26f, 2.28f}, 0.045f, 0.045f, 10);

    // Headlights & Taillights
    lights.addBox({-0.68f, 0.64f, -2.18f}, {0.34f, 0.12f, 0.06f}, 1.0f);
    lights.addBox({ 0.68f, 0.64f, -2.18f}, {0.34f, 0.12f, 0.06f}, 1.0f);
    tailLights.addBox({-0.68f, 0.72f, 2.19f}, {0.38f, 0.12f, 0.06f}, 1.0f);
    tailLights.addBox({ 0.68f, 0.72f, 2.19f}, {0.38f, 0.12f, 0.06f}, 1.0f);

    std::vector<MaterialDef> mats = {
        {"MetallicSaffronPaintPBR", {0.86f,0.42f,0.12f,1}, 0.85f, 0.22f, {0,0,0}, 0, 1, 2},
        {"TintedAutoGlassPBR", {0.06f,0.09f,0.14f,1}, 0.15f, 0.08f, {0,0,0}, -1, -1, -1},
        {"TireRubberPBR", {0.07f,0.07f,0.08f,1}, 0.0f, 0.90f, {0,0,0}, -1, -1, -1},
        {"BrushedAlloyChromePBR", {0.82f,0.84f,0.87f,1}, 0.95f, 0.18f, {0,0,0}, -1, -1, -1},
        {"LEDHeadlightPBR", {1.0f,0.96f,0.85f,1}, 0.1f, 0.1f, {1.0f,0.94f,0.78f}, -1, -1, -1},
        {"RubyTaillightPBR", {0.85f,0.08f,0.08f,1}, 0.1f, 0.15f, {0.9f,0.08f,0.08f}, -1, -1, -1},
    };
    writeGlb(root / "assets/vehicles/sedan_amber.glb", {body, cabin, tire, chrome, lights, tailLights}, mats, {paintAlb, paintNrm, paintOrm});
}

static void buildBikeAlpha(const fs::path& root, const std::vector<uint8_t>& paintAlb) {
    MeshData frame(0), tank(1), tire(2), chrome(3), lights(4);
    addCarWheel(tire, chrome, {0.0f, 0.32f, -0.74f}, 0.32f, 0.14f);
    addCarWheel(tire, chrome, {0.0f, 0.32f,  0.74f}, 0.32f, 0.14f);

    // Front forks & handlebars
    chrome.addCylinderSegment({-0.11f, 0.32f, -0.74f}, {-0.11f, 0.98f, -0.44f}, 0.025f, 0.025f, 10);
    chrome.addCylinderSegment({ 0.11f, 0.32f, -0.74f}, { 0.11f, 0.98f, -0.44f}, 0.025f, 0.025f, 10);
    chrome.addCylinderSegment({-0.38f, 1.02f, -0.42f}, { 0.38f, 1.02f, -0.42f}, 0.018f, 0.018f, 10);
    // Exhaust pipe
    chrome.addCylinderSegment({0.14f, 0.32f, -0.05f}, {0.18f, 0.38f, 0.85f}, 0.032f, 0.052f, 12);

    // Engine & swingarm frame
    frame.addBox({0, 0.44f, 0.02f}, {0.32f, 0.34f, 0.56f}, 0.8f);
    frame.addCylinderSegment({0, 0.44f, 0.10f}, {0, 0.32f, 0.74f}, 0.035f, 0.03f, 8);
    // Stepped seat
    frame.addCarLoftX({{0.76f, 0.06f}, {0.82f, 0.35f}, {0.88f, 0.68f}, {0.72f, 0.72f}, {0.68f, 0.08f}}, 0.16f, 0.15f, 0.05f);

    // Sculpted teardrop fuel tank
    tank.addCarLoftX({{0.74f, -0.44f}, {0.96f, -0.34f}, {0.98f, -0.14f}, {0.82f, 0.08f}, {0.72f, 0.04f}}, 0.22f, 0.22f, 0.08f);
    // Round headlamp
    lights.addCylinderSegment({0, 0.88f, -0.52f}, {0, 0.88f, -0.60f}, 0.095f, 0.085f, 14);

    std::vector<MaterialDef> mats = {
        {"MatteCarbonFramePBR", {0.14f,0.16f,0.20f,1}, 0.72f, 0.38f, {0,0,0}, -1, -1, -1},
        {"AlphaTankPaintPBR", {0.86f,0.42f,0.12f,1}, 0.82f, 0.20f, {0,0,0}, 0, -1, -1},
        {"BikeTirePBR", {0.06f,0.06f,0.07f,1}, 0.0f, 0.88f, {0,0,0}, -1, -1, -1},
        {"ChromeForkExhaustPBR", {0.84f,0.86f,0.90f,1}, 0.96f, 0.16f, {0,0,0}, -1, -1, -1},
        {"BikeHeadlampPBR", {1.0f,0.95f,0.82f,1}, 0.1f, 0.1f, {1.0f,0.92f,0.75f}, -1, -1, -1},
    };
    writeGlb(root / "assets/vehicles/bike_alpha.glb", {frame, tank, tire, chrome, lights}, mats, {paintAlb});
}

static void buildAutoRickshaw(const fs::path& root) {
    MeshData greenBody(0), canopy(1), tire(2), glass(3), lights(4);
    // 3 classic auto-rickshaw wheels
    addCarWheel(tire, canopy, { 0.0f,  0.24f, -0.96f}, 0.24f, 0.14f);
    addCarWheel(tire, canopy, {-0.62f, 0.24f,  0.80f}, 0.24f, 0.14f);
    addCarWheel(tire, canopy, { 0.62f, 0.24f,  0.80f}, 0.24f, 0.14f);

    // Lower green metallic body with sloped nose cowl
    greenBody.addCarLoftX({
        {0.26f, -1.24f}, {0.86f, -1.16f}, {0.98f, -0.78f}, {0.88f, -0.64f},
        {0.88f,  1.15f}, {0.26f,  1.18f}
    }, 0.68f, 0.08f, 0.10f);
    // Windshield frame & rear passenger seat
    glass.addBox({0, 1.24f, -0.82f}, {1.12f, 0.56f, 0.06f}, 1.0f);
    // Arched yellow fabric canopy
    canopy.addCarLoftX({
        {1.48f, -0.78f}, {1.78f, -0.45f}, {1.82f, 0.85f}, {1.62f, 1.16f},
        {0.92f,  1.16f}, {0.92f,  0.98f}, {1.64f, 0.98f}, {1.64f, -0.42f}, {1.42f, -0.74f}
    }, 0.66f, 0.06f, 0.08f);
    // Canopy pillars
    canopy.addCylinderSegment({-0.60f, 0.88f, -0.74f}, {-0.60f, 1.50f, -0.74f}, 0.025f, 0.025f, 8);
    canopy.addCylinderSegment({ 0.60f, 0.88f, -0.74f}, { 0.60f, 1.50f, -0.74f}, 0.025f, 0.025f, 8);
    lights.addCylinderSegment({0, 0.66f, -1.22f}, {0, 0.66f, -1.28f}, 0.09f, 0.08f, 12);

    std::vector<MaterialDef> mats = {
        {"AutoGreenBodyPBR", {0.07f,0.44f,0.20f,1}, 0.45f, 0.32f, {0,0,0}, -1, -1, -1},
        {"AutoYellowCanopyPBR", {0.95f,0.74f,0.12f,1}, 0.05f, 0.68f, {0,0,0}, -1, -1, -1},
        {"AutoTirePBR", {0.07f,0.07f,0.08f,1}, 0.0f, 0.90f, {0,0,0}, -1, -1, -1},
        {"AutoWindshieldPBR", {0.10f,0.16f,0.22f,1}, 0.1f, 0.08f, {0,0,0}, -1, -1, -1},
        {"AutoHeadlampPBR", {1.0f,0.94f,0.78f,1}, 0.1f, 0.1f, {1.0f,0.9f,0.7f}, -1, -1, -1},
    };
    writeGlb(root / "assets/vehicles/auto_rickshaw.glb", {greenBody, canopy, tire, glass, lights}, mats, {});
}

static void buildJaipurHaveli(const fs::path& root, const std::vector<uint8_t>& stoneAlb, const std::vector<uint8_t>& stoneNrm) {
    MeshData stone(0), trim(1), wood(2), brass(3);
    // Main two-story pink sandstone haveli block
    stone.addBox({0, 5.5f, 0}, {18.0f, 11.0f, 14.5f}, 0.14f);
    // Ground floor arched veranda colonnade (+Z front facade)
    for (int i = -2; i <= 2; ++i) {
        float px = static_cast<float>(i) * 3.6f;
        stone.addCylinderSegment({px, 0.0f, 8.3f}, {px, 3.8f, 8.3f}, 0.34f, 0.28f, 10);
    }
    for (int i = -2; i < 2; ++i) {
        float cx = (static_cast<float>(i) + 0.5f) * 3.6f;
        stone.addArchSpan({cx, 0.0f, 8.3f}, 1.8f, 2.8f, 3.7f, 4.2f, 0.65f, 8, 0.2f);
    }
    // Cantilevered jharokha bay balconies on upper floor
    for (float bx : {-5.2f, 0.0f, 5.2f}) {
        trim.addBox({bx, 6.2f, 7.85f}, {3.2f, 0.35f, 1.4f}, 0.25f);
        stone.addBox({bx, 7.8f, 7.75f}, {2.8f, 2.8f, 1.1f}, 0.20f);
        trim.addBox({bx, 9.45f, 7.95f}, {3.3f, 0.40f, 1.5f}, 0.25f);
    }
    // Roof cornice + kangura parapet battlements
    trim.addBox({0, 11.25f, 0}, {19.0f, 0.65f, 15.6f}, 0.22f);
    for (float px = -8.4f; px <= 8.4f; px += 1.4f) {
        trim.addBox({px, 11.9f, 7.5f}, {0.75f, 0.7f, 0.45f}, 0.3f);
        trim.addBox({px, 11.9f, -7.5f}, {0.75f, 0.7f, 0.45f}, 0.3f);
    }
    // Carved dark timber grand entrance doors
    wood.addBox({0, 2.1f, 7.28f}, {3.0f, 4.2f, 0.25f}, 0.35f);
    // Two authentic Rajasthani Chhatri roof pavilions
    addChhatriDome(stone, trim, brass, {-6.0f, 11.55f, 4.2f}, 1.75f);
    addChhatriDome(stone, trim, brass, { 6.0f, 11.55f, 4.2f}, 1.75f);

    std::vector<MaterialDef> mats = {
        {"JaipurPinkSandstonePBR", {0.82f,0.47f,0.41f,1}, 0.0f, 0.86f, {0,0,0}, 0, 1, -1},
        {"SandstoneCreamTrimPBR", {0.93f,0.86f,0.74f,1}, 0.04f, 0.74f, {0,0,0}, -1, -1, -1},
        {"CarvedTeakWoodPBR", {0.26f,0.16f,0.10f,1}, 0.0f, 0.70f, {0,0,0}, -1, -1, -1},
        {"ChhatriBrassFinialPBR", {0.86f,0.68f,0.24f,1}, 0.92f, 0.24f, {0,0,0}, -1, -1, -1},
    };
    writeGlb(root / "assets/buildings/jaipur_haveli.glb", {stone, trim, wood, brass}, mats, {stoneAlb, stoneNrm});
}

static void buildSuryaPolGate(const fs::path& root, const std::vector<uint8_t>& stoneAlb, const std::vector<uint8_t>& stoneNrm) {
    MeshData stone(0), trim(1), brass(2);
    // Twin octagonal bastion towers flanking a true 20m wide drive-through archway
    stone.addBox({-13.0f, 6.2f, 0.0f}, {6.2f, 12.4f, 6.2f}, 0.14f);
    stone.addBox({ 13.0f, 6.2f, 0.0f}, {6.2f, 12.4f, 6.2f}, 0.14f);
    trim.addBox({-13.0f, 12.6f, 0.0f}, {6.8f, 0.6f, 6.8f}, 0.2f);
    trim.addBox({ 13.0f, 12.6f, 0.0f}, {6.8f, 0.6f, 6.8f}, 0.2f);

    // True arched gateway span (x from -9.9 to +9.9, open underneath up to y=9.8m!)
    stone.addArchSpan({0.0f, 0.0f, 0.0f}, 9.9f, 5.8f, 9.8f, 13.6f, 5.6f, 14, 0.14f);
    trim.addBox({0.0f, 13.85f, 0.0f}, {20.4f, 0.65f, 6.2f}, 0.2f);

    // Roofline Chhatri domes atop the towers & center crown
    addChhatriDome(stone, trim, brass, {-13.0f, 12.9f, 0.0f}, 1.85f);
    addChhatriDome(stone, trim, brass, { 13.0f, 12.9f, 0.0f}, 1.85f);
    addChhatriDome(stone, trim, brass, {  0.0f, 14.15f, 0.0f}, 1.50f);

    std::vector<MaterialDef> mats = {
        {"SuryaPolSandstonePBR", {0.84f,0.48f,0.42f,1}, 0.0f, 0.86f, {0,0,0}, 0, 1, -1},
        {"SuryaPolTrimPBR", {0.94f,0.87f,0.75f,1}, 0.04f, 0.72f, {0,0,0}, -1, -1, -1},
        {"SuryaPolBrassFinialPBR", {0.88f,0.70f,0.24f,1}, 0.92f, 0.22f, {0,0,0}, -1, -1, -1},
    };
    writeGlb(root / "assets/buildings/surya_pol_gate.glb", {stone, trim, brass}, mats, {stoneAlb, stoneNrm});
}

static void buildRagavAlpha(const fs::path& root) {
    MeshData jacket(0), denim(1), skin(2), boots(3), accent(4);
    // Tailored torso & arms (cylindrical smooth limbs)
    jacket.addCylinderSegment({0, 0.86f, 0}, {0, 1.44f, 0}, 0.17f, 0.21f, 14);
    jacket.addCylinderSegment({-0.25f, 1.38f, 0}, {-0.31f, 0.88f, 0.03f}, 0.068f, 0.052f, 10);
    jacket.addCylinderSegment({ 0.25f, 1.38f, 0}, { 0.31f, 0.88f, 0.03f}, 0.068f, 0.052f, 10);
    // Saffron Alpha collar accent
    accent.addCylinderSegment({0, 1.42f, 0}, {0, 1.48f, 0}, 0.12f, 0.11f, 12);

    // Legs & boots
    denim.addCylinderSegment({-0.11f, 0.86f, 0}, {-0.12f, 0.18f, 0}, 0.095f, 0.072f, 12);
    denim.addCylinderSegment({ 0.11f, 0.86f, 0}, { 0.12f, 0.18f, 0}, 0.095f, 0.072f, 12);
    boots.addBox({-0.12f, 0.09f, 0.04f}, {0.13f, 0.18f, 0.25f}, 1.0f);
    boots.addBox({ 0.12f, 0.09f, 0.04f}, {0.13f, 0.18f, 0.25f}, 1.0f);

    // Neck, sculpted head, dark hair & shades
    skin.addCylinderSegment({0, 1.46f, 0}, {0, 1.54f, 0}, 0.062f, 0.058f, 10);
    skin.addLatheY({0, 1.53f, 0}, {
        {0.02f, 0.0f}, {0.105f, 0.05f}, {0.115f, 0.13f}, {0.095f, 0.20f}, {0.0f, 0.23f}
    }, 14);
    skin.addCylinderSegment({-0.31f, 0.88f, 0.03f}, {-0.32f, 0.78f, 0.05f}, 0.046f, 0.038f, 8);
    skin.addCylinderSegment({ 0.31f, 0.88f, 0.03f}, { 0.32f, 0.78f, 0.05f}, 0.046f, 0.038f, 8);
    boots.addLatheY({0, 1.63f, -0.01f}, {
        {0.105f, 0.0f}, {0.122f, 0.05f}, {0.10f, 0.11f}, {0.0f, 0.14f}
    }, 14);
    boots.addBox({0, 1.65f, 0.11f}, {0.16f, 0.045f, 0.04f}, 1.0f);

    std::vector<MaterialDef> mats = {
        {"AlphaLeatherJacketPBR", {0.10f,0.11f,0.15f,1}, 0.14f, 0.44f, {0,0,0}, -1, -1, -1},
        {"DarkDenimPBR", {0.12f,0.15f,0.22f,1}, 0.0f, 0.82f, {0,0,0}, -1, -1, -1},
        {"SkinTonePBR", {0.72f,0.50f,0.37f,1}, 0.0f, 0.58f, {0,0,0}, -1, -1, -1},
        {"AlphaBootsHairPBR", {0.06f,0.06f,0.07f,1}, 0.10f, 0.38f, {0,0,0}, -1, -1, -1},
        {"AlphaSaffronTrimPBR", {0.92f,0.45f,0.12f,1}, 0.35f, 0.35f, {0,0,0}, -1, -1, -1},
    };
    writeGlb(root / "assets/characters/ragav_alpha.glb", {jacket, denim, skin, boots, accent}, mats, {});
}

int main(int argc, char** argv) {
    fs::path root = (argc > 1) ? fs::path(argv[1]) : fs::current_path();
    fs::path tex = root / "assets/textures";

    auto stoneAlb = readFileBytes(tex / "jaipur_sandstone_albedo.png");
    auto stoneNrm = readFileBytes(tex / "jaipur_sandstone_normal.png");
    auto paintAlb = readFileBytes(tex / "vehicle_paint_albedo.png");
    auto paintNrm = readFileBytes(tex / "vehicle_paint_normal.png");
    auto paintOrm = readFileBytes(tex / "vehicle_paint_orm.png");

    if (stoneAlb.empty() || paintAlb.empty()) {
        std::cerr << "Error: Missing PBR textures in " << tex << "\n";
        return 1;
    }

    buildSedanAmber(root, paintAlb, paintNrm, paintOrm);
    buildBikeAlpha(root, paintAlb);
    buildAutoRickshaw(root);
    buildJaipurHaveli(root, stoneAlb, stoneNrm);
    buildSuryaPolGate(root, stoneAlb, stoneNrm);
    buildRagavAlpha(root);
    return 0;
}
