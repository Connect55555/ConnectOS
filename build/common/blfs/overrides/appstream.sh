# Override: the book ends by describing the system as "Linux From Scratch" in
# the software catalogue. This writes a ConnectOS entry instead, from
# os-release, and checks it. The build commands are the book's.
mkdir build
cd    build

meson setup --prefix=/usr            \
            --buildtype=release      \
            -D apidocs=false         \
            -D bash-completion=false \
            -D stemming=false   ..
ninja

ninja install
rm -rf /usr/share/doc/appstream-1.1.6
mv -v /usr/share/doc/appstream{,-1.1.6}

# AppStream looks the system up as <reversed HOME_URL host>.<ID>.
( source /etc/os-release
  host="${HOME_URL#*://}"
  host="${host%%/*}"
  [ "$host" = github.com ] || { echo "HOME_URL host is '$host', update the component id" >&2; exit 1; }
  install -vdm755 /usr/share/metainfo
  cat > "/usr/share/metainfo/com.github.$ID.metainfo.xml" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<component type="operating-system">
  <id>com.github.$ID</id>
  <name>$NAME</name>
  <summary>Independent desktop Linux system built from source</summary>
  <description>
    <p>
      ConnectOS is an independent Linux operating system for desktop
      computers, built from source.
    </p>
  </description>
  <url type="homepage">$HOME_URL</url>
  <metadata_license>MIT</metadata_license>
  <developer id="com.github.$ID">
    <name>ConnectOS</name>
  </developer>
</component>
EOF
)
ldconfig
appstreamcli validate --no-net /usr/share/metainfo/com.github.connectos.metainfo.xml
