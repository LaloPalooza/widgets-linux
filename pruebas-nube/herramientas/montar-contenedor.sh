#!/bin/sh
# Reconstruye desde cero el contenedor de pruebas «arch» (sesión nueva de claude.ai/code). Tarda ~20-30 min
# (Quickshell se compila). Uso, como root en la VM:  sh pruebas-nube/herramientas/montar-contenedor.sh
# Necesita red a: geo.mirror.pkgbuild.com, github.com, git.outfoxxed.me (si la red las bloquea: parar y avisar).
set -eu
REPO=$(cd "$(dirname "$0")/../.." && pwd)
S=${S:-/tmp/pruebas}                 # carpeta compartida con el contenedor (se monta en /s)
mkdir -p "$S/out" && chmod 777 "$S/out"
cp "$(dirname "$0")"/*.sh "$(dirname "$0")"/*.py "$(dirname "$0")"/fondo "$(dirname "$0")"/systemctl "$S/" 2>/dev/null || true
mkdir -p "$S/vp" && cp "$(dirname "$0")/vp.c" "$S/vp/"

# 1. Docker y reenvío del proxy (el puerto del proxy cambia entre sesiones; el contenedor usa siempre 34165)
pgrep -x dockerd >/dev/null || { (dockerd > "$S/dockerd.log" 2>&1 &); sleep 6; }
PUERTO=$(echo "${HTTPS_PROXY:-}" | sed 's/.*://')
[ -n "$PUERTO" ] && [ "$PUERTO" != 34165 ] && { (setsid python3 "$S/reenvio.py" 34165 "$PUERTO" > "$S/reenvio.log" 2>&1 &); }

# 2. end-4 en el commit probado
[ -d "$S/end4" ] || { git clone -q https://github.com/end-4/dots-hyprland.git "$S/end4"; git -C "$S/end4" checkout -q 21733c3; }

# 3. Contenedor Arch con red del anfitrión, certificado del proxy y espejo rápido
docker rm -f arch >/dev/null 2>&1 || true
docker run -d --name arch --network host -e HTTPS_PROXY=http://127.0.0.1:34165 -e https_proxy=http://127.0.0.1:34165 \
    -v "$S":/s -v "$REPO":/repo:ro -v "$S/out":/out archlinux:latest sleep infinity >/dev/null
docker cp /root/.ccr/ca-bundle.crt arch:/etc/ca-certificates/trust-source/anchors/ccr.crt
docker exec arch sh -c 'trust extract-compat
echo "Server = https://geo.mirror.pkgbuild.com/\$repo/os/\$arch" > /etc/pacman.d/mirrorlist
sed -i "s/^#ParallelDownloads.*/ParallelDownloads = 4/" /etc/pacman.conf
pacman -Syu --noconfirm >/dev/null'

# 4. Paquetes: los que pide end-4 (sdata/dist-arch/*/PKGBUILD) que existan en los repos + herramientas de prueba
for f in "$S"/end4/sdata/dist-arch/*/PKGBUILD; do awk '/^(depends|makedepends)=\(/{f=1;next} f&&/^\)/{f=0} f' "$f"; done \
    | sed 's/#.*//; s/[\x27"]//g' | tr ' ' '\n' | grep -E '^[a-z0-9][a-z0-9.+_-]*$' | sort -u > "$S/pk.txt"
docker exec arch sh -c 'rm -f /s/ok.txt; for p in $(cat /s/pk.txt); do pacman -Si $p >/dev/null 2>&1 && echo $p >> /s/ok.txt; done
pacman -S --noconfirm --needed base-devel sway grim wayland-utils mesa-utils tmux python texlive-bin glibc-locales \
    wlr-protocols ttf-material-symbols-variable noto-fonts ttf-dejavu qt6-multimedia-ffmpeg qt6-shadertools \
    cava rclone ffmpeg mpv mpv-mpris playerctl uv $(cat /s/ok.txt) >/dev/null
setcap -r /usr/bin/sway 2>/dev/null || true
sed -i "s/^#es_MX.UTF-8/es_MX.UTF-8/" /etc/locale.gen; locale-gen >/dev/null'

# 5. Quickshell 0.3.2 compilado (el de los repos puede no coincidir con la laptop)
docker exec arch sh -c 'cd /root && git clone -q https://git.outfoxxed.me/quickshell/quickshell.git qs && cd qs &&
git checkout -q 4f508be500dea6e5732cc3d50382a0048b17e7b1 &&
cmake -GNinja -B build -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_INSTALL_PREFIX=/usr -DINSTALL_QML_PREFIX=lib/qt6/qml -DCRASH_REPORTER=OFF >/dev/null &&
cmake --build build -j4 > /root/qs-build.log 2>&1 && cmake --install build >/dev/null && qs --version'

# 6. Puntero virtual (clics, arrastres, capturas con grim)
docker exec arch sh -c 'mkdir -p /root/vp && cd /root/vp && cp /s/vp/vp.c . && X=/usr/share/wlr-protocols/unstable/wlr-virtual-pointer-unstable-v1.xml &&
wayland-scanner client-header $X vp-proto.h && wayland-scanner private-code $X vp-proto.c && gcc -O1 -o /usr/local/bin/vp vp.c vp-proto.c -lwayland-client'

# 7. Usuario lalo con end-4 + la colección (copia desechable), venv de end-4, fondos y música de prueba
docker exec arch sh -c 'id lalo >/dev/null 2>&1 || useradd -m -u 1000 lalo
python3 -I /s/montar.py /repo /s/end4/dots /home/lalo >/dev/null
printf "output HEADLESS-1 mode 1920x1080\nexec true\n" > /home/lalo/sway.conf
mkdir -p /home/lalo/Imágenes /home/lalo/Música /home/lalo/Descargas
for w in ScarletTree Coast MilkyWay Kokkini; do f=$(ls -S /usr/share/wallpapers/$w/contents/images/* 2>/dev/null | head -1); [ -n "$f" ] && cp "$f" /home/lalo/Imágenes/$w.png; done
chown -R lalo:lalo /home/lalo
grep -iE "^(materialyoucolor|pillow)==" /s/end4/sdata/uv/requirements.txt > /tmp/req.txt; chmod 644 /tmp/req.txt
su lalo -c "cd ~ && VIRTUAL_ENV=.local/state/quickshell/.venv uv venv -q .local/state/quickshell/.venv && VIRTUAL_ENV=.local/state/quickshell/.venv uv pip install -q -r /tmp/req.txt numpy"
su lalo -c "cd ~ && .local/state/quickshell/.venv/bin/python /s/pista.py /tmp/pista.wav && ffmpeg -loglevel error -y -i /tmp/pista.wav -metadata title=\"Atardecer en la nube\" ~/Música/atardecer.flac"'

# 8. Arrancar la sesión: sway sin pantalla + audio + mpv + end-4
docker exec arch sh /s/arrancar.sh 25 >/dev/null 2>&1 || true
echo "Listo. Captura de prueba:"; docker exec arch su lalo -c 'printf "g listo\n" | XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 vp -'; ls -la "$S/out/listo.png"
