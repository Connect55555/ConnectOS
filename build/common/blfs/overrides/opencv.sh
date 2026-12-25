# Only the two parts that Spectacle uses, to blur and join pictures.
patch -Np1 -i ../opencv-4.13.0-ffmpeg-9.0.patch
mkdir build
cd    build
cmake -D CMAKE_INSTALL_PREFIX=/usr      \
      -D CMAKE_BUILD_TYPE=Release       \
      -D BUILD_LIST=core,imgproc        \
      -D BUILD_PERF_TESTS=OFF           \
      -D BUILD_TESTS=OFF                \
      -D BUILD_opencv_apps=OFF          \
      -D ENABLE_PRECOMPILED_HEADERS=OFF \
      -D CMAKE_SKIP_INSTALL_RPATH=ON    \
      -D OPENCV_GENERATE_PKGCONFIG=ON   \
      -W no-author ..
make
make install
