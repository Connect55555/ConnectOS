# As in the book, without /etc/sddm.conf: it is written for Xorg, and it would win
# over ConnectOS's settings in /etc/sddm.conf.d.
getent group sddm >/dev/null || groupadd -g 64 sddm
getent passwd sddm >/dev/null || useradd -c "sddm Daemon" -d /var/lib/sddm -u 64 -g sddm -s /bin/false sddm
# SDDM leaves a black screen when its greeter ends in a way it does not expect (seen
# when the text console is chosen while the login screen is still starting).
patch -Np1 << "EOF"
--- a/src/daemon/Display.cpp
+++ b/src/daemon/Display.cpp
@@ -165,6 +165,15 @@
             stop();
         });
         connect(m_greeter, &Greeter::displayServerFailed, this, &Display::displayServerFailed);
+        // The greeter is gone, and nobody has signed in: start it again.
+        connect(m_greeter, &Greeter::ended, this, [this] {
+            QTimer::singleShot(1000, this, [this] {
+                if (m_started && !m_auth->isActive() && !m_greeter->isRunning()) {
+                    qWarning() << "The greeter ended without a login, starting it again";
+                    stop();
+                }
+            });
+        });
     }
 
     Display::~Display() {
--- a/src/daemon/Greeter.cpp
+++ b/src/daemon/Greeter.cpp
@@ -329,6 +329,8 @@
             Q_EMIT ttyFailed();
         } else if (status == Auth::HELPER_SESSION_ERROR) {
             Q_EMIT failed();
+        } else {
+            Q_EMIT ended();
         }
     }
 
--- a/src/daemon/Greeter.h
+++ b/src/daemon/Greeter.h
@@ -64,6 +64,7 @@
         void ttyFailed();
         void failed();
         void displayServerFailed();
+        void ended();
 
     private:
         bool m_started { false };
EOF
mkdir build
cd    build
cmake -D CMAKE_INSTALL_PREFIX=/usr        \
      -D CMAKE_BUILD_TYPE=Release         \
      -D CMAKE_POLICY_VERSION_MINIMUM=3.5 \
      -D RUNTIME_DIR=/run/sddm            \
      -D BUILD_MAN_PAGES=ON               \
      -D BUILD_WITH_QT6=ON                \
      -D DATA_INSTALL_DIR=/usr/share/sddm \
      -D DBUS_CONFIG_FILENAME=sddm_org.freedesktop.DisplayManager.conf \
      ..
make
make install
install -v -dm755 -o sddm -g sddm /var/lib/sddm

cat > /etc/pam.d/sddm << "EOF"
# Begin /etc/pam.d/sddm

auth     requisite      pam_nologin.so
auth     required       pam_env.so

auth     required       pam_succeed_if.so uid >= 1000 quiet
auth     include        system-auth

account  include        system-account
password include        system-password

session  required       pam_limits.so
session  include        system-session

# End /etc/pam.d/sddm
EOF

cat > /etc/pam.d/sddm-autologin << "EOF"
# Begin /etc/pam.d/sddm-autologin

auth     requisite      pam_nologin.so
auth     required       pam_env.so

auth     required       pam_succeed_if.so uid >= 1000 quiet
auth     required       pam_permit.so

account  include        system-account

password required       pam_deny.so

session  required       pam_limits.so
session  include        system-session

# End /etc/pam.d/sddm-autologin
EOF

cat > /etc/pam.d/sddm-greeter << "EOF"
# Begin /etc/pam.d/sddm-greeter

auth     required       pam_env.so
auth     required       pam_permit.so

account  required       pam_permit.so
password required       pam_deny.so
session  required       pam_unix.so
-session optional       pam_systemd.so

# End /etc/pam.d/sddm-greeter
EOF
