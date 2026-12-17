package app.yours3d.printalarm;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The list of alarms and every rule about when one rings next. Plain Java, tested on a PC.
 *
 * An alarm nobody answers rings 5 min, is quiet 5 min, and rings again: 6 times, then it is "missed".
 * The next ring is always booked BEFORE the sound starts, so a crash cannot lose an alarm.
 */
final class AlarmBook {
    static final long RING_MS = 5 * 60_000L;
    static final long SNOOZE_MS = 5 * 60_000L;
    static final int MAX_RINGS = 6;
    static final long LATE_LIMIT_MS = 12 * 60 * 60_000L;
    static final long LATE_DELAY_MS = 3_000L;
    static final long EARLY_OK_MS = 5_000L;
    static final int MAX_ALARMS = 50;

    static final class Entry {
        final String id;
        final long at;      // the pause time from the link
        final String text;
        long next;          // when it rings next; 0 = this is the last ring
        int rings;
        Entry(String id, long at, String text, long next, int rings) {
            this.id = id; this.at = at; this.text = text; this.next = next; this.rings = rings;
        }
    }

    private final Map<String, Entry> entries = new LinkedHashMap<>();

    Entry get(String id) { return entries.get(id); }

    /** Soonest pause first. */
    List<Entry> all() {
        List<Entry> l = new ArrayList<>(entries.values());
        l.sort((a, b) -> Long.compare(a.at, b.at));
        return l;
    }

    boolean isFull(String id) { return entries.size() >= MAX_ALARMS && !entries.containsKey(id); }

    /** New alarm; the same id replaces the old one. Returns the old one or null. */
    Entry set(String id, long at, String text) {
        return entries.put(id, new Entry(id, at, text, at, 0));
    }

    Entry remove(String id) { return entries.remove(id); }

    /** The system says this alarm is due. Returns it if it really must ring now, else null. */
    Entry fired(String id, long now) {
        Entry e = entries.get(id);
        if (e == null || e.next == 0 || e.next - now > EARLY_OK_MS) return null;
        e.rings++;
        e.next = e.rings < MAX_RINGS ? now + RING_MS + SNOOZE_MS : 0;
        return e;
    }

    /** The owner pressed Snooze: he is there, so the count starts again. */
    Entry snooze(String id, long now) {
        Entry e = entries.get(id);
        if (e != null) { e.next = now + SNOOZE_MS; e.rings = 0; }
        return e;
    }

    /** 5 minutes of sound are over and nobody answered. Returns the alarm if it is now missed. */
    Entry ringEnded(String id) {
        Entry e = entries.get(id);
        return e != null && e.next == 0 ? entries.remove(id) : null;
    }

    /**
     * After a restart, an update, or opening the app. Alarms that were due while the phone was off ring
     * in 3 s; ones more than 12 h late are removed and returned as missed.
     */
    List<Entry> restore(long now, Collection<String> ringing) {
        List<Entry> missed = new ArrayList<>();
        for (Iterator<Entry> it = entries.values().iterator(); it.hasNext();) {
            Entry e = it.next();
            if (ringing.contains(e.id)) continue;
            if (e.next == 0 || now - e.next > LATE_LIMIT_MS) { missed.add(e); it.remove(); }
            else if (e.next <= now) e.next = now + LATE_DELAY_MS;
        }
        return missed;
    }

    /** One line per alarm. LinkParser.clean() keeps tabs and line breaks out of the text. */
    String save() {
        StringBuilder b = new StringBuilder();
        for (Entry e : entries.values()) {
            b.append(e.id).append('\t').append(e.at).append('\t').append(e.next).append('\t')
                    .append(e.rings).append('\t').append(e.text).append('\n');
        }
        return b.toString();
    }

    static AlarmBook load(String saved) {
        AlarmBook book = new AlarmBook();
        for (String line : saved.split("\n")) {
            String[] f = line.split("\t", 5);
            if (f.length != 5) continue;
            try {
                book.entries.put(f[0], new Entry(f[0], Long.parseLong(f[1]), f[4], Long.parseLong(f[2]), Integer.parseInt(f[3])));
            } catch (NumberFormatException e) {
                // a damaged line must not lose the other alarms
            }
        }
        return book;
    }
}
