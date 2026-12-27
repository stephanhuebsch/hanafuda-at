#!/bin/bash
# Sperrt die Anmeldung als root und mit Passwort. Erst ausführen, wenn einrichten.sh durch ist, und zwar als eigener Benutzer:
#     ssh hanafuda sudo bash server/absperren.sh
# Läuft absichtlich nicht, wenn man als root angemeldet ist: Wer es so startet, weiß noch nicht, ob der andere Zugang klappt.
# Trotzdem die Sitzung offen lassen, bis eine neue Anmeldung geklappt hat.
set -euo pipefail

[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo ausführen." >&2; exit 1; }
[ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != root ] || { echo "Bitte als eigener Benutzer anmelden und mit sudo ausführen, nicht als root." >&2; exit 1; }
[ -s "$(getent passwd "$SUDO_USER" | cut -d: -f6)/.ssh/authorized_keys" ] || { echo "Bei $SUDO_USER ist kein SSH-Schlüssel hinterlegt." >&2; exit 1; }

# 00-: Bei sshd gilt der erste Eintrag, und manche Anbieter legen eine eigene Datei dazu
datei=/etc/ssh/sshd_config.d/00-hanafuda.conf
cat > "$datei" <<'EOF'
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
EOF
gilt=$(sshd -T) || { rm "$datei"; echo "sshd nimmt die Einstellungen nicht an, nichts geändert." >&2; exit 1; }
for zeile in "permitrootlogin no" "passwordauthentication no" "kbdinteractiveauthentication no" "pubkeyauthentication yes"; do
  grep -qx "$zeile" <<< "$gilt" || { rm "$datei"; echo "„$zeile“ gilt nicht, steht etwas anderes in /etc/ssh/sshd_config? Nichts geändert." >&2; exit 1; }
done
systemctl reload ssh
echo "Gesperrt: root und Passwörter. Jetzt in einem zweiten Terminal prüfen, ob die Anmeldung als $SUDO_USER noch klappt."
