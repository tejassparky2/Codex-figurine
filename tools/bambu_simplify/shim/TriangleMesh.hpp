// Minimal stand-in for libslic3r's TriangleMesh.hpp / libslic3r.h / admesh stl.h: ONLY the types that
// vendor/libslic3r/QuadricEdgeCollapse.cpp uses (indexed_triangle_set, stl_vertex, Vec3f/Vec3d/Vec3i, coord_t,
// ArithmeticOnly).  Definitions follow libslic3r (Bambu Studio, AGPL-3.0); this file is glue, the algorithm is
// the unchanged vendor file.  See ../README.md.
#pragma once
#include <cstdint>
#include <vector>
#include <limits>
#include <utility>
#include <cstddef>
#include <functional>
#include <algorithm>
#include <cmath>
#include <type_traits>
#include <string>
#include <Eigen/Geometry>

using stl_vertex = Eigen::Matrix<float, 3, 1, Eigen::DontAlign>;
using stl_triangle_vertex_indices = Eigen::Matrix<int, 3, 1, Eigen::DontAlign>;

struct indexed_triangle_set {
    std::vector<stl_triangle_vertex_indices> indices;
    std::vector<stl_vertex> vertices;
};

namespace Slic3r {
using coord_t = int64_t;
template<class T, class O = T> using ArithmeticOnly = std::enable_if_t<std::is_arithmetic<T>::value, O>;
using Vec3f = Eigen::Matrix<float, 3, 1, Eigen::DontAlign>;
using Vec3d = Eigen::Matrix<double, 3, 1, Eigen::DontAlign>;
using Vec3i = Eigen::Matrix<int, 3, 1, Eigen::DontAlign>;
}
