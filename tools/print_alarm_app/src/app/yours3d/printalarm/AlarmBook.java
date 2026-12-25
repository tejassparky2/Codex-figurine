package app.yours3d.printalarm;

import java.util.ArrayList;
import java.util.Collection;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * The list of alarms and every rule about when one rings next. Plain Java, tested on a PC.
 *
 * Life of an alarm: set -> rings -> Stop -> "printer is waiting" -> "Printing again" -> history.
 * Later (v3.3): like Stop, but he is out and swaps when he is back; a finish then waits for Done.
 * Nobody answers: rings 5 min, quiet 5 min, 6 times, then it is missed (and the printer is waiting).
 * The next ring is always booked BEFORE the sound starts, so a crash cannot lose an alarm.
 *
 * Pauses of one print share the part of the id before the last "/": saint/figure/1, saint/figure/2.
 * When the printer waits, every later pause of that print moves by the same time.
 */
final class AlarmBook {
    static final long RING_MS = 5 * 60_000L;
    static final long SNOOZE_MS = 5 * 60_000L;
    static final int MAX_RINGS = 6;
    static final long ASK_AGAIN_MS = 2 * 60 * 60_000L; // v3.18: a pause he slept through rings again after this
    static final long LATE_LIMIT_MS = 12 * 60 * 60_000L;
    static final long LATE_DELAY_MS = 3_000L;
    static final long EARLY_OK_MS = 5_000L;
    static final long WAIT_LIMIT_MS = 24 * 60 * 60_000L;
    static final int MAX_ALARMS = 50;
    static final int MAX_HISTORY = 20;
    static final String END = "/done";    // saint/figure/done: the print is finished
    static final String TEST_ID = "_test"; // links cannot use this id

    static final class Entry {
        final String id;
        final String text;
        final Swap swap;
        long at;            // the pause time
        long next;          // when it rings next; 0 = no more rings
        long since;         // start of the countdown picture
        int rings;
        boolean waiting;    // stopped or missed: the printer stands still until he says it prints again
        boolean later;      // he pressed Later: out, swaps (or takes the print off) when he is back
        boolean heard;      // v3.20: he pressed Stop while the printer stood there: this swap never rings again
        boolean guess;      // v3.18: from the live feed, before the pause in front of it is over: the time moves with that wait

        Entry(String id, long at, String text, Swap swap, long since) {
            this.id = id; this.at = at; this.text = Swap.plain(text); this.swap = swap; this.since = since; this.next = at;
        }

        /** When it rings next: the pause time, or later after a snooze or when nobody answered. */
        long due() { return Math.max(at, next); }

        boolean ringsAgain() { return next > at; }

        /** The print is finished: nothing waits for a new spool. */
        boolean isEnd() { return id.endsWith(END); }

        String group() { return AlarmBook.group(id); }
    }

    static final class Done {
        final long at, resumed;
        final String text;
        final Swap swap;
        Done(long at, long resumed, String text, Swap swap) { this.at = at; this.resumed = resumed; this.text = text; this.swap = swap; }
        long waited() { return Math.max(0, resumed - at); }
    }

    static final long FORGOTTEN_MS = 12 * 60 * 60_000L;

    private final Map<String, Entry> entries = new LinkedHashMap<>();
    private final List<Done> history = new ArrayList<>(); // newest first

    static String group(String id) {
        int slash = id.lastIndexOf('/');
        return slash > 0 ? id.substring(0, slash) : id;
    }

    Entry get(String id) { return entries.get(id); }

    List<Done> history() { return history; }

    /** Alarms still to come, soonest first. */
    List<Entry> coming() {
        List<Entry> l = new ArrayList<>();
        for (Entry e : entries.values()) if (!e.waiting) l.add(e);
        l.sort((a, b) -> Long.compare(a.due(), b.due()));
        return l;
    }

    List<Entry> waiting() {
        List<Entry> l = new ArrayList<>();
        for (Entry e : entries.values()) if (e.waiting) l.add(e);
        l.sort((a, b) -> Long.compare(a.at, b.at));
        return l;
    }

    boolean hasRoom(Collection<Entry> more) {
        int n = entries.size();
        for (Entry e : more) if (!entries.containsKey(e.id)) n++;
        return n <= MAX_ALARMS;
    }

    /** New alarm; the same id replaces the old one. Returns the old one if it was still to come, else null. */
    Entry set(Entry e, long now) {
        // a new time for this print means that it prints again (not when it is only a guess)
        if (!e.guess) for (Entry w : waiting()) if (w.group().equals(e.group()) && w.at < e.at) close(w, now);
        Entry old = entries.put(e.id, e);
        if (old != null && old.waiting) return null;
        if (old != null) e.since = Math.min(old.since, e.since);
        return old;
    }

    /** All pauses of one print at once: its alarms that are not in the new list go away. */
    void plan(String print, List<Entry> list, long now) {
        List<String> keep = new ArrayList<>();
        for (Entry e : list) { set(e, now); keep.add(e.id); }
        entries.values().removeIf(e -> e.group().equals(print) && !e.waiting && !keep.contains(e.id));
    }

    Entry remove(String id) { return entries.remove(id); }

    /** What the feed changed: alarms to give to Android's clock, and ids to take off it. */
    static final class Change {
        final List<Entry> set = new ArrayList<>();
        final List<String> gone = new ArrayList<>();
        boolean any() { return !set.isEmpty() || !gone.isEmpty(); }
    }

    private static boolean busy(Entry e, Set<String> rang) { return e.waiting || e.later || e.rings > 0 || rang.contains(e.id); }

    /**
     * v3.6 live feed: this print's alarms as the website says now. Never touches an alarm that rang (rang: also
     * the ones he snoozed or stopped), waits or is Later. moveExisting false = he moved this print by hand: his
     * times stay, only new alarms and a "ring now" are set, nothing is removed.
     */
    Change follow(String print, List<Entry> want, Set<String> rang, boolean moveExisting, long now) {
        Change ch = new Change();
        Set<String> keep = new HashSet<>();
        for (Entry e : want) {
            keep.add(e.id);
            if (rang.contains(e.id)) continue;
            Entry old = entries.get(e.id);
            if (old != null && busy(old, rang)) continue;
            boolean ringNow = e.at <= now + FeedPlan.RING_NOW_MS + 1_000;
            if (old != null && ringNow && old.at <= e.at) continue; // already due: "ring now" must not push it on
            if (old != null && !moveExisting && !ringNow) continue;
            if (old != null && old.at == e.at && old.guess == e.guess && old.text.equals(e.text)) continue;
            set(e, now);
            ch.set.add(e);
        }
        if (moveExisting) {
            for (Iterator<Entry> it = entries.values().iterator(); it.hasNext();) {
                Entry e = it.next();
                if (e.group().equals(print) && !keep.contains(e.id) && !busy(e, rang)) { it.remove(); ch.gone.add(e.id); }
            }
        }
        return ch;
    }

    /** v3.6: the print left the feed (finished or taken off). Its quiet alarms go; the finish rings now if finishNow. */
    Change left(String print, Set<String> rang, boolean finishNow, long now) {
        Change ch = new Change();
        for (Iterator<Entry> it = entries.values().iterator(); it.hasNext();) {
            Entry e = it.next();
            if (!e.group().equals(print) || busy(e, rang)) continue;
            if (finishNow && e.isEnd()) {
                e.at = now + FeedPlan.RING_NOW_MS;
                e.next = e.at;
                ch.set.add(e);
            } else {
                it.remove();
                ch.gone.add(e.id);
            }
        }
        return ch;
    }

    /** The alarm with this id, and everything below it: "saint" also takes "saint/figure/1", not "saint2/figure/1". */
    List<Entry> cancel(String id) {
        List<Entry> gone = new ArrayList<>();
        for (Iterator<Entry> it = entries.values().iterator(); it.hasNext();) {
            Entry e = it.next();
            if (e.id.equals(id) || e.id.startsWith(id + "/")) { gone.add(e); it.remove(); }
        }
        return gone;
    }

    /** The system says this alarm is due. Returns it if it really must ring now, else null. */
    Entry fired(String id, long now) {
        Entry e = entries.get(id);
        if (e == null || e.next == 0 || e.next - now > EARLY_OK_MS) return null;
        if (e.guess && e.rings == 0) { // v3.18: the pause in front of it was never answered: that swap comes first
            Entry open = before(e);
            if (open != null) {
                if (open.heard) { // v3.20: he answered it, and with no internet nobody could say that it runs on: this one is next
                    close(open, open.at);
                    return fired(id, now);
                }
                e.next = now + ASK_AGAIN_MS;
                if (!open.waiting) return null; // it still rings, or is snoozed
                open.waiting = open.later = false;
                open.rings = 1;
                open.next = now + RING_MS + SNOOZE_MS;
                return open;
            }
        }
        if (e.rings == 0) for (Entry w : waiting()) if (w.group().equals(e.group()) && w.at < e.at) close(w, w.at); // it ran on
        e.rings++;
        e.next = e.rings < MAX_RINGS ? now + RING_MS + SNOOZE_MS : 0;
        return e;
    }

    /** The first pause of this print before e that is not over, or null. */
    private Entry before(Entry e) {
        Entry first = null;
        for (Entry x : entries.values()) {
            if (x != e && !x.isEnd() && x.group().equals(e.group()) && x.at < e.at && (first == null || x.at < first.at)) first = x;
        }
        return first;
    }

    /** v3.18: does a pause before this one still wait for him? Then its own time cannot be right yet. */
    boolean blocked(Entry e) { return e.guess && before(e) != null; }

    /** The owner pressed Snooze: he is there, so the count starts again. */
    Entry snooze(String id, long now) {
        Entry e = entries.get(id);
        if (e != null) { e.next = now + SNOOZE_MS; e.rings = 0; }
        return e;
    }

    /** The owner pressed Stop: quiet, but the printer waits for the new spool. */
    void stop(String id) {
        Entry e = entries.get(id);
        if (e == null) return;
        if (id.equals(TEST_ID)) { entries.remove(id); return; }
        e.next = 0;
        if (e.isEnd()) close(e, e.at);
        else e.waiting = true;
    }

    /** v3.20: Stop while the printer stands at the pause: quiet for good. The feed closes it when the printer runs on. */
    void heard(String id) {
        stop(id);
        Entry e = entries.get(id);
        if (e != null) e.heard = true;
    }

    /**
     * The owner pressed Stop on the ring: he has swapped and the print runs again (owner 2026-12-18: "when I
     * press stop it means 2 things it's swapped and print resumed"). Later pauses move by the time since the
     * pause. A finish just goes to Done. Returns the time it waited.
     */
    long swapped(String id, long now) {
        Entry e = entries.get(id);
        if (e == null) return 0;
        stop(id);
        return e.isEnd() || id.equals(TEST_ID) ? 0 : resumed(id, now);
    }

    /** The owner pressed Later: quiet, he is out. The printer waits; a finish waits too, for Done. */
    void later(String id) {
        Entry e = entries.get(id);
        if (e == null) return;
        if (id.equals(TEST_ID)) { entries.remove(id); return; }
        e.next = 0;
        e.waiting = true;
        e.later = true;
    }

    /** 5 minutes of sound are over and nobody answered. Returns the alarm if it is now missed. */
    Entry ringEnded(String id) {
        Entry e = entries.get(id);
        if (e == null || e.next != 0) return null;
        stop(id);
        return e;
    }

    /** The printer runs again: later pauses of this print come later by the time it waited. Returns that time. */
    long resumed(String id, long now) {
        Entry e = entries.get(id);
        if (e == null || !e.waiting) return 0;
        long waited = Math.max(0, now - e.at);
        for (Entry later : entries.values()) {
            if (later != e && !later.waiting && later.group().equals(e.group()) && later.at > e.at) move(later, waited);
        }
        close(e, now);
        return waited;
    }

    /**
     * v3.19: the printer itself says it prints again after this pause (he swapped and never touched the phone, or his
     * Stop came too early): whatever is left of its alarm is over, also the ring that would come back in 3 or 10 minutes. Later pauses stay: the website has their new times already.
     */
    boolean ranOn(String id, long at) {
        Entry e = entries.get(id);
        if (e == null || e.isEnd()) return false;
        close(e, Math.max(e.at, at));
        return true;
    }

    /** Is there a later pause that resumed() would move? */
    boolean hasLater(Entry e) {
        for (Entry l : entries.values()) if (!l.waiting && l != e && l.group().equals(e.group()) && l.at > e.at) return true;
        return false;
    }

    /** He forgot "Printing again": after 12 h the card goes to the history, without a waiting time. */
    void tidy(long now) {
        for (Entry w : waiting()) if (now - w.at > FORGOTTEN_MS) close(w, w.at);
    }

    private void close(Entry e, long now) {
        entries.remove(e.id);
        past(e, now);
    }

    private void past(Entry e, long now) {
        history.add(0, new Done(e.at, now, e.text, e.swap));
        while (history.size() > MAX_HISTORY) history.remove(history.size() - 1);
    }

    /** Moves this pause and the later ones of the same print. False (nothing moved) if it would be in the past. */
    boolean shift(String id, long by, long now) {
        Entry e = entries.get(id);
        if (e == null || e.waiting || e.at + by <= now) return false;
        long from = e.at;
        for (Entry x : entries.values()) if (!x.waiting && x.group().equals(e.group()) && x.at >= from) move(x, by);
        return true;
    }

    /** He changed this alarm by hand. A new time also moves the later pauses of that print, like shift(). */
    boolean edit(String id, long at, String text, Swap swap, long now) {
        Entry e = entries.get(id);
        if (e == null || e.waiting || (at != e.at && !shift(id, at - e.at, now))) return false;
        Entry n = new Entry(id, at, text, swap, Math.min(e.since, now));
        n.next = e.next;
        n.rings = e.rings;
        entries.put(id, n); // keeps its place
        return true;
    }

    private static void move(Entry e, long by) {
        e.at += by;
        e.next = e.at;
        e.rings = 0;
    }

    /**
     * After a restart, an update, or opening the app. Alarms that were due while the phone was off ring
     * in 3 s; ones more than 12 h late only become "waiting" and are returned as missed.
     */
    List<Entry> restore(long now, Collection<String> ringing) {
        List<Entry> missed = new ArrayList<>();
        for (Iterator<Entry> it = entries.values().iterator(); it.hasNext();) {
            Entry e = it.next();
            if (ringing.contains(e.id)) continue;
            if (e.waiting) {
                if (now - e.at > WAIT_LIMIT_MS) it.remove(); // forgotten: do not show it for ever
            } else if (e.next == 0 || now - e.next > LATE_LIMIT_MS) {
                missed.add(e);
                if (e.id.equals(TEST_ID)) it.remove();
                else if (e.isEnd()) { it.remove(); past(e, e.at); }
                else { e.next = 0; e.waiting = true; }
            } else if (e.next <= now) {
                e.next = now + LATE_DELAY_MS;
            }
        }
        return missed;
    }

    /** One line per alarm. LinkParser.clean() keeps tabs and line breaks out of every text. */
    String save() {
        StringBuilder b = new StringBuilder();
        for (Entry e : entries.values()) {
            line(b, "A", e.id, e.at, e.next, e.rings, e.waiting ? 1 : 0, e.since, e.text, e.swap, e.later ? 1 : 0, e.guess ? 1 : 0, e.heard ? 1 : 0);
        }
        for (Done d : history) line(b, "H", d.at, d.resumed, d.text, d.swap);
        return b.toString();
    }

    private static void line(StringBuilder b, Object... fields) {
        for (int i = 0; i < fields.length; i++) {
            if (i > 0) b.append('\t');
            if (fields[i] instanceof Swap) {
                Swap s = (Swap) fields[i];
                b.append(s.job).append('\t').append(s.from).append('\t').append(s.fromColour).append('\t').append(s.to).append('\t')
                        .append(s.toColour).append('\t').append(s.layer);
            } else {
                b.append(fields[i]);
            }
        }
        b.append('\n');
    }

    static AlarmBook load(String saved) {
        AlarmBook book = new AlarmBook();
        for (String line : saved.split("\n")) {
            String[] f = line.split("\t", -1);
            try {
                if (f.length >= 14 && f.length <= 17 && f[0].equals("A")) { // 15: v3.3 and later, with "later"; 16: v3.18, with "guess"; 17: v3.20, with "heard"
                    Entry e = new Entry(f[1], Long.parseLong(f[2]), f[7], swap(f, 8), Long.parseLong(f[6]));
                    e.next = Long.parseLong(f[3]);
                    e.rings = Integer.parseInt(f[4]);
                    e.waiting = f[5].equals("1");
                    e.later = f.length >= 15 && f[14].equals("1");
                    e.guess = f.length >= 16 && f[15].equals("1");
                    e.heard = f.length == 17 && f[16].equals("1");
                    book.entries.put(e.id, e);
                } else if (f.length == 10 && f[0].equals("H")) {
                    book.history.add(new Done(Long.parseLong(f[1]), Long.parseLong(f[2]), f[3], swap(f, 4)));
                } else if (f.length == 5) { // saved by version 1.0
                    Entry e = new Entry(f[0], Long.parseLong(f[1]), f[4], Swap.fromText(f[4]), Long.parseLong(f[1]) - 60 * 60_000L);
                    e.next = Long.parseLong(f[2]);
                    e.rings = Integer.parseInt(f[3]);
                    book.entries.put(e.id, e);
                }
            } catch (NumberFormatException e) {
                // a damaged line must not lose the other alarms
            }
        }
        return book;
    }

    private static Swap swap(String[] f, int i) {
        return new Swap(f[i], f[i + 1], Integer.parseInt(f[i + 2]), f[i + 3], Integer.parseInt(f[i + 4]), Integer.parseInt(f[i + 5]));
    }
}
