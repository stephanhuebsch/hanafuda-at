// Einladungen: Wer ein Konto hat, lädt Freunde per Link zu einer Partie nach eigenen Regeln ein; sie selbst brauchen keines. Gehört zu partien.mjs, die Gegenstelle im
// Browser ist js/friends.js.
//
// Eine Einladung (room) hat einen kurzen Code, der im Link steht, und gilt LASTS lang. In people sitzt, wer sie angenommen hat, der Einladende zuerst. Los geht es, sobald
// alle Plätze besetzt und alle da sind (there), also gerade einen Kanal für diese Einladung offen haben: Wer nur kurz weg ist, etwa um den Link zu verschicken, behält
// seinen Platz, und niemand soll eine Partie beginnen, die der andere nicht sieht. Hachi-Hachi kann der Einladende auch schon zu zweit beginnen (start), dann
// bekommt eine Figur den dritten Platz.
//
// Einladungen liegen auch in der Datenbank und überstehen einen Neustart. Was hier gespeichert wird, steht in der Datenschutzerklärung.
import { randomInt } from "node:crypto";
import { GAMES, needed, ROUNDS } from "./spiele.mjs";

const LASTS = 864e5; // Millisekunden
const SIGNS = "23456789ABCDEFGHJKMNPQRSTUVWXYZ", LENGTH = 6; // ohne 0 und O, 1, I und L: Der Code wird auch vorgelesen und abgetippt
export const avatarIn = (avatar) => (typeof avatar === "string" && /^[\w-]{1,30}$/.test(avatar) ? avatar : "keines");

// Aus partien.mjs: tell(id, nachricht) · attached(id, code): hat einen Kanal für diese Einladung offen · playing(id): sitzt gerade an einem Tisch · banned(id) ·
// nameOf(person) · begin(spiel, leute, { rules, rounds, friends })
export function openRooms({ db, sql, now, refuse, refuseFor, tell, attached, playing, banned, nameOf, begin }) {
  db.exec("CREATE TABLE IF NOT EXISTS rooms (code TEXT PRIMARY KEY, data TEXT NOT NULL) STRICT");
  const rooms = new Map(); // code → { code, game, rules, rounds, at, people: [{ id, name, avatar }] }
  for (const { data } of sql("SELECT data FROM rooms").all()) { const room = JSON.parse(data); if (Object.hasOwn(GAMES, room.game)) rooms.set(room.code, room); }

  const save = (room) => { sql("INSERT INTO rooms (code, data) VALUES (?, ?) ON CONFLICT DO UPDATE SET data = excluded.data").run(room.code, JSON.stringify(room)); };
  const fresh = (room) => now() - room.at < LASTS;
  const find = (code) => { const room = rooms.get(String(code).toUpperCase()); return room && fresh(room) ? room : refuse(404, "roomGone"); };
  const seat = (room, id) => room.people.findIndex((x) => x.id === id);
  const seats = (room) => GAMES[room.game].seats;
  const there = (room, { id }) => attached(id, room.code) && !playing(id);

  const show = (room, id) => ({ type: "room", code: room.code, game: room.game, rules: room.rules, rounds: room.rounds, seats: seats(room), host: seat(room, id) === 0,
    people: room.people.map((x) => ({ name: nameOf(x), avatar: x.avatar, there: there(room, x), me: x.id === id })) });
  const tellAll = (room) => { for (const { id } of room.people) if (attached(id, room.code)) tell(id, show(room, id)); };
  function remove(room) {
    rooms.delete(room.code);
    sql("DELETE FROM rooms WHERE code = ?").run(room.code);
  }
  function close(room) {
    remove(room);
    for (const { id } of room.people) tell(id, { type: "room", code: room.code, gone: true });
  }
  function go(room) {
    remove(room);
    begin(room.game, room.people.filter((x) => there(room, x)).map(({ id, name, avatar }) => ({ account: id, name, avatar })), { rules: room.rules, rounds: room.rounds, friends: true });
  }
  const ready = (room) => room.people.length === seats(room) && room.people.every((x) => there(room, x));
  const look = (room) => (ready(room) ? go(room) : tellAll(room)); // jemand kam oder ging
  function stand(room, id) {
    room.people.splice(seat(room, id), 1);
    save(room);
    tellAll(room);
  }
  const allow = (id) => { if (banned(id)) refuseFor(403, "broken", "banned"); };
  // Kennt die App diese Regeln? „broken“, weil Apps vor Version 350 hier für „update“ keinen Text haben; neu geöffnet sind sie aktuell
  const fits = (room, friends) => { if ((Number(friends) || 1) < needed(room.rules)) refuse(409, friends ? "update" : "broken"); };

  return {
    create({ id }, { game, rules, rounds, avatar }) {
      if (!Object.hasOwn(GAMES, game)) refuse(400, "broken");
      allow(id);
      for (const room of rooms.values()) if (!seat(room, id)) close(room); // jeder hat nur eine offen
      let code;
      do code = Array.from({ length: LENGTH }, () => SIGNS[randomInt(SIGNS.length)]).join(""); while (rooms.has(code));
      const room = { code, game, rules: GAMES[game].rulesIn(rules), rounds: ROUNDS.includes(rounds) ? rounds : ROUNDS[0], at: now(), people: [{ id, name: "", avatar: avatarIn(avatar) }] };
      rooms.set(code, room);
      save(room);
      return { code };
    },
    // Was jemand sieht, bevor er annimmt. mine: Er sitzt schon darin
    peek(id, code, friends) {
      const room = find(code), [host, ...others] = room.people;
      fits(room, friends);
      return { code: room.code, game: room.game, rules: room.rules, rounds: room.rounds, seats: seats(room), host: { name: nameOf(host), avatar: host.avatar }, others: others.map(nameOf),
        mine: seat(room, id) >= 0, full: room.people.length >= seats(room) };
    },
    // name: nur bei Gästen
    join({ id, name = "" }, { code, avatar, friends }) {
      const room = find(code), at = seat(room, id);
      allow(id);
      fits(room, friends);
      if (at < 0 && room.people.length >= seats(room)) refuse(409, "roomFull");
      for (const other of rooms.values()) if (other !== room && seat(other, id) > 0) stand(other, id);
      while (name && room.people.some((x) => x.id !== id && nameOf(x).toLowerCase() === name.toLowerCase())) name += " 2"; // zwei, die beide „Gast“ heißen
      room.people[at < 0 ? room.people.length : at] = { id, name, avatar: avatarIn(avatar) };
      save(room);
      tellAll(room);
      return { code: room.code };
    },
    // Der Einladende zieht sie zurück, ein anderer steht nur auf
    leave({ id }, code) {
      const room = rooms.get(String(code).toUpperCase()), at = room ? seat(room, id) : -1;
      if (!at) close(room);
      else if (at > 0) stand(room, id);
      return {};
    },
    start({ id }, { code }) {
      const room = find(code);
      if (seat(room, id) || room.people.filter((x) => there(room, x)).length < 2) refuse(409, "broken");
      go(room);
      return {};
    },
    // Ein Kanal nennt eine Einladung. false: Es gibt sie nicht mehr, oder er sitzt nicht darin
    arrived(id, code) {
      const room = rooms.get(code);
      if (!room || !fresh(room) || seat(room, id) < 0) return false;
      look(room);
      return true;
    },
    changed(id) { for (const room of [...rooms.values()]) if (seat(room, id) >= 0) look(room); },
    has: (id) => [...rooms.values()].some((room) => seat(room, id) >= 0),
    // Sitzt in der eigenen Einladung schon jemand und wartet?
    waiting(id) {
      const room = [...rooms.values()].find((r) => !seat(r, id)), people = room?.people.slice(1).filter((x) => there(room, x)) || [];
      return people.length ? { code: room.code, game: room.game, people: people.map((x) => ({ name: nameOf(x), avatar: x.avatar })) } : null;
    },
    forget(id) { for (const room of [...rooms.values()]) { const at = seat(room, id); if (!at) close(room); else if (at > 0) stand(room, id); } },
    // ready: Jemand saß noch an einem anderen Tisch und ist eben fertig geworden
    tick() { for (const room of [...rooms.values()]) { if (!fresh(room)) close(room); else if (ready(room)) go(room); } },
  };
}
