# ConnectOS: locale, console, shell defaults (LFS ch. 9.6-9.9 equivalents).
# TARBALL=

cat > /etc/locale.conf << "EOF"
LANG=en_US.UTF-8
EOF

cat > /etc/vconsole.conf << "EOF"
KEYMAP=us
FONT=Lat2-Terminus16
EOF

cat > /etc/inputrc << "EOF"
# Begin /etc/inputrc (ConnectOS)
set horizontal-scroll-mode Off
set meta-flag On
set input-meta On
set convert-meta Off
set output-meta On
set bell-style none
set colored-stats On
set completion-ignore-case On
"\eOd": backward-word
"\eOc": forward-word
"\e[1~": beginning-of-line
"\e[4~": end-of-line
"\e[5~": beginning-of-history
"\e[6~": end-of-history
"\e[3~": delete-char
"\e[2~": quoted-insert
"\eOH": beginning-of-line
"\eOF": end-of-line
"\e[H": beginning-of-line
"\e[F": end-of-line
# End /etc/inputrc
EOF

cat > /etc/shells << "EOF"
/bin/sh
/bin/bash
/usr/bin/sh
/usr/bin/bash
EOF

cat > /etc/profile << "EOF"
# Begin /etc/profile (ConnectOS)
umask 022
for d in /usr/local/bin /usr/bin /usr/local/sbin /usr/sbin; do
  case ":$PATH:" in *":$d:"*) ;; *) PATH="${PATH:+$PATH:}$d";; esac
done
export PATH
# Path helpers used by /etc/profile.d scripts: NAME DIR [VARIABLE], default PATH
pathremove() {
  _pv=${2:-PATH}; _pn=; eval "_po=\${$_pv-}:"
  while [ -n "$_po" ]; do
    _pd=${_po%%:*}; _po=${_po#*:}
    if [ -n "$_pd" ] && [ "$_pd" != "$1" ]; then _pn=${_pn:+$_pn:}$_pd; fi
  done
  eval "export $_pv=\$_pn"
  unset _pv _pn _po _pd
}
pathprepend() { pathremove "$1" "${2:-PATH}"; eval "export ${2:-PATH}=\$1\${${2:-PATH}:+:\$${2:-PATH}}"; }
pathappend()  { pathremove "$1" "${2:-PATH}"; eval "export ${2:-PATH}=\${${2:-PATH}:+\$${2:-PATH}:}\$1"; }
for f in /etc/profile.d/*.sh; do [ -r "$f" ] && . "$f"; done
unset f d
unset -f pathremove pathprepend pathappend
# End /etc/profile
EOF
install -d -m 755 /etc/profile.d

cat > /etc/profile.d/connectos-prompt.sh << "EOF"
if [ -n "$BASH_VERSION" ] && [ -n "$PS1" ]; then
  if [ "$(id -u)" = 0 ]; then
    PS1='\[\e[38;2;255;110;110m\]\u@\h\[\e[0m\]:\[\e[38;2;77;163;255m\]\w\[\e[0m\]# '
  else
    PS1='\[\e[38;2;120;220;200m\]\u@\h\[\e[0m\]:\[\e[38;2;77;163;255m\]\w\[\e[0m\]\$ '
  fi
fi
EOF

cat > /etc/bashrc << "EOF"
# ConnectOS system-wide bash settings for interactive shells
[ -r /etc/profile.d/connectos-prompt.sh ] && . /etc/profile.d/connectos-prompt.sh
alias ls='ls --color=auto'
alias grep='grep --color=auto'
EOF

# Time: UTC hardware clock, synchronised by systemd-timesyncd
cat > /etc/adjtime << "EOF"
0.0 0 0.0
0
UTC
EOF
