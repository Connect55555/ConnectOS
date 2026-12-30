# As in the book, plus a fix for programs that crashed now and then while they drew icons.
patch -Np1 -i /connectos-build/config/common/patches/gtk4-icon-cache-race.patch

mkdir build
cd    build

meson setup --prefix=/usr            \
            --buildtype=release      \
            -D broadway-backend=true \
            -D introspection=enabled \
            -D vulkan=enabled        \
            ..
ninja

if connectos_run_tests; then
( set +e
env -u{GALLIUM_DRIVER,MESA_LOADER_DRIVER_OVERRIDE}          \
    LIBGL_ALWAYS_SOFTWARE=1 VK_LOADER_DRIVERS_SELECT='lvp*' \
    dbus-run-session meson test --setup x11                 \
                                --no-suite=headless
) || connectos_warn "test step reported failures (see log)"
fi

ninja install
