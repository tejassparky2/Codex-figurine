package app.yours3d.printalarm;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/** Runs on the PC, no phone and no test library needed: build.py runs it before every build. */
public class Tests {
    static final long NOW = 1_797_508_800_000L; // 2026-12-17 12:00 UTC
    static final long MIN = 60_000L, HOUR = 60 * MIN;
    static int passed;

    static void ok(boolean cond, String what) {
        if (!cond) throw new AssertionError("FAILED: " + what);
        passed++;
    }

    static void eq(Object want, Object got, String what) {
        ok(want.equals(got), what + ": want <" + want + "> got <" + got + ">");
    }

    static LinkParser.Link good(String link) {
        try {
            return LinkParser.parse(link, NOW);
        } catch (LinkParser.BadLink e) {
            throw new AssertionError("FAILED: refused a good link " + link + ": " + e.getMessage());
        }
    }

    static void bad(String link, String why) {
        try {
            LinkParser.parse(link, NOW);
        } catch (LinkParser.BadLink e) {
            ok(e.getMessage().contains(why), "right reason for " + link + ": " + e.getMessage());
            return;
        }
        throw new AssertionError("FAILED: accepted a bad link: " + link);
    }

    static String set(String id, Object at, String text) { return "yours3dalarm://set?id=" + id + "&at=" + at + "&text=" + text; }

    static void links() {
        LinkParser.Link l = good(set("saint/figure/1", NOW + HOUR, "Red%20to%20Black%2C%20head%203%2C%20layer%20397"));
        eq("saint/figure/1", l.id, "id");
        eq(NOW + HOUR, l.at, "time");
        eq("Red to Black, head 3, layer 397", l.text, "text");
        ok(!l.cancel, "set");
        eq("saint/figure/1", good(set("saint%2Ffigure%2F1", NOW + 1, "a")).id, "escaped id");
        eq("Red to Black", good(set("a", NOW + 1, "Red+to+Black")).text, "URLSearchParams writes spaces as +");
        eq("a+b", good(set("a", NOW + 1, "a%2Bb")).text, "escaped plus");
        eq("a", good("YOURS3DALARM://SET/?text=a&id=a&at=" + (NOW + 1) + "&later=x#frag").text, "case, slash, order, unknown field, fragment");

        long iso = NOW + 11 * HOUR + 25 * MIN; // 2026-12-17T23:25 UTC
        eq(iso, good(set("a", "2026-12-18T04:55:00%2B05:30", "a")).at, "ISO, escaped +");
        eq(iso, good(set("a", "2026-12-18T04:55:00+05:30", "a")).at, "ISO, bare +");
        eq(iso, good(set("a", "2026-12-18T04:55+05:30", "a")).at, "ISO without seconds");
        eq(iso, good(set("a", "2026-12-17T23:25:00.000Z", "a")).at, "toISOString()");
        bad(set("a", "2026-12-17T23:25:00", "a"), "not valid"); // no zone: do not guess
        bad(set("a", (NOW + HOUR) / 1000, "a"), "not valid");   // seconds: do not guess
        bad(set("a", "-1", "a"), "not valid");
        bad(set("a", "99999999999999999999999", "a"), "not valid");
        bad(set("a", "", "a"), "no time");
        bad(set("a", NOW, "a"), "passed");
        bad(set("a", NOW - 1, "a"), "passed");
        eq(NOW + 7 * 24 * HOUR, good(set("a", NOW + 7 * 24 * HOUR, "a")).at, "exactly 7 days");
        bad(set("a", NOW + 7 * 24 * HOUR + 1, "a"), "7 days");

        bad(set("", NOW + 1, "a"), "id");
        bad(set("_test", NOW + 1, "a"), "id"); // the app's own test alarm
        bad(set("a%09b", NOW + 1, "a"), "id");
        bad(set("a%0Ab", NOW + 1, "a"), "id");
        bad(set(repeat("a", 81), NOW + 1, "a"), "id");
        eq(80, good(set(repeat("a", 80), NOW + 1, "a")).id.length(), "80 letter id");
        bad("yours3dalarm://set?at=" + (NOW + 1) + "&text=a", "id");
        bad(set("a", NOW + 1, "a") + "&id=b", "twice");
        bad(set("a", NOW + 1, ""), "no alarm text");
        bad(set("a", NOW + 1, "%20%0A%E2%80%AE"), "no alarm text");
        bad(set("a", NOW + 1, "50%"), "damaged");
        bad(set("a", NOW + 1, "%zz"), "damaged");
        bad(set("a", NOW + 1, "%FF%FE"), "damaged");

        eq("a b c", good(set("a", NOW + 1, "a%0D%0Ab%09%00c")).text, "line breaks and tabs become one space");
        eq("a b", good(set("a", NOW + 1, "a%E2%80%AEb")).text, "hidden direction character removed");
        eq("<b>x</b>", good(set("a", NOW + 1, "%3Cb%3Ex%3C/b%3E")).text, "tags stay plain letters");
        eq("\u0C0E\u0C30\u0C41\u0C2A\u0C41", good(set("a", NOW + 1, "%E0%B0%8E%E0%B0%B0%E0%B1%81%E0%B0%AA%E0%B1%81")).text, "Telugu");
        String cut = good(set("a", NOW + 1, repeat("x", 500))).text;
        ok(cut.length() == 120 && cut.endsWith("\u2026"), "long text is cut");

        bad(null, "empty"); bad("", "empty");
        bad("https://example.com/set?id=a", "not a print alarm");
        bad("yours3dalarm:set?id=a", "not a print alarm");
        bad("yours3dalarm://", "set or cancel");
        bad("yours3dalarm://open?id=a", "set or cancel");
        bad(set("a", NOW + 1, repeat("x", 3000)), "too long");
        LinkParser.Link c = good("yours3dalarm://cancel?id=saint/figure/1");
        ok(c.cancel && c.id.equals("saint/figure/1"), "cancel");
        bad("yours3dalarm://cancel", "id");
    }

    static String repeat(String s, int n) { return String.join("", Collections.nCopies(n, s)); }

    static void book() {
        AlarmBook b = new AlarmBook();
        ok(b.set("k/1", NOW + HOUR, "one") == null, "first is new");
        b.set("k/2", NOW + 30 * MIN, "two");
        eq("k/2", b.all().get(0).id, "soonest first");

        AlarmBook.Entry old = b.set("k/1", NOW + 2 * HOUR, "one moved");
        eq(NOW + HOUR, old.at, "replace returns the old time");
        eq(2, b.all().size(), "same id replaces, no second alarm");
        eq("one moved", b.get("k/1").text, "new text");
        ok(b.fired("k/1", NOW + HOUR) == null, "the old time no longer rings");
        ok(b.fired("nobody", NOW) == null, "unknown alarm is quiet");
        ok(b.fired("k/2", NOW + 30 * MIN - 6_000) == null, "never rings early");

        // nobody answers: 6 rings, 10 min apart, then missed
        long t = NOW + 30 * MIN;
        for (int i = 1; i <= 6; i++) {
            AlarmBook.Entry e = b.fired("k/2", t);
            ok(e != null, "ring " + i);
            AlarmBook.Entry missed = b.ringEnded("k/2");
            if (i < 6) {
                eq(t + 10 * MIN, e.next, "next ring booked before the sound starts");
                ok(missed == null, "not missed yet");
                t = e.next;
            } else {
                ok(missed != null && b.get("k/2") == null, "missed after ring 6");
            }
        }

        // snooze: 5 min, count starts again; stop removes
        b.set("s", NOW, "s");
        b.fired("s", NOW);
        eq(NOW + MIN + 5 * MIN, b.snooze("s", NOW + MIN).next, "snooze 5 min");
        eq(0, b.get("s").rings, "count starts again");
        ok(b.fired("s", NOW + 6 * MIN) != null, "rings after snooze");
        b.remove("s");
        ok(b.fired("s", NOW + 16 * MIN) == null && b.get("s") == null, "stopped stays stopped");
        ok(b.snooze("s", NOW) == null, "snooze of a removed alarm does nothing");

        // saved and loaded again
        b = new AlarmBook();
        b.set("a", NOW + HOUR, "Red to Black, head 3, layer 397");
        b.set("b", NOW + 5, "x");
        b.fired("b", NOW + 5);
        AlarmBook c = AlarmBook.load(b.save() + "damaged line\nq\tx\ty\tz\tw\n");
        eq(b.save(), c.save(), "save and load, damaged lines skipped");
        eq(0, AlarmBook.load("").all().size(), "empty");

        // phone was off
        b = new AlarmBook();
        b.set("future", NOW + HOUR, "f");
        b.set("late", NOW - HOUR, "l");
        b.set("old", NOW - 13 * HOUR, "o");
        b.set("now", NOW - MIN, "n");
        b.fired("now", NOW);
        long booked = b.get("now").next;
        List<AlarmBook.Entry> missed = b.restore(NOW, Arrays.asList("now"));
        eq(NOW + HOUR, b.get("future").next, "future alarm unchanged");
        eq(NOW + 3000, b.get("late").next, "late alarm rings in 3 s");
        eq(NOW - HOUR, b.get("late").at, "and still says the real pause time");
        ok(missed.size() == 1 && missed.get(0).id.equals("old") && b.get("old") == null, "13 h late: missed");
        eq(booked, b.get("now").next, "a ringing alarm is left alone");
        ok(b.fired("late", NOW + 100) != null, "a call already on its way still rings");

        b = new AlarmBook();
        for (int i = 0; i < 50; i++) b.set("n" + i, NOW + i + 1, "x");
        ok(b.isFull("new") && !b.isFull("n3"), "50 alarms, but replacing still works");
    }

    public static void main(String[] args) {
        links();
        book();
        System.out.println(passed + " checks passed");
    }
}
