# Howdy Manager

A native GTK4/libadwaita GUI for managing [Howdy](https://github.com/boltgolt/howdy) face authentication on Ubuntu 25.10.

## Features

| Section | What you can do |
|---|---|
| **Dashboard** | Live status, stats, quick actions |
| **Enrolled Faces** | List, rename and remove face models |
| **Add New Face** | Enroll new faces with live terminal output |
| **Core Settings** | disabled, detection_notice, no_confirmation, suppress_unknown, ignore_ssh, ignore_closed_lid, use_cnn, timeout |
| **Video & Camera** | device_path, frame size, certainty, dark_threshold, exposure, max_frames, mirror, grayscale |
| **Snapshots** | capture_failed, capture_successful, storage path |
| **Debug** | end_report, verbose logging, run `howdy test` |
| **PAM Integration** | Toggle Howdy on/off per PAM service (sudo, login, gdm-password, polkit-1…) |
| **Auth Logs** | Live tail of Howdy entries from /var/log/auth.log |

## Requirements

- Ubuntu 25.10 (or any Ubuntu with GTK4 + libadwaita)
- Howdy installed (`sudo apt install howdy` via the boltgolt PPA)
- Python 3.10+, python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1

## Install

```bash
cd howdy-manager
chmod +x install.sh
./install.sh
```

Then launch **Howdy Manager** from your app drawer or Activities search.

## Uninstall

```bash
./uninstall.sh
```

## Notes

- All privileged operations (reading/writing config, PAM files, running `howdy` commands) use `pkexec` — you'll be prompted for your password via a polkit dialog.
- Config is read from and written to `/lib/security/howdy/config.ini`.
