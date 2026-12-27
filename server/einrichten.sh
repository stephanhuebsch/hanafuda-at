#!/bin/bash
# Richtet den Server (Debian 13) für hanafuda.at ein. Darf beliebig oft laufen, auch nach Änderungen am Caddyfile.
#
# Beim ersten Mal als root, vom Hauptordner des Repos aus:
#     rsync -a -e "ssh -i ~/.ssh/world4you_rsa" server root@SERVER-IP:
#     ssh -i ~/.ssh/world4you_rsa root@SERVER-IP bash server/einrichten.sh
# Hat der Server noch kein rsync: scp -r statt rsync -a -e "ssh …".
# Danach als eigener Benutzer (Eintrag „hanafuda“ in ~/.ssh/config):
#     rsync -a server hanafuda: && ssh hanafuda sudo bash server/einrichten.sh
#
# Vorher sollen hanafuda.at und www.hanafuda.at schon auf den Server zeigen (A, AAAA), sonst bekommt Caddy keine Zertifikate. War es
# umgekehrt: DNS umstellen, warten, dann sudo systemctl restart caddy
#
# Den Zugang für root und mit Passwort sperrt erst absperren.sh, wenn die Anmeldung als eigener Benutzer klappt.
set -euo pipefail

BENUTZER=stephan
ZIEL=/srv/hanafuda # hierher überträgt veroeffentlichen.sh das Spiel
CADDY_KEY=65760C51EDEA2017CEA2CA15155B6D79CA56EA34 # Fingerabdruck des Schlüssels, mit dem Caddy seine Pakete signiert

[ "$(id -u)" = 0 ] || { echo "Bitte als root ausführen (sudo)." >&2; exit 1; }
. /etc/os-release
[ "$ID" = debian ] || { echo "Gedacht für Debian, hier läuft $PRETTY_NAME." >&2; exit 1; }
cd "$(dirname "$0")"
[ -f Caddyfile ] || { echo "Caddyfile fehlt neben diesem Skript." >&2; exit 1; }
schritt() { printf '\n== %s\n' "$*"; }
export DEBIAN_FRONTEND=noninteractive

schritt "System aktualisieren"
apt-get update -qq
apt-get -y -qq -o Dpkg::Options::=--force-confold full-upgrade
apt-get -y -qq install sudo rsync python3 curl gnupg ca-certificates ufw unattended-upgrades

schritt "Benutzer $BENUTZER"
id "$BENUTZER" >/dev/null 2>&1 || adduser --disabled-password --gecos "" "$BENUTZER"
# Ohne Passwort: Anmelden geht nur mit dem SSH-Schlüssel, nach einem Passwort könnte sudo also nicht fragen
echo "$BENUTZER ALL=(ALL) NOPASSWD: ALL" > /etc/sudoers.d/hanafuda.neu
chmod 440 /etc/sudoers.d/hanafuda.neu
visudo -cqf /etc/sudoers.d/hanafuda.neu
mv /etc/sudoers.d/hanafuda.neu /etc/sudoers.d/hanafuda
heim=$(getent passwd "$BENUTZER" | cut -d: -f6)
install -d -m 700 -o "$BENUTZER" -g "$BENUTZER" "$heim/.ssh"
if [ ! -s "$heim/.ssh/authorized_keys" ]; then
  [ -s /root/.ssh/authorized_keys ] || { echo "Bei root ist kein SSH-Schlüssel hinterlegt." >&2; exit 1; }
  # Nur die Schlüssel selbst: Manche Anbieter schreiben Einschränkungen davor, die nur für root gedacht sind
  { grep -oE '(ssh-(rsa|ed25519)|ecdsa-sha2-[a-z0-9-]+) AAAA.*' /root/.ssh/authorized_keys || true; } > "$heim/.ssh/authorized_keys"
  [ -s "$heim/.ssh/authorized_keys" ] || { echo "Kein lesbarer SSH-Schlüssel bei root." >&2; exit 1; }
fi
chown "$BENUTZER:$BENUTZER" "$heim/.ssh/authorized_keys"
chmod 600 "$heim/.ssh/authorized_keys"

schritt "Zugang zum Veröffentlichen"
# Für veroeffentlichen.sh, von Hand und über GitHub: darf nur in $ZIEL schreiben, keine Kommandozeile, kein Lesen, kein sudo
VERLAG=veroeffentlichen
id "$VERLAG" >/dev/null 2>&1 || useradd --system --password '*' --shell /bin/sh --home-dir "/var/lib/$VERLAG" "$VERLAG"
install -d -m 755 -o root -g root "/var/lib/$VERLAG" "/var/lib/$VERLAG/.ssh"
{ grep -ohE '(ssh-(rsa|ed25519)|ecdsa-sha2-[a-z0-9-]+) AAAA.*' "$heim/.ssh/authorized_keys" github.pub \
  | sed "s|^|restrict,command=\"/usr/bin/rrsync -wo -munge $ZIEL\" |"; } > "/var/lib/$VERLAG/.ssh/authorized_keys"
install -d -m 755 "$ZIEL"
chown -R "$VERLAG:$VERLAG" "$ZIEL"

schritt "Name, Uhrzeit, Protokolle"
hostnamectl set-hostname hanafuda
grep -qE '^127\.0\.1\.1\s+hanafuda$' /etc/hosts || echo "127.0.1.1 hanafuda" >> /etc/hosts
[ ! -d /etc/cloud/cloud.cfg.d ] || echo "preserve_hostname: true" > /etc/cloud/cloud.cfg.d/99-hanafuda.cfg
timedatectl set-timezone Europe/Vienna
dpkg -s chrony >/dev/null 2>&1 || dpkg -s ntpsec >/dev/null 2>&1 || apt-get -y -qq install systemd-timesyncd
install -d /etc/systemd/journald.conf.d
printf '[Journal]\nSystemMaxUse=200M\nMaxRetentionSec=1month\nMaxFileSec=1day\n' > /etc/systemd/journald.conf.d/hanafuda.conf
# IP-Adressen abgewehrter Zugriffe stehen darin; wie lange, steht auch in der Datenschutzerklärung (index.html, Seite „impressum“). MaxFileSec: Gelöscht
# werden nur ganze Dateien
systemctl restart systemd-journald

schritt "Auslagerungsspeicher"
if [ -n "$(swapon --show --noheadings)" ]; then
  echo "Schon vorhanden."
elif fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile; then
  grep -q '^/swapfile ' /etc/fstab || echo "/swapfile none swap sw 0 0" >> /etc/fstab
  echo "vm.swappiness = 10" > /etc/sysctl.d/99-hanafuda.conf
  sysctl -q -p /etc/sysctl.d/99-hanafuda.conf
else
  rm -f /swapfile
  echo "Geht auf diesem Server nicht, weiter ohne."
fi

schritt "Sicherheitsupdates von selbst"
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
APT::Periodic::AutocleanInterval "7";
EOF
# Ergänzt die Vorgaben von Debian (Sicherheitsupdates und stabile Aktualisierungen) um Caddy
cat > /etc/apt/apt.conf.d/52hanafuda <<'EOF'
Unattended-Upgrade::Origins-Pattern:: "origin=cloudsmith/caddy/stable";
Unattended-Upgrade::Remove-Unused-Dependencies "true";
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "04:30";
EOF

schritt "Webserver Caddy"
# Das Paket von Debian ist mehrere Jahre alt, darum das von Caddy selbst
ring=/usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -fsSL https://dl.cloudsmith.io/public/caddy/stable/gpg.key | gpg --batch --yes --dearmor -o "$ring.neu"
gpg --show-keys --with-colons "$ring.neu" | grep -q "^fpr:.*:$CADDY_KEY:" || { rm "$ring.neu"; echo "Caddys Schlüssel ist nicht der erwartete, bitte nachsehen." >&2; exit 1; }
mv "$ring.neu" "$ring"
chmod 644 "$ring"
echo "deb [signed-by=$ring] https://dl.cloudsmith.io/public/caddy/stable/deb/debian any-version main" > /etc/apt/sources.list.d/caddy-stable.list
apt-get update -qq
apt-get -y -qq -o Dpkg::Options::=--force-confold install caddy
caddy validate --adapter caddyfile --config Caddyfile >/dev/null 2>&1 || { caddy validate --adapter caddyfile --config Caddyfile; exit 1; }
install -m 644 Caddyfile /etc/caddy/Caddyfile
systemctl enable -q caddy
systemctl reload-or-restart caddy

schritt "Firewall"
ssh_port=$(sshd -T | awk '$1 == "port" { print $2; exit }')
ufw default deny incoming >/dev/null
ufw default allow outgoing >/dev/null
ufw allow "$ssh_port/tcp" >/dev/null
ufw allow 80/tcp >/dev/null
ufw allow 443 >/dev/null # tcp und udp (HTTP/3)
ufw --force enable
ufw status

schritt "Fertig"
echo "Jetzt in einem zweiten Terminal die Anmeldung als $BENUTZER testen, dann: sudo bash server/absperren.sh"
echo "Beim ersten Mal danach neu starten, damit der aktuelle Kernel läuft: sudo reboot"
