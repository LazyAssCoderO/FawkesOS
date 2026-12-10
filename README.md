# LunariaGlass OS (Phoenix Edition)

A lightweight, 60 FPS **Liquid Glass** desktop environment built on Alpine Linux 3.20 with a custom SquashFS + OverlayFS live initramfs, smooth spring animations, an interactive Spotify Liquid Player widget, and built-in glass applications.

## What Was Fixed From Previous Builds
- **Custom Live Initramfs (`initramfs-lunaria`):** Standard Alpine `initramfs-lts` aborts or drops to a shell when booting a standalone `/boot/rootfs.sfs` ISO. This build packs a dedicated BusyBox initramfs that mounts `LUNARIAGLASS` ISO media, mounts `/boot/rootfs.sfs` with writable `tmpfs` OverlayFS, and cleanly executes `switch_root`.
- **Reliable Xorg + Openbox Autostart:** Automatically logs into `tty1` and launches `Xorg` + `Openbox` + `LunariaGlass` at 60 FPS with fallback video drivers (`vesa`, `fbdev`, `vmware`).
- **Liquid Glass UI + Spotify Widget:** Includes physics-smoothed dock magnification, dynamic ambient aura orbs, interactive Spotify Now Playing card with animated equalizer bars, plus Terminal, System Pulse, GlassPad Notes, and Settings.

## How to Build on GitHub Actions
1. Create a new repository on GitHub and upload all files from this ZIP (`README.md`, `scripts/`, `src/`, `.github/`).
2. Open the **Actions** tab and run **Build LunariaGlass OS ISO** (or push to `main`).
3. Download the `lunariaglass-os-amd64` artifact and extract `lunariaglass-os-amd64.iso`.

## VirtualBox Quick Settings
- **Type:** Linux | **Version:** Other Linux (64-bit)
- **RAM:** 2048 MB (2 GB)
- **Storage:** Attach `lunariaglass-os-amd64.iso` to the Optical Drive
- **System > Motherboard:** Place **Optical** first in Boot Order.
