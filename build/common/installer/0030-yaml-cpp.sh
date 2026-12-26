# ConnectOS installer (not in BLFS 13.1): yaml-cpp reads Calamares' settings.
# SHA256 recorded by ConnectOS when the release was first fetched (2026-12-26).
# TARBALL=yaml-cpp-0.9.0.tar.gz
# SOURCE=https://github.com/jbeder/yaml-cpp/archive/refs/tags/yaml-cpp-0.9.0.tar.gz
# SHA256=25cb043240f828a8c51beb830569634bc7ac603978e0f69d6b63558dadefd49a yaml-cpp-0.9.0.tar.gz

source /connectos-build/config/common/blfs/blfs-env.sh

cmake -B build -G Ninja -D CMAKE_INSTALL_PREFIX=/usr -D CMAKE_BUILD_TYPE=Release \
      -D YAML_BUILD_SHARED_LIBS=ON -D YAML_CPP_BUILD_TESTS=OFF -D YAML_CPP_BUILD_TOOLS=OFF
ninja -C build
ninja -C build install
