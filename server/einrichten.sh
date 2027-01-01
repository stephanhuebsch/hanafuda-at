#!/bin/bash
# Richtet den Server (Debian 13) für hanafuda.at ein. Darf beliebig oft laufen, auch nach Änderungen am Caddyfile.
#
# Beim ersten Mal als root, vom Hauptordner des Repos aus:
#     rsync -a -e "ssh -i ~/.ssh/world4you_rsa" server js root@SERVER-IP:
#     ssh -i ~/.ssh/world4you_rsa root@SERVER-IP bash server/einrichten.sh
# Hat der Server noch kein rsync: scp -r statt rsync -a -e "ssh …".
# Danach als eigener Benutzer (Eintrag „hanafuda“ in ~/.ssh/config):
#     rsync -a --delete server js hanafuda: && ssh hanafuda sudo bash server/einrichten.sh
# js gehört dazu: Der Dienst für die Konten leitet auch die Partien gegen Menschen, mit denselben Regeln und Bots wie die App.
#
# Vorher sollen hanafuda.at und www.hanafuda.at schon auf den Server zeigen (A, AAAA), sonst bekommt Caddy keine Zertifikate. War es
# umgekehrt: DNS umstellen, warten, dann sudo systemctl restart caddy
#
# Den Zugang für root und mit Passwort sperrt erst absperren.sh, wenn die Anmeldung als eigener Benutzer klappt.
set -euo pipefail

BENUTZER=stephan
ZIEL=/srv/hanafuda # hierher überträgt veroeffentlichen.sh das Spiel
CADDY_KEY=65760C51EDEA2017CEA2CA15155B6D79CA56EA34 # Fingerabdruck des Schlüssels, mit dem Caddy seine Pakete signiert
NODE_KEY=6F71F525282841EEDAF851B42F59B5F99B1BE0B4 # dasselbe für NodeSource, von dort kommt Node.js
NODE=24 # Fassung mit Langzeitpflege (bis April 2028)

[ "$(id -u)" = 0 ] || { echo "Bitte als root ausführen (sudo)." >&2; exit 1; }
. /etc/os-release
[ "$ID" = debian ] || { echo "Gedacht für Debian, hier läuft $PRETTY_NAME." >&2; exit 1; }
cd "$(dirname "$0")"
[ -f Caddyfile ] && [ -f konten/konten.mjs ] && [ -f ../js/capture.js ] || { echo "Neben diesem Skript fehlt etwas, bitte die Ordner server und js ganz übertragen." >&2; exit 1; }
schritt() { printf '\n== %s\n' "$*"; }
# schluessel <Adresse> <Fingerabdruck> <Datei>: holt den Schlüssel einer Paketquelle und nimmt ihn nur, wenn es der erwartete ist
schluessel() {
  curl -fsSL "$1" | gpg --batch --yes --dearmor -o "$3.neu"
  gpg --show-keys --with-colons "$3.neu" | grep -q "^fpr:.*:$2:" || { rm "$3.neu"; echo "Der Schlüssel von $1 ist nicht der erwartete, bitte nachsehen." >&2; exit 1; }
  mv "$3.neu" "$3"
  chmod 644 "$3"
}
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
# Ergänzt die Vorgaben von Debian (Sicherheitsupdates und stabile Aktualisierungen) um Caddy und Node.js
cat > /etc/apt/apt.conf.d/52hanafuda <<'EOF'
Unattended-Upgrade::Origins-Pattern:: "origin=cloudsmith/caddy/stable";
Unattended-Upgrade::Origins-Pattern:: "origin=. nodistro,label=. nodistro";
Unattended-Upgrade::Remove-Unused-Dependencies "true";
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "04:30";
EOF

schritt "Konten"
# Node.js von NodeSource: Das von Debian ist zu alt, ihm fehlt die eingebaute Datenbank
ring=/usr/share/keyrings/nodesource.gpg
schluessel https://deb.nodesource.com/gpgkey/nodesource.gpg.key "$NODE_KEY" "$ring"
echo "deb [signed-by=$ring] https://deb.nodesource.com/node_$NODE.x nodistro main" > /etc/apt/sources.list.d/nodesource.list
printf 'Package: nodejs\nPin: origin deb.nodesource.com\nPin-Priority: 600\n' > /etc/apt/preferences.d/nodesource
apt-get update -qq
apt-get -y -qq install nodejs
id hanafuda-konten >/dev/null 2>&1 || useradd --system --password '*' --shell /usr/sbin/nologin --home-dir /nonexistent --no-create-home hanafuda-konten
# In denselben Ordnern wie im Repo, der Dienst holt sich die Regeln aus ../../js
PROGRAMM=/usr/local/lib/hanafuda
install -d -m 755 "$PROGRAMM/server"
rsync -r --delete --chmod=D755,F644 --exclude=lang ../js "$PROGRAMM/"
rsync -r --delete --chmod=D755,F644 --exclude='*.test.mjs' --exclude='*.service' --exclude='*.timer' konten "$PROGRAMM/server/"
rm -f "$PROGRAMM/konten.mjs" # lag bis Version 246 hier
install -m 644 konten/hanafuda-konten.service konten/hanafuda-laender.service konten/hanafuda-laender.timer /etc/systemd/system/
printf '#!/bin/sh\n# Konto zum Testen, bei dem alles freigeschaltet ist: sudo hanafuda-tester Admin\ncd / && exec runuser -u hanafuda-konten -- env STATE_DIRECTORY=/var/lib/hanafuda-konten /usr/bin/node /usr/local/lib/hanafuda/server/konten/konten.mjs --tester "$1"\n' > /usr/local/sbin/hanafuda-tester
cat > /usr/local/sbin/hanafuda-konto <<'EOF'
#!/bin/sh
# Wenn sich jemand danebenbenimmt: sudo hanafuda-konto umbenennen <alt> <neu> | sperren <name> | entsperren <name>. Was das bewirkt, steht oben in konten.mjs
[ "$1" ] || set -- hilfe
cd / && exec runuser -u hanafuda-konten -- env STATE_DIRECTORY=/var/lib/hanafuda-konten /usr/bin/node /usr/local/lib/hanafuda/server/konten/konten.mjs "$@"
EOF
chmod 755 /usr/local/sbin/hanafuda-tester /usr/local/sbin/hanafuda-konto
systemctl daemon-reload
systemctl enable -q --now hanafuda-laender.timer
[ -s /var/lib/hanafuda-laender/laender.csv ] || systemctl start hanafuda-laender || echo "Die Länderliste lässt sich gerade nicht laden, die Besucherstatistik zeigt vorerst keine Länder. Später: sudo systemctl start hanafuda-laender"
systemctl enable -q hanafuda-konten
systemctl restart hanafuda-konten
for i in $(seq 20); do # antwortet er? Ohne Anmeldung sagt er 401
  [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8088/api/state)" = 401 ] && break
  [ "$i" -lt 20 ] || { journalctl -u hanafuda-konten -n 30 --no-pager; echo "Der Dienst für die Konten läuft nicht." >&2; exit 1; }
  sleep .5
done
echo "Läuft mit Node.js $(node --version)."

schritt "Webserver Caddy"
# Das Paket von Debian ist mehrere Jahre alt, darum das von Caddy selbst
ring=/usr/share/keyrings/caddy-stable-archive-keyring.gpg
schluessel https://dl.cloudsmith.io/public/caddy/stable/gpg.key "$CADDY_KEY" "$ring"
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
