// bambu_simplify: command-line wrapper (glue) around Bambu Studio's unchanged QuadricEdgeCollapse.cpp.
//   bambu_simplify in.bin out.bin --max-error E      (GUI "Detail level": E = 1e-3 / 1e-2 / 0.1 / 0.5 / 1.0)
//   bambu_simplify in.bin out.bin --count N          (GUI "Decimate ratio" -> wanted triangle count)
// .bin = uint32 nv, uint32 nf, float32 xyz * nv, int32 abc * nf.  Prints faces in/out and the last collapse error.
// Licence: AGPL-3.0 (this tool links Bambu Studio code; see LICENSE and README.md).
#include "QuadricEdgeCollapse.hpp"
#include <cstdio>
#include <cstring>
#include <chrono>
using namespace Slic3r;
int main(int argc, char **argv) {
    if (argc < 5) { std::fprintf(stderr, "usage: bambu_simplify in.bin out.bin --max-error E | --count N\n"); return 2; }
    float max_error = std::numeric_limits<float>::max(); uint32_t count = 0; bool use_err = false;
    for (int i = 3; i + 1 < argc; i += 2) {
        if (!std::strcmp(argv[i], "--max-error")) { max_error = std::stof(argv[i + 1]); use_err = true; }
        else if (!std::strcmp(argv[i], "--count")) { count = uint32_t(std::stoul(argv[i + 1])); }
    }
    FILE *f = std::fopen(argv[1], "rb"); if (!f) { std::perror(argv[1]); return 1; }
    uint32_t nv, nf; std::fread(&nv, 4, 1, f); std::fread(&nf, 4, 1, f);
    indexed_triangle_set its; its.vertices.resize(nv); its.indices.resize(nf);
    std::vector<float> vb(3 * size_t(nv)); std::vector<int> ib(3 * size_t(nf));
    std::fread(vb.data(), 4, vb.size(), f); std::fread(ib.data(), 4, ib.size(), f); std::fclose(f);
    for (size_t i = 0; i < nv; ++i) its.vertices[i] = stl_vertex(vb[3 * i], vb[3 * i + 1], vb[3 * i + 2]);
    for (size_t i = 0; i < nf; ++i) its.indices[i] = stl_triangle_vertex_indices(ib[3 * i], ib[3 * i + 1], ib[3 * i + 2]);
    auto t0 = std::chrono::steady_clock::now();
    // the GUI (GLGizmoSimplify.cpp process()): error mode -> triangle_count 0 + max_error; count mode -> count + max float
    float err = use_err ? max_error : std::numeric_limits<float>::max();
    its_quadric_edge_collapse(its, use_err ? 0u : count, &err, nullptr, nullptr);
    double sec = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    f = std::fopen(argv[2], "wb"); if (!f) { std::perror(argv[2]); return 1; }
    nv = uint32_t(its.vertices.size()); nf = uint32_t(its.indices.size());
    std::fwrite(&nv, 4, 1, f); std::fwrite(&nf, 4, 1, f);
    for (auto &v : its.vertices) std::fwrite(v.data(), 4, 3, f);
    for (auto &t : its.indices) std::fwrite(t.data(), 4, 3, f);
    std::fclose(f);
    std::printf("{\"faces_in\": %zu, \"faces_out\": %u, \"vertices_out\": %u, \"last_error\": %g, \"seconds\": %.2f}\n",
                ib.size() / 3, nf, nv, err, sec);
    return 0;
}
