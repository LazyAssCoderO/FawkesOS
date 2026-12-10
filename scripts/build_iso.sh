#!/usr/bin/env bash
set -euo pipefail

ALPINE_VER="3.20"
ALPINE_PATCH="3.20.3"
ARCH="x86_64"
WORK="/tmp/lunaria-work"
ROOTFS="${WORK}/rootfs"
INITRD_DIR="${WORK}/initrd"
ISO_DIR="${WORK}/iso"
OUT_DIR="$(pwd)/out"

rm -rf "${WORK}" "${OUT_DIR}"
mkdir -p "${ROOTFS}" "${INITRD_DIR}" "${ISO_DIR}/boot/grub" "${OUT_DIR}"

echo "[1/7] Downloading Alpine ${ALPINE_PATCH} minirootfs..."
TARBALL="alpine-minirootfs-${ALPINE_PATCH}-${ARCH}.tar.gz"
curl -fsSL "https://dl-cdn.alpinelinux.org/alpine/v${ALPINE_VER}/releases/${ARCH}/${TARBALL}" -o "${WORK}/${TARBALL}"
tar -xzf "${WORK}/${TARBALL}" -C "${ROOTFS}"

echo "[2/7] Configuring repositories and DNS..."
cp /etc/resolv.conf "${ROOTFS}/etc/resolv.conf"
cat > "${ROOTFS}/etc/apk/repositories" <<EOF
https://dl-cdn.alpinelinux.org/alpine/v${ALPINE_VER}/main
https://dl-cdn.alpinelinux.org/alpine/v${ALPINE_VER}/community
EOF

mount --bind /dev "${ROOTFS}/dev"
mount --bind /proc "${ROOTFS}/proc"
mount --bind /sys "${ROOTFS}/sys"

cleanup() {
  umount -lf "${ROOTFS}/dev" 2>/dev/null || true
  umount -lf "${ROOTFS}/proc" 2>/dev/null || true
  umount -lf "${ROOTFS}/sys" 2>/dev/null || true
}
trap cleanup EXIT

echo "[3/7] Installing Linux kernel, Xorg, Openbox, Picom, Python3/Tkinter & fonts..."
chroot "${ROOTFS}" /sbin/apk update
chroot "${ROOTFS}" /sbin/apk add --no-cache \
  alpine-base openrc linux-lts linux-firmware-none \
  eudev udev-init-scripts dbus \
  xorg-server xf86-video-vesa xf86-video-fbdev xf86-video-vmware xf86-input-libinput \
  xinit xrandr xsetroot xrdb mesa-dri-gallium \
  openbox picom unclutter \
  python3 py3-tkinter py3-pillow \
  ttf-dejavu font-noto \
  alsa-utils bash coreutils util-linux

echo "[4/7] Configuring OpenRC services, autologin & X11 session..."
chroot "${ROOTFS}" rc-update add devfs sysinit
chroot "${ROOTFS}" rc-update add dmesg sysinit
chroot "${ROOTFS}" rc-update add udev sysinit
chroot "${ROOTFS}" rc-update add udev-trigger sysinit
chroot "${ROOTFS}" rc-update add udev-settle sysinit
chroot "${ROOTFS}" rc-update add hwdrivers sysinit
chroot "${ROOTFS}" rc-update add modules boot
chroot "${ROOTFS}" rc-update add sysctl boot
chroot "${ROOTFS}" rc-update add hostname boot
chroot "${ROOTFS}" rc-update add bootmisc boot
chroot "${ROOTFS}" rc-update add dbus default
chroot "${ROOTFS}" rc-update add local default

echo "lunariaglass" > "${ROOTFS}/etc/hostname"
chroot "${ROOTFS}" passwd -d root

# Autologin root on tty1 and immediately start X11
cat > "${ROOTFS}/etc/inittab" <<'EOF'
::sysinit:/sbin/openrc sysinit
::sysinit:/sbin/openrc boot
::wait:/sbin/openrc default
tty1::respawn:/bin/login -f root
tty2::respawn:/sbin/getty 38400 tty2
::ctrlaltdel:/sbin/reboot
::shutdown:/sbin/openrc shutdown
EOF

cat > "${ROOTFS}/root/.profile" <<'EOF'
if [ -z "$DISPLAY" ] && [ "$(tty)" = "/dev/tty1" ]; then
  exec startx -- -nocursor vt1 >/tmp/xorg.log 2>&1
fi
EOF

# Install LunariaGlass Shell & Openbox configuration
mkdir -p "${ROOTFS}/opt/lunariaglass" "${ROOTFS}/root/.config/openbox" "${ROOTFS}/root/.config/picom"
cp src/lunaria_shell.py "${ROOTFS}/opt/lunariaglass/lunaria_shell.py"
chmod +x "${ROOTFS}/opt/lunariaglass/lunaria_shell.py"

cat > "${ROOTFS}/root/.xinitrc" <<'EOF'
#!/bin/sh
xset s off
xset -dpms
xset s noblank
xsetroot -solid "#060913"
xrdb -merge <<XRDB
Xft.dpi: 96
Xft.antialias: 1
Xft.hinting: 1
Xft.rgba: rgb
XRDB
exec openbox-session
EOF
chmod +x "${ROOTFS}/root/.xinitrc"

cat > "${ROOTFS}/root/.config/openbox/autostart" <<'EOF'
picom --config /root/.config/picom/picom.conf -b 2>/dev/null || true
while true; do
  python3 /opt/lunariaglass/lunaria_shell.py
  sleep 0.5
done &
EOF
chmod +x "${ROOTFS}/root/.config/openbox/autostart"

cat > "${ROOTFS}/root/.config/picom/picom.conf" <<'EOF'
backend = "xrender";
vsync = false;
shadow = true;
shadow-radius = 18;
shadow-opacity = 0.45;
fading = true;
fade-in-step = 0.06;
fade-out-step = 0.06;
EOF

rm -rf "${ROOTFS}/var/cache/apk/"* "${ROOTFS}/etc/resolv.conf"

echo "[5/7] Building custom initramfs with squashfs + overlayfs live boot..."
KVER=$(ls "${ROOTFS}/lib/modules" | head -n 1)
cp "${ROOTFS}/boot/vmlinuz-lts" "${ISO_DIR}/boot/vmlinuz-lts"

mkdir -p "${INITRD_DIR}"/{bin,sbin,etc,proc,sys,dev,mnt/cdrom,mnt/ro,mnt/rw,mnt/sysroot,lib/modules}
cp "${ROOTFS}/bin/busybox" "${INITRD_DIR}/bin/busybox"
for cmd in sh ash mount umount mkdir switch_root sleep cat ls modprobe blkid find grep awk sed dmesg mdev; do
  ln -sf /bin/busybox "${INITRD_DIR}/bin/${cmd}"
done

mkdir -p "${INITRD_DIR}/lib/modules/${KVER}"
for mod in isofs squashfs overlay loop cdrom sr_mod sd_mod libata ata_piix ata_generic ahci libahci virtio virtio_ring virtio_pci virtio_blk virtio_scsi usb-storage xhci-hcd ehci-hcd ohci-hcd uhci-hcd; do
  find "${ROOTFS}/lib/modules/${KVER}" -name "${mod}.ko*" -exec cp --parents {} "${INITRD_DIR}/" \; 2>/dev/null || true
done
chroot "${ROOTFS}" depmod "${KVER}" 2>/dev/null || true
cp "${ROOTFS}/lib/modules/${KVER}/modules."* "${INITRD_DIR}/lib/modules/${KVER}/" 2>/dev/null || true

cat > "${INITRD_DIR}/init" <<'EOF'
#!/bin/sh
export PATH=/bin:/sbin

mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev || mdev -s

echo ">>> LunariaGlass OS Live Boot Initializing..."

for mod in loop squashfs overlay isofs cdrom sr_mod sd_mod ata_piix ahci virtio_pci virtio_blk virtio_scsi usb-storage xhci-hcd ehci-hcd; do
  modprobe "$mod" 2>/dev/null || true
done

sleep 2
mdev -s

BOOT_DEV=""
for i in 1 2 3 4 5 6 7 8 9 10; do
  for dev in /dev/sr* /dev/cdrom /dev/sd* /dev/vd* /dev/nvme*; do
    [ -b "$dev" ] || continue
    if mount -r -t iso9660 "$dev" /mnt/cdrom 2>/dev/null; then
      if [ -f /mnt/cdrom/boot/rootfs.sfs ]; then
        BOOT_DEV="$dev"
        break 2
      fi
      umount /mnt/cdrom 2>/dev/null || true
    fi
  done
  sleep 1
  mdev -s
done

if [ -z "$BOOT_DEV" ]; then
  echo "ERROR: Could not locate LunariaGlass boot media (/boot/rootfs.sfs)."
  exec /bin/sh
fi

echo ">>> Found boot media on ${BOOT_DEV}, mounting squashfs + overlayfs..."
mount -t squashfs -o loop,ro /mnt/cdrom/boot/rootfs.sfs /mnt/ro
mount -t tmpfs -o size=75% tmpfs /mnt/rw
mkdir -p /mnt/rw/upper /mnt/rw/work
mount -t overlay overlay -o lowerdir=/mnt/ro,upperdir=/mnt/rw/upper,workdir=/mnt/rw/work /mnt/sysroot

mkdir -p /mnt/sysroot/mnt/cdrom
mount --move /mnt/cdrom /mnt/sysroot/mnt/cdrom

mount --move /proc /mnt/sysroot/proc
mount --move /sys /mnt/sysroot/sys
mount --move /dev /mnt/sysroot/dev

echo ">>> Switching root to LunariaGlass OS..."
exec switch_root /mnt/sysroot /sbin/init
EOF
chmod +x "${INITRD_DIR}/init"

(cd "${INITRD_DIR}" && find . | cpio -H newc -o | gzip -9 > "${ISO_DIR}/boot/initramfs-lunaria")

echo "[6/7] Compressing rootfs into squashfs..."
cleanup
mksquashfs "${ROOTFS}" "${ISO_DIR}/boot/rootfs.sfs" -comp gzip -noappend

echo "[7/7] Generating GRUB bootloader and hybrid ISO..."
cat > "${ISO_DIR}/boot/grub/grub.cfg" <<'EOF'
set timeout=2
set default=0

menuentry "LunariaGlass OS (Phoenix Edition - Liquid UI)" {
    linux /boot/vmlinuz-lts quiet loglevel=3 vga=792
    initrd /boot/initramfs-lunaria
}

menuentry "LunariaGlass OS (Safe Graphics / Verbose Mode)" {
    linux /boot/vmlinuz-lts nomodeset loglevel=7
    initrd /boot/initramfs-lunaria
}
EOF

grub-mkrescue -o "${OUT_DIR}/lunariaglass-os-amd64.iso" "${ISO_DIR}" -- -volid "LUNARIAGLASS"
ls -lh "${OUT_DIR}/lunariaglass-os-amd64.iso"
