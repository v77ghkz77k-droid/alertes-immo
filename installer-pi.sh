#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ "$(id -u)" = 0 ]; then
    echo "Utilise ton compte habituel sans sudo pour lancer ce script."
    exit 1
fi
command -v loginctl >/dev/null
systemctl --user show-environment >/dev/null
/usr/bin/python3 -B -m unittest
dossier=$(pwd -P)
if [[ ! "$dossier" =~ ^/[a-zA-Z0-9._/-]+$ ]]; then
    echo "Utilise un chemin simple sans espaces pour le dépôt."
    exit 1
fi
umask 077
/usr/bin/python3 -B veille.py --configurer
mkdir -p "$HOME/.config/systemd/user"
cat > "$HOME/.config/systemd/user/alertes-immo.service" <<EOF
[Unit]
Description=Alertes immobilières Telegram

[Service]
WorkingDirectory=$dossier
ExecStart=/usr/bin/python3 -Bu veille.py --service
Restart=always
RestartSec=90
UMask=0077
Nice=10
NoNewPrivileges=yes

[Install]
WantedBy=default.target
EOF
if [ "$(loginctl show-user "$(id -un)" -p Linger --value)" != yes ]; then
    sudo loginctl enable-linger "$(id -un)"
fi
systemctl --user daemon-reload
systemctl --user enable alertes-immo.service
systemctl --user restart alertes-immo.service
sleep 3
systemctl --user is-active alertes-immo.service
