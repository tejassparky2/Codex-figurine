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

    static LinkParser.Link goodAt(String link, long now) {
        try {
            return LinkParser.parse(link, now);
        } catch (LinkParser.BadLink e) {
            throw new AssertionError("FAILED: refused a good link " + link + ": " + e.getMessage());
        }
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

    static AlarmBook.Entry one(String link) { return good(link).alarms.get(0); }

    static AlarmBook.Entry alarm(String id, long at, String text) {
        return new AlarmBook.Entry(id, at, text, Swap.fromText(text), NOW);
    }

    static void links() {
        AlarmBook.Entry l = one(set("saint/figure/1", NOW + HOUR, "Red%20to%20Black%2C%20head%203%2C%20layer%20397"));
        eq("saint/figure/1", l.id, "id");
        eq(NOW + HOUR, l.at, "time");
        eq("Red to Black, layer 397", l.text, "text, without the toolhead");
        ok(good(set("a", NOW + 1, "a")).kind == LinkParser.Kind.SET, "set");
        eq("saint/figure/1", one(set("saint%2Ffigure%2F1", NOW + 1, "a")).id, "escaped id");
        eq("Red to Black", one(set("a", NOW + 1, "Red+to+Black")).text, "URLSearchParams writes spaces as +");
        eq("a+b", one(set("a", NOW + 1, "a%2Bb")).text, "escaped plus");
        eq("a", one("YOURS3DALARM://SET/?text=a&id=a&at=" + (NOW + 1) + "&later=x#frag").text, "case, slash, order, unknown field, fragment");

        long iso = NOW + 11 * HOUR + 25 * MIN; // 2026-12-17T23:25 UTC
        eq(iso, one(set("a", "2026-12-18T04:55:00%2B05:30", "a")).at, "ISO, escaped +");
        eq(iso, one(set("a", "2026-12-18T04:55:00+05:30", "a")).at, "ISO, bare +");
        eq(iso, one(set("a", "2026-12-18T04:55+05:30", "a")).at, "ISO without seconds");
        eq(iso, one(set("a", "2026-12-17T23:25:00.000Z", "a")).at, "toISOString()");
        bad(set("a", "2026-12-17T23:25:00", "a"), "not valid"); // no zone: do not guess
        bad(set("a", (NOW + HOUR) / 1000, "a"), "not valid");   // seconds: do not guess
        bad(set("a", "-1", "a"), "not valid");
        bad(set("a", "99999999999999999999999", "a"), "not valid");
        bad(set("a", "", "a"), "no time");
        bad(set("a", NOW, "a"), "passed");
        bad(set("a", NOW - 1, "a"), "passed");
        eq(NOW + 7 * 24 * HOUR, one(set("a", NOW + 7 * 24 * HOUR, "a")).at, "exactly 7 days");
        bad(set("a", NOW + 7 * 24 * HOUR + 1, "a"), "7 days");

        bad(set("", NOW + 1, "a"), "id");
        bad(set("_test", NOW + 1, "a"), "id"); // the app's own test alarm
        bad(set("a%09b", NOW + 1, "a"), "id");
        bad(set("a%0Ab", NOW + 1, "a"), "id");
        bad(set(repeat("a", 81), NOW + 1, "a"), "id");
        eq(80, one(set(repeat("a", 80), NOW + 1, "a")).id.length(), "80 letter id");
        bad("yours3dalarm://set?at=" + (NOW + 1) + "&text=a", "id");
        bad(set("a", NOW + 1, "a") + "&id=b", "twice");
        bad(set("a", NOW + 1, ""), "no alarm text");
        bad(set("a", NOW + 1, "%20%0A%E2%80%AE"), "no alarm text");
        bad(set("a", NOW + 1, "50%"), "damaged");
        bad(set("a", NOW + 1, "%zz"), "damaged");
        bad(set("a", NOW + 1, "%FF%FE"), "damaged");

        eq("a b c", one(set("a", NOW + 1, "a%0D%0Ab%09%00c")).text, "line breaks and tabs become one space");
        eq("a b", one(set("a", NOW + 1, "a%E2%80%AEb")).text, "hidden direction character removed");
        eq("<b>x</b>", one(set("a", NOW + 1, "%3Cb%3Ex%3C/b%3E")).text, "tags stay plain letters");
        eq("\u0C0E\u0C30\u0C41\u0C2A\u0C41", one(set("a", NOW + 1, "%E0%B0%8E%E0%B0%B0%E0%B1%81%E0%B0%AA%E0%B1%81")).text, "Telugu");
        String cut = one(set("a", NOW + 1, repeat("x", 500))).text;
        ok(cut.length() == 120 && cut.endsWith("\u2026"), "long text is cut");

        bad(null, "empty"); bad("", "empty");
        bad("https://example.com/set?id=a", "not a print alarm");
        bad("yours3dalarm:set?id=a", "not a print alarm");
        bad("yours3dalarm://", "set, plan or cancel");
        bad("yours3dalarm://open?id=a", "set, plan or cancel");
        bad(set("a", NOW + 1, repeat("x", 3000)), "too long");
        LinkParser.Link c = good("yours3dalarm://cancel?id=saint/figure/1");
        ok(c.kind == LinkParser.Kind.CANCEL && c.id.equals("saint/figure/1") && c.alarms.isEmpty(), "cancel");
        bad("yours3dalarm://cancel", "id");
    }

    static String repeat(String s, int n) { return String.join("", Collections.nCopies(n, s)); }

    static void book() {
        AlarmBook b = new AlarmBook();
        ok(b.set(alarm("k/1", NOW + HOUR, "one"), NOW) == null, "first is new");
        b.set(alarm("k/2", NOW + 30 * MIN, "two"), NOW);
        eq("k/2", b.coming().get(0).id, "soonest first");

        AlarmBook.Entry old = b.set(alarm("k/1", NOW + 2 * HOUR, "one moved"), NOW);
        eq(NOW + HOUR, old.at, "replace returns the old time");
        eq(2, b.coming().size(), "same id replaces, no second alarm");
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
                ok(missed != null && b.get("k/2").waiting && b.fired("k/2", t + HOUR) == null, "missed after ring 6, printer waiting");
            }
        }

        // snooze: 5 min, count starts again; stop removes
        b.set(alarm("s", NOW, "s"), NOW);
        b.fired("s", NOW);
        eq(NOW + MIN + 5 * MIN, b.snooze("s", NOW + MIN).next, "snooze 5 min");
        eq(0, b.get("s").rings, "count starts again");
        b.set(alarm("soon", NOW + 2 * MIN, "x"), NOW);
        eq("soon", b.coming().get(0).id, "a snoozed alarm is sorted by its next ring");
        b.remove("soon");
        ok(b.fired("s", NOW + 6 * MIN) != null, "rings after snooze");
        b.remove("s");
        ok(b.fired("s", NOW + 16 * MIN) == null && b.get("s") == null, "stopped stays stopped");
        ok(b.snooze("s", NOW) == null, "snooze of a removed alarm does nothing");

        // saved and loaded again
        b = new AlarmBook();
        b.set(alarm("a", NOW + HOUR, "Red to Black, head 3, layer 397"), NOW);
        b.set(alarm("b", NOW + 5, "x"), NOW);
        b.fired("b", NOW + 5);
        AlarmBook c = AlarmBook.load(b.save() + "damaged line\nq\tx\ty\tz\tw\n");
        eq(b.save(), c.save(), "save and load, damaged lines skipped");
        eq(0, AlarmBook.load("").coming().size(), "empty");

        // phone was off
        b = new AlarmBook();
        b.set(alarm("future", NOW + HOUR, "f"), NOW);
        b.set(alarm("late", NOW - HOUR, "l"), NOW);
        b.set(alarm("old", NOW - 13 * HOUR, "o"), NOW);
        b.set(alarm("now", NOW - MIN, "n"), NOW);
        b.fired("now", NOW);
        long booked = b.get("now").next;
        List<AlarmBook.Entry> missed = b.restore(NOW, Arrays.asList("now"));
        eq(NOW + HOUR, b.get("future").next, "future alarm unchanged");
        eq(NOW + 3000, b.get("late").next, "late alarm rings in 3 s");
        eq(NOW - HOUR, b.get("late").at, "and still says the real pause time");
        ok(missed.size() == 1 && missed.get(0).id.equals("old") && b.get("old").waiting, "13 h late: missed, not ringing");
        eq(booked, b.get("now").next, "a ringing alarm is left alone");
        ok(b.fired("late", NOW + 100) != null, "a call already on its way still rings");

        b = new AlarmBook();
        for (int i = 0; i < 50; i++) b.set(alarm("n" + i, NOW + i + 1, "x"), NOW);
        ok(!b.hasRoom(Arrays.asList(alarm("new", NOW + 1, "x"))) && b.hasRoom(Arrays.asList(alarm("n3", NOW + 1, "x"))),
                "50 alarms, but replacing still works");
    }

    static void colours() {
        Swap s = one(set("a", NOW + 1, "Saint%3A+Red+to+Black%2C+head+3%2C+layer+397+of+479")).swap;
        ok(s.hasColours() && s.job.equals("Saint") && s.from.equals("Red") && s.to.equals("Black"), "colours read from the text");
        ok(s.layer == 397 && s.fromColour == 0xBB1D11, "layer, colour");
        eq("Layer 397", s.place(), "place");
        eq("Saint: Red to Black, layer 397", s.text(), "text again");
        eq("Take out Red. Put in Black.", s.spoken(), "voice");
        eq("Red to Black, layer 397", Swap.plain("Toolhead 3: Red to Black, layer 397/479"), "toolhead in front, total with a slash");
        eq("Headband: White to Black", Swap.plain("Headband: White to Black"), "other words stay");
        ok(Swap.fromText("Red To Black L : 396").hasColours() && Swap.fromText("Red To Black L : 396").layer == 396, "his own label");
        ok(Swap.fromText("Rust Copper to Pure White, head 2, layer 250").toColour == 0xFFFFFF, "two-word names");
        ok(Swap.fromText("Yellow to White").toColour == 0xFFFFFF, "short name");
        ok(!Swap.fromText("Go to bed").hasColours() && !Swap.fromText("Red").hasColours() && !Swap.fromText("").hasColours(), "no colours invented");
        eq(-1, Swap.colour("bored"), "'red' inside a word is not red");
        ok(Swap.isLight(0xFFFFFF) && Swap.isLight(0xFFCC33) && !Swap.isLight(0x0E0E10) && !Swap.isLight(0xBB1D11), "letter colour");

        String at = "yours3dalarm://set?id=a/1&at=" + (NOW + HOUR);
        AlarmBook.Entry e = one(at + "&from=Teal%23008080&to=Black&head=4&layer=520&layers=990&job=Kick+girl&start=" + (NOW - HOUR));
        ok(e.swap.fromColour == 0x008080 && e.swap.toColour == 0x0E0E10 && e.since == NOW - HOUR, "from, to, start");
        eq("Kick girl: Teal to Black, layer 520", e.text, "text made from the fields");
        eq(Swap.UNKNOWN_COLOUR, one(at + "&from=Teal&to=Black").swap.fromColour, "unknown colour is grey");
        eq(NOW, one(at + "&text=a&start=" + (NOW + HOUR)).since, "start in the future is ignored");
        bad(at + "&from=Red", "both colours");
        bad(at + "&from=Red%23GG0000&to=Black", "colour");
        bad(at + "&from=Red&to=Black&layer=-1", "number");
    }

    static void plans() {
        String link = "yours3dalarm://plan?id=krishna/figure&job=Krishna&layers=812&p1=" + (NOW - 1) + "%7CRed%7CBlack%7C378&p2="
                + (NOW + HOUR) + "%7CYellow%23FFCC33%7CGreen%7C485&p3=" + (NOW + 3 * HOUR) + "%7CRed%7CBlack";
        LinkParser.Link l = good(link);
        ok(l.kind == LinkParser.Kind.PLAN && l.alarms.size() == 2, "the past pause is skipped");
        eq("krishna/figure/2", l.alarms.get(0).id, "ids keep their number");
        eq("Krishna: Yellow to Green, layer 485", l.alarms.get(0).text, "plan text");
        String p = "yours3dalarm://plan?id=k&p1=";
        bad("yours3dalarm://plan?id=k", "no pauses");
        bad(p + (NOW - 1) + "%7CRed%7CBlack", "already passed");
        bad(p + (NOW + 1) + "%7CRed", "Pause 1");
        bad(p + (NOW + 1) + "%7CRed%7C", "both colours");
        bad(p + (NOW + 8 * 24 * HOUR) + "%7CRed%7CBlack", "7 days");

        AlarmBook b = new AlarmBook();
        b.set(alarm("krishna/figure/5", NOW + 9 * HOUR, "x"), NOW);
        b.set(alarm("saint/figure/1", NOW + 9 * HOUR, "x"), NOW);
        b.plan(l.id, l.alarms, NOW);
        ok(b.get("krishna/figure/5") == null && b.get("saint/figure/1") != null && b.coming().size() == 3, "plan replaces only its own print");
        eq(2, b.cancel("krishna/figure").size(), "cancel a whole print");
        eq(1, b.coming().size(), "the other print stays");
        eq(1, b.cancel("saint/figure/1").size(), "cancel one");
        b.set(alarm("try/one/1", NOW + HOUR, "x"), NOW);
        b.set(alarm("try/all/1", NOW + HOUR, "x"), NOW);
        b.set(alarm("try2/all/1", NOW + HOUR, "x"), NOW);
        AlarmBook w = new AlarmBook();
        w.set(alarm("p/1", NOW + HOUR, "x"), NOW);
        w.set(alarm("p/2", NOW + 3 * HOUR, "y"), NOW);
        w.fired("p/1", NOW + HOUR);
        w.stop("p/1");
        w.tidy(NOW + 2 * HOUR);
        eq(1, w.waiting().size(), "still waiting after an hour");
        w.fired("p/2", NOW + 3 * HOUR);
        ok(w.waiting().isEmpty() && w.history().get(0).waited() == 0, "the next pause closes a forgotten card");
        w.stop("p/2");
        w.tidy(NOW + 16 * HOUR);
        ok(w.waiting().isEmpty() && w.history().size() == 2, "a forgotten card closes after 12 h");
        eq(2, b.cancel("try").size(), "cancel all pieces of a print, not a similar name");
        eq(1, b.cancel("try2/all").size(), "the similar name is still there");
    }

    static void printerWaits() {
        AlarmBook b = new AlarmBook();
        b.set(alarm("k/f/1", NOW, "Red to Black"), NOW - 1);
        b.set(alarm("k/f/2", NOW + 2 * HOUR, "b"), NOW - 1);
        b.set(alarm("k/f/3", NOW + 5 * HOUR, "c"), NOW - 1);
        b.set(alarm("other/1", NOW + 2 * HOUR, "d"), NOW - 1);
        b.fired("k/f/1", NOW);
        b.stop("k/f/1");
        ok(b.get("k/f/1").waiting && b.waiting().size() == 1 && b.coming().size() == 3, "after Stop the printer waits");
        ok(b.fired("k/f/1", NOW + 10 * MIN) == null, "and it is quiet");
        ok(b.hasLater(b.get("k/f/1")), "later pauses exist");
        eq(12 * MIN, b.resumed("k/f/1", NOW + 12 * MIN), "waited 12 min");
        eq(NOW + 2 * HOUR + 12 * MIN, b.get("k/f/2").next, "pause 2 moved by the wait");
        eq(NOW + 5 * HOUR + 12 * MIN, b.get("k/f/3").at, "pause 3 too");
        eq(NOW + 2 * HOUR, b.get("other/1").at, "the other print did not move");
        ok(b.history().size() == 1 && b.history().get(0).waited() == 12 * MIN, "history");
        eq(0L, b.resumed("k/f/1", NOW + 13 * MIN), "a second tap does nothing");

        ok(b.shift("k/f/2", 5 * MIN, NOW), "5 min later");
        eq(NOW + 2 * HOUR + 17 * MIN, b.get("k/f/2").at, "this one");
        eq(NOW + 5 * HOUR + 17 * MIN, b.get("k/f/3").at, "and the later one");
        ok(b.shift("k/f/3", -5 * MIN, NOW) && b.get("k/f/2").at == NOW + 2 * HOUR + 17 * MIN, "earlier ones stay");
        ok(!b.shift("k/f/2", -10 * HOUR, NOW) && b.get("k/f/2").at == NOW + 2 * HOUR + 17 * MIN, "never into the past");

        b.stop("k/f/2");
        b.set(alarm("k/f/3", NOW + 6 * HOUR, "c"), NOW + 3 * HOUR);
        ok(b.waiting().isEmpty() && b.get("k/f/3").at == NOW + 6 * HOUR && b.history().size() == 2, "a new time from the page ends the wait");
        String saved = b.save();
        eq(saved, AlarmBook.load(saved).save(), "waiting and history are saved");

        b.set(alarm("_test", NOW, "t"), NOW);
        b.stop("_test");
        ok(b.get("_test") == null, "a test leaves nothing behind");
        b.stop("k/f/3");
        b.restore(NOW + 31 * HOUR, Collections.emptyList());
        ok(b.get("k/f/3") == null, "a forgotten wait goes away after a day");
        AlarmBook v1 = AlarmBook.load("saint/1\t" + (NOW + HOUR) + "\t" + (NOW + HOUR) + "\t0\tRed to Black, head 3\n");
        ok(v1.coming().size() == 1 && v1.get("saint/1").text.equals("Red to Black"), "alarms of version 1.0 are kept");
        for (int i = 0; i < 30; i++) { b.set(alarm("h" + i, NOW, "x"), NOW); b.stop("h" + i); b.resumed("h" + i, NOW); }
        eq(20, b.history().size(), "history stays short");
    }

    static void edits() {
        AlarmBook b = new AlarmBook();
        b.set(alarm("s/1", NOW + HOUR, "Saint: Red to Black, layer 397"), NOW);
        b.set(alarm("s/2", NOW + 3 * HOUR, "Saint: Black to White"), NOW);
        b.set(alarm("k/1", NOW + 4 * HOUR, "Krishna: Yellow to Black"), NOW);
        Swap s = new Swap("Saint", "Pink", 1, "Black", 2, 400);
        ok(b.edit("s/1", NOW + 2 * HOUR, s.text(), s, NOW), "edit time, colour and layer");
        AlarmBook.Entry e = AlarmBook.load(b.save()).get("s/1");
        ok(e.at == NOW + 2 * HOUR && e.next == e.at && e.swap.from.equals("Pink") && e.swap.layer == 400 && e.text.equals("Saint: Pink to Black, layer 400"), "all of it is saved");
        ok(b.get("s/2").at == NOW + 4 * HOUR && b.get("k/1").at == NOW + 4 * HOUR, "later pauses of this print move, other prints stay");
        ok(!b.edit("s/1", NOW - 1, s.text(), s, NOW) && b.get("s/1").at == NOW + 2 * HOUR, "not into the past");
        ok(!b.edit("gone", NOW + HOUR, "x", s, NOW), "a deleted alarm stays deleted");
        b.fired("s/1", NOW + 2 * HOUR); b.snooze("s/1", NOW + 2 * HOUR);
        ok(b.edit("s/1", NOW + 2 * HOUR, s.text(), s, NOW + 2 * HOUR + 1) && b.get("s/1").next == NOW + 2 * HOUR + AlarmBook.SNOOZE_MS, "a new name does not end a snooze");
        b.stop("s/1");
        ok(!b.edit("s/1", NOW + 9 * HOUR, s.text(), s, NOW + 2 * HOUR), "not while the printer waits");
    }

    static void finish() {
        String p = "yours3dalarm://plan?id=saint/saint&job=Saint", p1 = "&p1=" + (NOW + HOUR) + "%7CRed%7CBlack%7C397";
        LinkParser.Link l = good(p + p1 + "&end=" + (NOW + 5 * HOUR) + "%7CSaint+finished.+Next+on+U1:+Red+to+Black");
        AlarmBook.Entry e = l.alarms.get(1);
        eq("saint/saint/done", e.id, "finish alarm of the plan");
        eq("Saint finished. Next on U1: Red to Black", e.text, "its text");
        ok(e.isEnd() && !e.swap.hasColours() && e.swap.strand() == Swap.colour("Black") && e.swap.job.equals("Saint"), "no swap, but the filament that is loaded");
        eq("Saint finished", good(p + "&end=" + (NOW + HOUR)).alarms.get(0).text, "without text");
        eq(1, good(p + "&p1=" + (NOW - 1) + "%7CRed%7CBlack&end=" + (NOW + HOUR) + "%7Cx").alarms.size(), "pauses over, finish still to come");
        eq(1, good(p + p1 + "&end=" + (NOW - 1) + "%7Cx").alarms.size(), "a finish that is over is skipped");
        bad(p + "&end=" + (NOW - 1) + "%7Cx", "already passed");
        bad(p + p1 + "&end=soon%7Cx", "time");
        bad(p + p1 + "&end=" + (NOW + 8 * 24 * HOUR) + "%7Cx", "7 days");
        e = one("yours3dalarm://set?id=saint/saint/done&at=" + (NOW + HOUR) + "&text=Saint+finished.+Next:+Red+to+Black");
        ok(e.isEnd() && !e.swap.hasColours(), "set link: never read as a swap");

        AlarmBook b = new AlarmBook();
        b.plan(l.id, l.alarms, NOW);
        b.fired("saint/saint/1", NOW + HOUR); b.stop("saint/saint/1");
        b.resumed("saint/saint/1", NOW + HOUR + 20 * MIN);
        eq(NOW + 5 * HOUR + 20 * MIN, b.get("saint/saint/done").at, "Printing again moves the finish too");
        b = AlarmBook.load(b.save());
        long at = b.get("saint/saint/done").at;
        b.fired("saint/saint/done", at); b.stop("saint/saint/done");
        ok(b.waiting().isEmpty() && b.coming().isEmpty() && b.history().get(0).waited() == 0, "after Stop it is done, nothing waits");
        b.plan(l.id, l.alarms, NOW);
        b.plan(l.id, good(p + p1).alarms, NOW);
        ok(b.get("saint/saint/done") == null, "a new plan without a finish removes it");
        b.plan(l.id, good(p + p1 + "&end=" + (NOW + 5 * HOUR)).alarms, NOW); // fresh: the book above changed the old ones
        eq(2, b.restore(NOW + 30 * HOUR, Collections.emptyList()).size(), "phone off for a day: both missed");
        ok(b.waiting().size() == 1 && b.get("saint/saint/done") == null, "only the pause waits");
    }

    /** v3.3: Later, and his taps going back to the website. */
    static void reports() {
        String key = "abcdefghij0123456789abcdefghij0123456789";
        String p = "yours3dalarm://plan?id=saint/saint&job=Saint&p1=" + (NOW + HOUR) + "%7CRed%7CBlack%7C397";
        LinkParser.Link l = good(p + "&site=yours3dindia.com&key=" + key);
        ok(l.report != null && l.report.site.equals("yours3dindia.com") && l.report.key.equals(key), "plan link with site and key");
        eq("saint/saint", l.print(), "its print");
        eq("https://yours3dindia.com/api/print-alarm", Report.url(l.report), "where it goes");
        ok(good(p).report == null, "old links: nothing is sent");
        ok(good(p + "&site=evil.example&key=" + key).report == null, "only the shop's own sites");
        ok(good(p + "&site=yours3dindia.com&key=short").report == null, "a key that is too short");
        ok(good(p + "&site=yours3dindia.com.evil.example&key=" + key).report == null, "no look-alike site");
        ok(good(p + "&site=yours3dindia.com%2Fx%3F&key=" + key).report == null, "no path in the site");
        LinkParser.Link f = good("yours3dalarm://set?id=saint/saint/done&at=" + (NOW + HOUR) + "&text=Saint+finished&site=sparky3dcraft.tech&key=" + key);
        ok(f.report != null && f.print().equals("saint/saint"), "a finish link reports for its print");

        eq("stop", Report.event(false, false, false), "Stop on a pause");
        eq("later", Report.event(true, false, false), "Later on a pause");
        eq("again", Report.event(false, true, false), "Printing again");
        eq("stop", Report.event(false, false, true), "Stop on a finish: he takes it off");
        eq("later", Report.event(true, false, true), "Later on a finish");
        eq("done", Report.event(false, true, true), "Done on a finish");
        ok(Report.finished(200) && Report.finished(403) && Report.finished(404) && Report.finished(409), "sent, or refused for good");
        ok(!Report.finished(-1) && !Report.finished(429) && !Report.finished(500) && !Report.finished(502) && !Report.finished(408), "tried again");

        Report.Item i = new Report.Item("saint/saint/1", "stop", NOW);
        eq("{\"id\":\"saint/saint/1\",\"event\":\"stop\",\"at\":" + NOW + ",\"key\":\"" + key + "\"}", i.json(key), "the body");
        List<Report.Item> items = Arrays.asList(i, new Report.Item("saint/saint/1", "again", NOW + MIN), new Report.Item("x/y/2", "later", NOW - 4 * 24 * HOUR));
        List<Report.Item> back = Report.loadItems(Report.saveItems(items) + "bad\tline\n", NOW + MIN);
        ok(back.size() == 2 && back.get(0).equals(i) && back.get(1).event.equals("again"), "saved in order; a 4-day-old tap and damaged lines are dropped");
        java.util.Map<String, Report.Target> t = new java.util.LinkedHashMap<>();
        for (int n = 0; n < 35; n++) Report.remember(t, "print" + n, l.report);
        Report.remember(t, "print5", f.report);
        java.util.Map<String, Report.Target> tb = Report.loadTargets(Report.saveTargets(t));
        ok(tb.size() == 30 && tb.get("print4") == null && tb.get("print5").site.equals("sparky3dcraft.tech"), "30 prints kept, the newest link wins");

        AlarmBook b = new AlarmBook();
        b.plan(l.id, good(p + "&end=" + (NOW + 5 * HOUR)).alarms, NOW);
        b.fired("saint/saint/1", NOW + HOUR);
        b.later("saint/saint/1");
        AlarmBook.Entry e = b.get("saint/saint/1");
        ok(e.waiting && e.later && b.fired("saint/saint/1", NOW + HOUR + 10 * MIN) == null, "Later: quiet, the printer waits");
        b = AlarmBook.load(b.save());
        ok(b.get("saint/saint/1").later, "Later is saved");
        eq(2 * HOUR, b.resumed("saint/saint/1", NOW + 3 * HOUR), "Printing again when he is back");
        eq(NOW + 7 * HOUR, b.get("saint/saint/done").at, "the finish moves by the wait");
        b.fired("saint/saint/done", NOW + 7 * HOUR);
        b.later("saint/saint/done");
        ok(b.waiting().size() == 1 && b.get("saint/saint/done").later, "Later on a finish: it waits for Done");
        b.resumed("saint/saint/done", NOW + 9 * HOUR);
        ok(b.waiting().isEmpty() && b.coming().isEmpty(), "Done closes it");
        b.set(alarm("_test", NOW, "t"), NOW);
        b.later("_test");
        ok(b.get("_test") == null, "a test leaves nothing behind");
        // Stop = swapped and printing again (owner 2026-12-18): nothing waits, later pauses move.
        AlarmBook g = new AlarmBook();
        g.plan(l.id, good(p + "&p2=" + (NOW + 3 * HOUR) + "%7CBlack%7CWhite&end=" + (NOW + 5 * HOUR)).alarms, NOW);
        g.fired("saint/saint/1", NOW + HOUR);
        eq(4 * MIN, g.swapped("saint/saint/1", NOW + HOUR + 4 * MIN), "Stop after 4 min");
        ok(g.waiting().isEmpty() && g.get("saint/saint/1") == null, "Stop: nothing waits");
        ok(g.get("saint/saint/2").at == NOW + 3 * HOUR + 4 * MIN && g.get("saint/saint/done").at == NOW + 5 * HOUR + 4 * MIN, "Stop: the next pause and the finish move by 4 min");
        g.fired("saint/saint/done", NOW + 5 * HOUR + 4 * MIN);
        eq(0L, g.swapped("saint/saint/done", NOW + 6 * HOUR), "Stop on a finish");
        ok(g.get("saint/saint/done") == null && g.waiting().isEmpty(), "a finish goes to Done");
        eq(0L, g.swapped("gone", NOW), "an unknown alarm");

        AlarmBook w = new AlarmBook();
        w.set(alarm("k/f/1", NOW, "Red to Black"), NOW);
        w.stop("k/f/1");
        String line = w.save();
        ok(line.endsWith("\t0\n"), "a Stop is saved as not Later");
        AlarmBook old = AlarmBook.load(line.substring(0, line.length() - 3) + "\n"); // as saved by v3.2
        ok(old.get("k/f/1") != null && old.get("k/f/1").waiting && !old.get("k/f/1").later, "alarms saved by v3.2 still load");
    }

    static String feedJson(String status, String pauses, String finish) {
        return "{\"now\":" + NOW + ",\"prints\":[{\"id\":\"saint/figure\",\"name\":\"Saint\",\"printer\":\"U1\",\"startedAt\":" + (NOW - 2 * HOUR)
                + ",\"live\":" + (status == null ? "null" : "{\"status\":\"" + status + "\",\"layer\":300}")
                + ",\"pauses\":[" + pauses + "],\"finish\":" + finish + ",\"report\":\"abcdefghijklmnop1234\"}]}";
    }

    static String pause(int n, long at, boolean sure, Long continued) {
        return "{\"n\":" + n + ",\"at\":" + at + ",\"sure\":" + sure + ",\"continued\":" + continued + ",\"layer\":" + (100 * n)
                + ",\"out\":\"Yellow\",\"in\":\"White\",\"text\":\"Take out Yellow, put in White. Layer " + (100 * n) + "\"}";
    }

    static List<AlarmBook.Entry> feedAlarms(String json, java.util.Set<String> rang) throws Json.Bad {
        List<FeedPlan.Print> l = FeedPlan.read(json);
        eq(1, l.size(), "one print in the feed");
        String link = FeedPlan.link(l.get(0), "yours3dindia.com", rang, NOW);
        if (link == null) return Collections.emptyList();
        LinkParser.Link k = good(link);
        ok(k.report != null && k.report.key.equals("abcdefghijklmnop1234"), "the feed's report key goes with the alarms");
        return k.alarms;
    }

    static void feed() throws Json.Bad {
        java.util.Set<String> none = Collections.emptySet();
        // JSON reader
        eq(Arrays.asList(1L, "a\u00e9\n", true, null, 2.5), Json.parse("[1,\"a\\u00e9\\n\",true,null,2.5]"), "JSON values");
        for (String bad : new String[] {"", "{", "[1,]", "{\"a\":1,\"a\":2}", "\"x", "01", "[1] 2", "{\"a\" 1}"}) {
            try { Json.parse(bad); throw new AssertionError("FAILED: JSON accepted " + bad); }
            catch (Json.Bad e) { passed++; }
        }
        try { FeedPlan.read("{\"prints\":5}"); throw new AssertionError("FAILED: no print list accepted"); }
        catch (Json.Bad e) { passed++; }

        // pause 1 continued, pause 2 sure, pause 3 only a guess, finish not sure: v3.18 all are set, the guesses marked
        List<AlarmBook.Entry> a = feedAlarms(feedJson("printing", pause(1, NOW - HOUR, true, NOW - 50 * MIN) + "," + pause(2, NOW + HOUR, true, null)
                + "," + pause(3, NOW + 3 * HOUR, false, null), "{\"at\":" + (NOW + 5 * HOUR) + ",\"sure\":false}"), none);
        eq(3, a.size(), "v3.18: every pause to come and the finish get an alarm");
        ok(a.get(1).id.equals("saint/figure/3") && a.get(1).at == NOW + 3 * HOUR && a.get(2).isEnd() && a.get(2).at == NOW + 5 * HOUR, "at the website's times");
        eq("saint/figure/2", a.get(0).id, "pause keeps its number");
        eq(NOW + HOUR, a.get(0).at, "at the feed's time");
        ok(a.get(0).text.contains("Yellow") && a.get(0).text.contains("White") && a.get(0).text.contains("200"), "colours and layer: " + a.get(0).text);
        ok(!a.get(0).text.toLowerCase(java.util.Locale.ROOT).contains("head"), "never a toolhead");

        // finish sure: an alarm for it too
        a = feedAlarms(feedJson("printing", pause(1, NOW - HOUR, true, NOW - 50 * MIN), "{\"at\":" + (NOW + 2 * HOUR) + ",\"sure\":true}"), none);
        eq(1, a.size(), "finish only");
        eq("saint/figure/done", a.get(0).id, "the finish id");
        eq(NOW + 2 * HOUR, a.get(0).at, "finish time");

        // the printer stopped at pause 2 earlier than planned: ring now, once
        String early = feedJson("paused", pause(2, NOW - 30_000, true, null), "null");
        a = feedAlarms(early, none);
        eq(1, a.size(), "paused: one alarm");
        eq(NOW + FeedPlan.RING_NOW_MS, a.get(0).at, "paused: rings now");
        eq(0, feedAlarms(early, Collections.singleton("saint/figure/2")).size(), "paused, already rang: not again");
        eq(NOW + FeedPlan.RING_NOW_MS, feedAlarms(feedJson("printing", pause(2, NOW - 30_000, true, null), "null"), none).get(0).at, "v3.8: its time just came and the printer is not behind: rings now");
        eq(NOW + HOUR, feedAlarms(feedJson(null, pause(1, NOW + HOUR, false, null), "null"), none).get(0).at, "v3.18: only a guess: set too");
        eq(NOW + FeedPlan.GUESS_HOLD_MS, feedAlarms(feedJson("paused", pause(3, NOW - HOUR, false, null), "null"), none).get(0).at, "a guess in the past waits for the pause before it");
        eq(0, feedAlarms(feedJson("printing", pause(3, NOW + HOUR, false, null), "null"), Collections.singleton("saint/figure/3")).size(), "a guess that rang: not again");

        // odd prints are left out, the rest kept
        eq(1, FeedPlan.read("{\"prints\":[{\"id\":\"../x\"},5," + feedJson("printing", "", "null").substring(feedJson("printing", "", "null").indexOf("[{") + 1)).size(), "bad ids skipped");

        // the book follows the feed without touching what rang
        AlarmBook b = new AlarmBook();
        AlarmBook.Entry p2 = alarm("saint/figure/2", NOW + HOUR, "Yellow to White");
        AlarmBook.Change ch = b.follow("saint/figure", Collections.singletonList(p2), none, true, NOW);
        ok(ch.set.size() == 1 && b.get("saint/figure/2") != null, "feed sets a new alarm");
        ok(!b.follow("saint/figure", Collections.singletonList(alarm("saint/figure/2", NOW + HOUR, "Yellow to White")), none, true, NOW).any(), "same time: no change");
        ch = b.follow("saint/figure", Collections.singletonList(alarm("saint/figure/2", NOW + HOUR + 2 * MIN, "Yellow to White")), none, true, NOW);
        ok(ch.set.size() == 1 && b.get("saint/figure/2").at == NOW + HOUR + 2 * MIN, "feed moves it");
        ch = b.follow("saint/figure", Collections.singletonList(alarm("saint/figure/2", NOW + 2 * HOUR, "Yellow to White")), none, false, NOW);
        ok(!ch.any() && b.get("saint/figure/2").at == NOW + HOUR + 2 * MIN, "moved by hand: his time stays");
        ch = b.follow("saint/figure", Collections.singletonList(alarm("saint/figure/2", NOW + FeedPlan.RING_NOW_MS, "Yellow to White")), none, false, NOW);
        ok(ch.set.size() == 1, "moved by hand, but the printer stopped: rings now");
        b.set(alarm("saint/figure/3", NOW + 3 * HOUR, "White to Red"), NOW);
        ch = b.follow("saint/figure", Collections.emptyList(), Collections.singleton("saint/figure/2"), true, NOW);
        ok(ch.gone.contains("saint/figure/3") && !ch.gone.contains("saint/figure/2") && b.get("saint/figure/2") != null, "a guess loses its alarm, one that rang stays");
        b.set(alarm("other/x/1", NOW + HOUR, "Red to Blue"), NOW);
        ok(!b.follow("saint/figure", Collections.emptyList(), none, true, NOW).gone.contains("other/x/1"), "other prints and his own alarms stay");

        // the print leaves the feed
        AlarmBook f = new AlarmBook();
        f.set(alarm("k/f/done", NOW + 20 * MIN, "K finished"), NOW);
        ch = f.left("k/f", none, true, NOW);
        ok(ch.set.size() == 1 && f.get("k/f/done").next == NOW + FeedPlan.RING_NOW_MS, "printer finished: the finish rings now");
        f.set(alarm("k/f/done", NOW + 20 * MIN, "K finished"), NOW);
        ch = f.left("k/f", none, false, NOW);
        ok(ch.gone.contains("k/f/done") && f.get("k/f/done") == null, "taken off: quiet");
        FeedPlan.Print last = FeedPlan.read(feedJson("printing", pause(1, NOW - HOUR, true, NOW - 50 * MIN), "null")).get(0);
        ok(FeedPlan.finishedForReal(last), "last part printing: finished for real");
        ok(!FeedPlan.finishedForReal(FeedPlan.read(feedJson(null, "", "null")).get(0)), "no word from the printer: not sure it finished");
        ok(!FeedPlan.finishedForReal(FeedPlan.read(feedJson("printing", pause(1, NOW + HOUR, true, null), "null")).get(0)), "a pause still to come: not finished");

        // v3.8: the boy's pause (owner 2026-12-18): printer at layer 450, pause at 456, the old time already here
        String boy = "{\"now\":" + NOW + ",\"prints\":[{\"id\":\"fam/boy\",\"name\":\"Boy\",\"startedAt\":" + (NOW - 5 * HOUR)
                + ",\"live\":{\"status\":\"%s\",\"layer\":%d,\"layers\":900},\"pauses\":[" + "{\"n\":2,\"at\":%d,\"sure\":true,\"continued\":null,\"layer\":456,\"out\":\"Yellow\",\"in\":\"White\"}"
                + "],\"finish\":null,\"report\":\"abcdefghijklmnop1234\"}]}";
        FeedPlan.Print bp = FeedPlan.read(String.format(boy, "printing", 450, NOW)).get(0);
        LinkParser.Link bl = good(FeedPlan.link(bp, "yours3dindia.com", none, NOW));
        eq(NOW + FeedPlan.HOLD_MS, bl.alarms.get(0).at, "layer 450 of 456 at the old time: held, looked at again in 2 min");
        bl = good(FeedPlan.link(FeedPlan.read(String.format(boy, "printing", 450, NOW + 5 * MIN)).get(0), "yours3dindia.com", none, NOW));
        eq(NOW + 5 * MIN, bl.alarms.get(0).at, "layer 450, printer says 5 min: at the printer's time");
        bl = good(FeedPlan.link(FeedPlan.read(String.format(boy, "printing", 453, NOW - MIN)).get(0), "yours3dindia.com", none, NOW));
        eq(NOW + FeedPlan.RING_NOW_MS, bl.alarms.get(0).at, "within 3 layers and its time passed: rings now");
        bl = good(FeedPlan.link(FeedPlan.read(String.format(boy, "paused", 456, NOW - 2 * MIN)).get(0), "yours3dindia.com", none, NOW));
        eq(NOW + FeedPlan.RING_NOW_MS, bl.alarms.get(0).at, "paused: rings now");
        ok(FeedPlan.link(FeedPlan.read(String.format(boy, "paused", 456, NOW - 2 * MIN)).get(0), "yours3dindia.com", Collections.singleton("fam/boy/2"), NOW) == null, "paused, rang already: not again");
        ok(FeedPlan.link(FeedPlan.read(String.format(boy, "printing", 455, NOW - HOUR)).get(0), "yours3dindia.com", none, NOW) == null, "an hour late with no stop: not rung");
        java.util.Set<String> stopped = Collections.singleton("fam/boy/2");
        bl = good(FeedPlan.link(FeedPlan.read(String.format(boy, "printing", 454, NOW - MIN)).get(0), "yours3dindia.com", none, stopped, NOW));
        eq(NOW + FeedPlan.HOLD_MS, bl.alarms.get(0).at, "stopped early at layer 454: held until the printer is there");
        bl = good(FeedPlan.link(FeedPlan.read(String.format(boy, "paused", 456, NOW - MIN)).get(0), "yours3dindia.com", none, stopped, NOW));
        eq(NOW + FeedPlan.RING_NOW_MS, bl.alarms.get(0).at, "stopped early, now paused: rings");
        ok(FeedPlan.notThereYet("printing", 450, 456) && !FeedPlan.notThereYet("printing", 453, 456) && FeedPlan.notThereYet("paused", 450, 456) && !FeedPlan.notThereYet("paused", 454, 456) && !FeedPlan.notThereYet(null, 0, 456), "not there yet: only more than 3 layers below and not paused");
        ok(!FeedPlan.stopCounts("printing", 450, 456) && FeedPlan.stopCounts("printing", 456, 456) && FeedPlan.stopCounts("paused", 454, 456) && !FeedPlan.stopCounts("paused", 450, 456) && FeedPlan.stopCounts(null, 0, 456), "Stop counts only once the printer is at the pause");
        // v3.15: old printer news never holds a pause back
        FeedPlan.Print old = FeedPlan.read(String.format(boy, "printing", 450, NOW)).get(0);
        old.movedAt = NOW - 16 * MIN;
        eq(NOW + FeedPlan.RING_NOW_MS, good(FeedPlan.link(old, "yours3dindia.com", none, NOW)).alarms.get(0).at, "same layer for 16 min: news too old, rings by time");
        old.movedAt = NOW - 5 * MIN;
        eq(NOW + FeedPlan.HOLD_MS, good(FeedPlan.link(old, "yours3dindia.com", none, NOW)).alarms.get(0).at, "layer changed 5 min ago: still held");
        old.liveAt = NOW - 11 * MIN;
        eq(NOW + FeedPlan.RING_NOW_MS, good(FeedPlan.link(old, "yours3dindia.com", none, NOW)).alarms.get(0).at, "website says the printer last spoke 11 min ago: rings by time");
        old.liveAt = NOW - MIN;
        eq(NOW + FeedPlan.HOLD_MS, good(FeedPlan.link(old, "yours3dindia.com", none, NOW)).alarms.get(0).at, "printer spoke a minute ago: held");
        FeedPlan.Print lost = FeedPlan.read(String.format(boy, "printing", 450, NOW - HOUR)).get(0);
        lost.movedAt = NOW - 70 * MIN;
        eq(NOW + FeedPlan.RING_NOW_MS, good(FeedPlan.link(lost, "yours3dindia.com", none, NOW)).alarms.get(0).at, "held an hour, then the bridge stopped: rings now, not dropped");
        ok(FeedPlan.link(lost, "yours3dindia.com", Collections.singleton("fam/boy/2"), NOW) == null, "and only once");
        ok(!FeedPlan.stale(FeedPlan.read(String.format(boy, "paused", 456, NOW)).get(0), NOW + HOUR), "paused at one layer is not old news");
        FeedPlan.Print waits = FeedPlan.read(String.format(boy, "paused", 476, NOW + HOUR)).get(0);
        waits.liveAt = NOW - 40 * MIN;
        ok(!FeedPlan.stale(waits, NOW), "paused 40 min with no news: a long wait, not a stopped bridge");

        // v3.19 (owner 2026-12-24 "alarm ran 2 time"): the lady's pause at 569, the website's time a minute early at layer 568
        FeedPlan.Print near = FeedPlan.read(String.format(boy, "printing", 455, NOW - 10_000)).get(0);
        near.liveAt = NOW - 20_000;
        eq(NOW + FeedPlan.NEAR_HOLD_MS, good(FeedPlan.link(near, "yours3dindia.com", none, NOW)).alarms.get(0).at, "one layer to go, printer spoke just now: waits, no ring");
        near.layer = 453;
        eq(NOW + FeedPlan.NEAR_HOLD_MS, good(FeedPlan.link(near, "yours3dindia.com", none, NOW)).alarms.get(0).at, "three layers to go: waits");
        eq(NOW + FeedPlan.NEAR_HOLD_MS, good(FeedPlan.link(near, "yours3dindia.com", none, stopped, NOW)).alarms.get(0).at, "stopped early is held the same short time");
        near.liveAt = NOW - 4 * MIN;
        eq(NOW + FeedPlan.RING_NOW_MS, good(FeedPlan.link(near, "yours3dindia.com", none, NOW)).alarms.get(0).at, "the printer's word is 4 min old: rings by time, never lost");
        near.liveAt = NOW - 20_000;
        near.layer = 456;
        eq(NOW + FeedPlan.RING_NOW_MS, good(FeedPlan.link(near, "yours3dindia.com", none, NOW)).alarms.get(0).at, "at the pause's layer: rings");
        near.layer = 455;
        near.status = "paused";
        eq(NOW + FeedPlan.RING_NOW_MS, good(FeedPlan.link(near, "yours3dindia.com", none, NOW)).alarms.get(0).at, "paused: rings at once");
        near = FeedPlan.read(String.format(boy, "printing", 455, NOW + 4 * MIN)).get(0);
        near.liveAt = NOW;
        eq(NOW + 4 * MIN, good(FeedPlan.link(near, "yours3dindia.com", none, NOW)).alarms.get(0).at, "one slow layer to go, 4 min: the website's time stays");
        // the whole evening once: one ring, whatever he taps
        AlarmBook eve = new AlarmBook();
        int rings = 0;
        java.util.Set<String> eveRang = new java.util.HashSet<>();
        long real = NOW + 70_000;                                   // the printer stops here, the website says NOW
        for (long t = NOW - 60_000; t <= NOW + 5 * MIN; t += 5_000) {
            FeedPlan.Print q = FeedPlan.read(String.format(boy, t < real ? "printing" : "paused", t < real ? 455 : 456, t < real ? NOW : real)).get(0);
            q.liveAt = t < real ? t - 15_000 : real;
            String ln = FeedPlan.link(q, "yours3dindia.com", eveRang, t);
            eve.follow("fam/boy", ln == null ? Collections.<AlarmBook.Entry>emptyList() : goodAt(ln, t).alarms, eveRang, true, t);
            AlarmBook.Entry x = eve.get("fam/boy/2");
            if (x != null && x.next > 0 && x.next <= t && eve.fired("fam/boy/2", t) != null) {
                rings++;
                eveRang.add("fam/boy/2");
                ok(t >= real && t <= real + 60_000, "rings within a minute after the real stop, not before");
            }
        }
        eq(1, rings, "the lady's evening again: one ring");
        // he swapped and never touched the phone: the printer runs on, the alarm is over
        ok(eve.ranOn("fam/boy/2", real + 3 * MIN) && eve.get("fam/boy/2") == null, "printer runs again: the ringing alarm goes");
        ok(Math.abs(eve.history().get(0).waited() - 3 * MIN) <= 10_000, "and is in the list of done swaps with its wait");
        ok(!eve.ranOn("fam/boy/2", NOW), "only once");
        eve.set(alarm("fam/boy/3", NOW + HOUR, "White to Red"), NOW);
        ok(eve.ranOn("fam/boy/3", NOW + HOUR) && eve.get("fam/boy/3") == null, "one that comes back in 3 minutes after an early Stop goes too");
        eve.set(alarm("fam/boy/done", NOW + HOUR, "Boy finished"), NOW);
        ok(!eve.ranOn("fam/boy/done", NOW) && eve.get("fam/boy/done") != null, "the finish is never a pause that ran on");
        eq(NOW - 50 * MIN, FeedPlan.read(feedJson("printing", pause(1, NOW - HOUR, true, NOW - 50 * MIN), "null")).get(0).pauses.get(0).continuedAt, "the time it ran on is read");

        // ring now must not push an alarm that is already due
        AlarmBook due = new AlarmBook();
        due.set(alarm("fam/boy/2", NOW - 2_000, "Yellow to White"), NOW);
        ok(!due.follow("fam/boy", Collections.singletonList(alarm("fam/boy/2", NOW + FeedPlan.RING_NOW_MS, "Yellow to White")), none, true, NOW).any(), "already due: stays due");
        // leaving: finished near the last layer, cancelled further away
        FeedPlan.Print end = FeedPlan.read(String.format(boy, "printing", 895, NOW - HOUR).replace("\"continued\":null", "\"continued\":" + (NOW - 50 * MIN))).get(0);
        ok(FeedPlan.finishedForReal(end), "left at layer 895 of 900: finished");
        end.layer = 600;
        ok(!FeedPlan.finishedForReal(end), "left at layer 600 of 900: cancelled, quiet");

        // v3.12: the U1 stops by itself to load the new filament after a swap (tonight layer 476, the pause was 456)
        String two = "{\"now\":" + NOW + ",\"prints\":[{\"id\":\"fam/boy\",\"name\":\"Boy\",\"live\":{\"status\":\"%s\",\"layer\":%d,\"layers\":900},\"pauses\":["
                + "{\"n\":2,\"at\":" + (NOW - HOUR) + ",\"sure\":true,\"continued\":" + (NOW - 50 * MIN) + ",\"layer\":456,\"out\":\"Yellow\",\"in\":\"White\"},"
                + "{\"n\":3,\"at\":%d,\"sure\":true,\"continued\":null,\"layer\":600,\"out\":\"White\",\"in\":\"Red\"}],\"finish\":null,\"report\":\"abcdefghijklmnop1234\"}]}";
        bl = good(FeedPlan.link(FeedPlan.read(String.format(two, "paused", 476, NOW + 2 * HOUR)).get(0), "yours3dindia.com", none, NOW));
        eq(NOW + 2 * HOUR, bl.alarms.get(0).at, "paused at layer 476, next pause at 600: the printer loading filament, no ring, alarm kept");
        bl = good(FeedPlan.link(FeedPlan.read(String.format(two, "paused", 476, NOW + MIN)).get(0), "yours3dindia.com", none, NOW));
        eq(NOW + FeedPlan.HOLD_MS, bl.alarms.get(0).at, "paused at 476, the 600 pause time is near: held, no ring");
        bl = good(FeedPlan.link(FeedPlan.read(String.format(two, "paused", 599, NOW + 20 * MIN)).get(0), "yours3dindia.com", none, NOW));
        eq(NOW + FeedPlan.RING_NOW_MS, bl.alarms.get(0).at, "paused at 599 for the 600 pause: rings now, even before its time");
        ok(!FeedPlan.stopCounts("paused", 476, 600) && FeedPlan.stopCounts("paused", 598, 600), "Stop counts at the pause, not at a filament-load stop");

        // v3.11: the website says finished or cancelled itself
        ok(FeedPlan.link(FeedPlan.read(String.format(boy, "cancelled", 300, NOW + HOUR)).get(0), "yours3dindia.com", none, NOW) == null, "cancelled: no alarms, even with pauses listed");
        FeedPlan.Print fin = FeedPlan.read(String.format(boy, "finished", 900, NOW + HOUR)).get(0);
        ok(FeedPlan.finished(fin) && FeedPlan.ended(fin) && FeedPlan.link(fin, "yours3dindia.com", none, NOW) == null, "finished: no new pause alarms");
        // v3.13: piece names, printer, the whole plan kept
        eq("Couple bust: Bride", FeedPlan.label("Couple bust, glasses and saree", FeedPlan.piece("couple-bust/bride")), "the piece, not only the job");
        eq("Saint", FeedPlan.label("Saint", FeedPlan.piece("saint/figure")), "a one-piece job keeps its name");
        eq("Family of 4: Boy", FeedPlan.label("Family of 4: Boy", FeedPlan.piece("fam/boy")), "a name that has the piece stays");
        eq("Family of 4: Grand Ma", FeedPlan.label("Family of 4", FeedPlan.piece("fam/grand-ma")), "two-word piece");
        ok(FeedPlan.label("A very long family order name that goes on", "Grandmother").length() <= LinkParser.MAX_NAME, "long names fit");
        String bride = "{\"now\":" + NOW + ",\"prints\":[{\"id\":\"couple-bust/bride\",\"name\":\"Couple bust, glasses and saree\",\"printer\":\"U1\",\"live\":{\"status\":\"printing\",\"layer\":12,\"layers\":734},"
                + "\"pauses\":[{\"n\":1,\"at\":" + (NOW + HOUR) + ",\"sure\":true,\"continued\":null,\"layer\":454,\"out\":\"Orange\",\"in\":\"Pure White\"},"
                + "{\"n\":2,\"at\":" + (NOW + 2 * HOUR) + ",\"sure\":false,\"continued\":null,\"layer\":539,\"out\":\"Purple\",\"in\":\"Red\"}],"
                + "\"finish\":{\"at\":" + (NOW + 4 * HOUR) + ",\"sure\":false},\"report\":\"abcdefghijklmnop1234\"}]}";
        List<FeedPlan.Print> kept = FeedPlan.load(FeedPlan.save(FeedPlan.read(bride)));
        FeedPlan.Print k0 = kept.get(0);
        ok(k0.name.equals("Couple bust: Bride") && k0.printer.equals("U1") && k0.layer == 12 && k0.layers == 734 && FeedPlan.percent(k0) == 1, "plan kept: name, printer, layer");
        ok(k0.pauses.size() == 2 && !k0.pauses.get(1).sure && k0.pauses.get(1).out.equals("Purple") && k0.pauses.get(1).layer == 539 && k0.finishAt == NOW + 4 * HOUR && !k0.finishSure, "plan kept: every pause and the finish");
        eq(0xF07A1E, Swap.colour("Orange"), "Orange is a normal orange, not yellow");

        // v3.10: ask only near a pause or finish
        long M15 = 15 * MIN;
        eq(M15, FeedPlan.pace(false, false, false, 0, NOW), "nothing printing: every 15 min");
        eq(M15, FeedPlan.pace(true, false, false, NOW + 3 * HOUR, NOW), "pause in 3 h: every 15 min");
        eq(8 * MIN, FeedPlan.pace(true, false, false, NOW + 18 * MIN, NOW), "pause in 18 min: next look when its last 10 min start");
        eq(MIN, FeedPlan.pace(true, false, false, NOW + 9 * MIN, NOW), "pause in 9 min: every minute");
        eq(MIN, FeedPlan.pace(true, false, false, NOW + 10 * MIN + 20_000, NOW), "just before the window: at least a minute");
        eq(5 * MIN, FeedPlan.pace(true, false, true, NOW + 3 * HOUR, NOW), "printer waits at a pause: every 5 min");
        eq(3 * MIN, FeedPlan.pace(true, true, false, NOW + 5 * MIN, NOW), "saving battery near a pause: every 3 min");
        eq(30 * MIN, FeedPlan.pace(true, true, false, NOW + 3 * HOUR, NOW), "saving battery, far: every 30 min");

        // v3.17: the website is lost
        eq(2 * MIN, FeedPlan.retry(1, false), "first bad look: again in 2 min");
        eq(5 * MIN, FeedPlan.retry(6, false), "still bad: every 5 min");
        eq(3 * MIN, FeedPlan.retry(1, true), "saving battery: again in 3 min");
        eq(10 * MIN, FeedPlan.retry(4, true), "saving battery, still bad: every 10 min");
        ok(!FeedPlan.warn(0, 0, NOW, false), "website fine: no warning");
        ok(!FeedPlan.warn(NOW - 14 * MIN, 0, NOW, false), "bad for 14 min: not yet");
        ok(FeedPlan.warn(NOW - 15 * MIN, 0, NOW, false), "bad for 15 min: warn");
        ok(!FeedPlan.warn(NOW - HOUR, NOW - 40 * MIN, NOW, false), "warned 40 min ago: quiet");
        ok(FeedPlan.warn(NOW - 4 * HOUR, NOW - 3 * HOUR, NOW, false), "still bad 3 h later: once more");
        ok(FeedPlan.warn(NOW - 20 * MIN, NOW - HOUR, NOW, false), "lost again after it came back: a new warning");
        eq(FeedPlan.WHY_NAME, FeedPlan.why(new java.net.UnknownHostException("x")), "why: name");
        eq(FeedPlan.WHY_TIMEOUT, FeedPlan.why(new java.net.SocketTimeoutException("x")), "why: timeout");
        eq(FeedPlan.WHY_CONNECT, FeedPlan.why(new java.net.ConnectException("x")), "why: refused");
        eq(FeedPlan.WHY_SECURE, FeedPlan.why(new javax.net.ssl.SSLHandshakeException("x")), "why: secure");
        eq(FeedPlan.WHY_OTHER, FeedPlan.why(new java.io.IOException("x")), "why: other");
        ok(FeedPlan.held(NOW - 6 * HOUR, NOW, NOW - 48 * HOUR), "phone up for 2 days, look 6 h late: the app was stopped");
        ok(!FeedPlan.held(NOW - 6 * HOUR, NOW, NOW - MIN), "phone just restarted: it was off");
        ok(!FeedPlan.held(NOW - 10 * MIN, NOW, NOW - 48 * HOUR), "10 min late: normal");

        ok(FeedPlan.warn(NOW - MIN, 0, NOW, true), "v3.18: internet off: told at once");
        ok(!FeedPlan.warn(NOW - 9 * HOUR, NOW - 8 * HOUR, NOW, true), "internet off all night: told only once");

        // v3.18: a night with the internet off: everything was set before, the app never hears from the website again
        java.util.function.Supplier<AlarmBook> evening = () -> {
            AlarmBook n = new AlarmBook();
            try {
                String j = feedJson("printing", pause(1, NOW + HOUR, true, null) + "," + pause(2, NOW + 3 * HOUR, false, null)
                        + "," + pause(3, NOW + 5 * HOUR, false, null), "{\"at\":" + (NOW + 8 * HOUR) + ",\"sure\":false}");
                List<AlarmBook.Entry> all = feedAlarms(j, Collections.<String>emptySet());
                FeedPlan.guesses(FeedPlan.read(j).get(0), all);
                n.follow("saint/figure", all, Collections.<String>emptySet(), true, NOW);
            } catch (Json.Bad e) { throw new AssertionError(e); }
            return AlarmBook.load(n.save()); // as after a restart
        };
        String S = "saint/figure/";
        AlarmBook n = evening.get();
        ok(n.coming().size() == 4 && !n.get(S + 1).guess && n.get(S + 2).guess && n.get(S + "done").guess, "4 alarms set, the guesses kept as guesses");
        ok(n.fired(S + 1, NOW + HOUR) == n.get(S + 1), "offline: pause 1 rings");
        n.swapped(S + 1, NOW + HOUR + 20 * MIN);
        eq(NOW + 3 * HOUR + 20 * MIN, n.get(S + 2).at, "offline: Stop after 20 min moves pause 2 by 20 min");
        eq(NOW + 8 * HOUR + 20 * MIN, n.get(S + "done").at, "and the finish");
        ok(n.fired(S + 2, NOW + 3 * HOUR + 20 * MIN) == n.get(S + 2), "offline: pause 2 rings");
        n.swapped(S + 2, NOW + 3 * HOUR + 25 * MIN);
        ok(n.fired(S + 3, NOW + 5 * HOUR + 25 * MIN) == n.get(S + 3), "offline: pause 3 rings");
        n.swapped(S + 3, NOW + 5 * HOUR + 30 * MIN);
        ok(n.fired(S + "done", n.get(S + "done").at) == n.get(S + "done"), "offline: the finish rings");
        // he sleeps through pause 1: pause 2's colours must not ring while the printer still waits at pause 1
        n = evening.get();
        long t = NOW + HOUR;
        for (int i = 0; i < AlarmBook.MAX_RINGS; i++) { ok(n.fired(S + 1, t) != null, "pause 1 ring " + (i + 1)); n.ringEnded(S + 1); t += 10 * MIN; }
        ok(n.get(S + 1).waiting, "nobody answered: missed");
        AlarmBook.Entry again = n.fired(S + 2, NOW + 3 * HOUR);
        ok(again == n.get(S + 1) && !again.waiting && again.next > NOW + 3 * HOUR, "at pause 2's time pause 1 rings again");
        eq(NOW + 3 * HOUR + AlarmBook.ASK_AGAIN_MS, n.get(S + 2).next, "pause 2 waits");
        n.swapped(S + 1, NOW + 3 * HOUR + 5 * MIN);
        eq(NOW + 5 * HOUR + 5 * MIN, n.get(S + 2).at, "his Stop moves pause 2 by the whole wait");
        eq(NOW + 5 * HOUR + 5 * MIN, n.get(S + 2).next, "and it rings then");
        n = evening.get();
        n.fired(S + 1, NOW + HOUR); n.snooze(S + 1, NOW + 3 * HOUR - MIN);
        ok(n.fired(S + 2, NOW + 3 * HOUR) == null && n.get(S + 1).next > 0, "pause 1 snoozed: only pause 1 rings on");
        // online: a moved guess does not close the pause that waits
        n = evening.get();
        n.fired(S + 1, NOW + HOUR); n.later(S + 1);
        AlarmBook.Entry g = alarm(S + 2, NOW + 4 * HOUR, "Yellow to White"); g.guess = true;
        n.follow("saint/figure", Collections.singletonList(g), Collections.singleton(S + 1), true, NOW + 2 * HOUR);
        ok(n.get(S + 1) != null && n.get(S + 1).waiting && n.get(S + 2).at == NOW + 4 * HOUR, "the waiting pause stays when a guess moves");
        n = evening.get(); // v3.20
        n.fired(S + 1, NOW + HOUR); n.heard(S + 1);
        AlarmBook stays = AlarmBook.load(n.save());
        ok(stays.get(S + 1).waiting && stays.get(S + 1).heard && !stays.get(S + 2).heard, "his Stop is kept over a restart");
        ok(stays.fired(S + 2, NOW + 3 * HOUR) == stays.get(S + 2) && stays.get(S + 1) == null, "no internet after his Stop: pause 2 rings, pause 1 never again");
        ok(AlarmBook.load("A\tx/y/1\t5\t5\t0\t0\t1\ttext\tjob\tRed\t1\tBlue\t2\t3\t0\n").get("x/y/1") != null, "alarms saved by 3.17 are read");

        // the live key from a link
        LinkParser.Link k = good("yours3dalarm://plan?id=saint/figure&p1=" + (NOW + HOUR) + "|Red|Black|10&site=yours3dindia.com&key=abcdefghijklmnop1234&live=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcd");
        eq("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcd", k.live, "live key kept");
        ok(good("yours3dalarm://plan?id=saint/figure&p1=" + (NOW + HOUR) + "|Red|Black|10&live=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcd").live == null, "a live key without the shop's site is ignored");
        ok(good("yours3dalarm://plan?id=saint/figure&p1=" + (NOW + HOUR) + "|Red|Black|10&site=yours3dindia.com&key=abcdefghijklmnop1234&live=bad!key").live == null, "a bad live key is ignored");
    }

    /** v3.20: what the website says at t. The pause is number 2 of 3; run 0 = it still stands. */
    private static FeedPlan.Print evening(long t, String status, int layer, long spoke, long at, long continued) throws Json.Bad {
        return FeedPlan.read("{\"now\":" + t + ",\"prints\":[{\"id\":\"fam/boy\",\"name\":\"Boy\",\"startedAt\":" + (NOW - 5 * HOUR) + ",\"live\":{\"status\":\"" + status
                + "\",\"layer\":" + layer + ",\"layers\":900,\"at\":" + spoke + "},\"pauses\":[{\"n\":1,\"at\":" + (NOW - 2 * HOUR) + ",\"sure\":true,\"continued\":" + (NOW - 2 * HOUR + MIN)
                + ",\"layer\":200,\"out\":\"R\",\"in\":\"G\"},{\"n\":2,\"at\":" + at + ",\"sure\":true,\"continued\":" + (continued > 0 ? "" + continued : "null")
                + ",\"layer\":456,\"out\":\"S\",\"in\":\"W\"},{\"n\":3,\"at\":" + (Math.max(at, continued) + 5 * HOUR) + ",\"sure\":" + (continued > 0)
                + ",\"continued\":null,\"layer\":700,\"out\":\"Y\",\"in\":\"B\"}],\"finish\":{\"at\":" + (Math.max(at, continued) + 12 * MIN) + ",\"sure\":false},\"report\":\"abcdefghijklmnop1234\"}]}").get(0);
    }

    /**
     * v3.20 (owner 2026-12-25 "Today alarm ran 3 times for single swap twice make sure it won't happen"): 4000 made-up evenings with the
     * phone's own rules (Alarms.stop, AlarmReceiver, Feed.apply): the website up to a minute early or late, the printer's news every layer or
     * only every 5 min, battery saving, no internet, a filament stop right after the swap, Stop pressed at any moment or never.
     */
    private static int oneRing(boolean old) throws Json.Bad {   // old = the rules of 3.19, to show that this test sees the fault
        java.util.Random r = new java.util.Random(20261225);
        String id = "fam/boy/2";
        int many = 0, none = 0, lateMost = 0, wrong = 0;
        for (int k = 0; k < 4000; k++) {
            long real = NOW + 20 * MIN + r.nextInt(60) * 1000L, web = real + (r.nextInt(121) - 60) * 1000L, layerMs = (20 + r.nextInt(70)) * 1000L;
            long every = r.nextBoolean() ? layerMs : 5 * MIN, slowNews = r.nextInt(21) * 1000L, run = real + MIN + r.nextInt(39) * MIN + r.nextInt(60) * 1000L;
            boolean taps = r.nextInt(3) > 0, offAfter = r.nextInt(5) == 0, saving = r.nextInt(4) == 0, off = r.nextInt(5) == 0, siteMisses = r.nextInt(6) == 0;
            long tapAfter = (5 + r.nextInt(280)) * 1000L, runout = run + (1 + r.nextInt(5)) * layerMs, phase = r.nextInt((int) every);
            AlarmBook b = new AlarmBook();
            java.util.Set<String> rang = new java.util.HashSet<>(), early = new java.util.HashSet<>();
            FeedPlan.Print last = null;
            long look = NOW, stopAt = 0, told = 0, answered = 0, first = 0, ends = 0, moved = 0;
            int rings = 0;
            for (long t = NOW; t < run + 45 * MIN; t += 5_000) {
                AlarmBook.Entry x = b.get(id);
                boolean due = x != null && x.next > 0 && x.next <= t && (!old || x.rings == 0);
                boolean net = (!off || t < NOW + 5 * MIN) && !(offAfter && answered > 0 && t >= answered + 10_000); // he turns the internet off 5 minutes in, or right after his Stop
                if (net && (due || t >= look)) {
                    long n = t - slowNews;                            // what the website knows
                    boolean stands = n >= real && n < run, fills = n >= runout && n < runout + 95_000;
                    long spoke = stands ? real : fills ? runout : n - (n + phase) % every;
                    int layer = stands ? 456 : spoke < real ? (int) (456 - (real - spoke + layerMs - 1) / layerMs) : (int) (456 + Math.max(0, spoke - run) / layerMs);
                    long cont = told > 0 ? told : n >= run && !siteMisses ? run : 0;
                    FeedPlan.Print q = evening(t, stands || fills ? "paused" : "printing", layer, spoke, n >= real ? real : web, cont);
                    q.movedAt = last != null && last.layer == q.layer && moved > 0 ? moved : t;
                    moved = q.movedAt;
                    last = q;
                    for (FeedPlan.Pause a : q.pauses) if (a.continued || (!old && FeedPlan.over(q, a, rang, t))) b.ranOn("fam/boy/" + a.n, a.continued ? a.continuedAt : t);
                    String l = FeedPlan.link(q, "yours3dindia.com", rang, early, t);
                    List<AlarmBook.Entry> want = l == null ? Collections.<AlarmBook.Entry>emptyList() : goodAt(l, t).alarms;
                    FeedPlan.guesses(q, want);
                    b.follow("fam/boy", want, rang, true, t);
                    x = b.get(id);
                    long next = 0;
                    boolean back = false;
                    for (AlarmBook.Entry e : b.coming()) { next = next == 0 ? e.due() : Math.min(next, e.due()); back |= !old && e.rings > 0; }
                    look = t + (back ? MIN : FeedPlan.pace(true, saving, !b.waiting().isEmpty(), next, t));
                    if (x == null || x.next == 0) { if (ends > 0) ends = 0; if (stopAt > 0) stopAt = 0; } // it went quiet by itself
                }
                x = b.get(id);
                if (x != null && x.next > 0 && x.next <= t && b.fired(id, t) != null) {
                    rings++;
                    rang.add(id);
                    if (first == 0) first = t;
                    ends = t + AlarmBook.RING_MS;
                    if (taps) stopAt = t + tapAfter;
                }
                for (AlarmBook.Entry e : new java.util.ArrayList<>(b.coming())) { // the end of the print, set as a guess 12 minutes later: it must not ring, nor bring the pause back
                    if (e.id.equals(id) || e.next == 0 || e.next > t) continue;
                    AlarmBook.Entry again = b.fired(e.id, t);
                    if (again == null) continue;
                    if (again.id.equals(id)) rings++; else if (net) wrong++;
                }
                if (ends > 0 && t >= ends) { ends = 0; stopAt = 0; b.ringEnded(id); }
                if (stopAt > 0 && t >= stopAt) {
                    stopAt = 0; ends = 0; answered = t;
                    x = b.get(id);
                    int means = !old ? FeedPlan.stopMeans(last, x.swap.layer, !net, t) : FeedPlan.stale(last, t) || FeedPlan.stopCounts(last.status, last.layer, x.swap.layer) ? FeedPlan.SWAPPED : FeedPlan.AGAIN;
                    if (means == FeedPlan.HEARD) b.heard(id);
                    else if (means == FeedPlan.SWAPPED) { b.swapped(id, t); if (net) told = t; }
                    else { b.remove(id); b.set(new AlarmBook.Entry(id, t + 3 * MIN, x.text, x.swap, x.since), t); rang.remove(id); early.add(id); look = t; }
                }
            }
            if (rings == 0) { if (run - real > 2 * MIN) none++; } // swapped within 2 minutes: nothing to ring for
            else lateMost = (int) Math.max(lateMost, (first - real) / 1000);
            // he answered it, or the printer ran on (and the phone could know) before it would come back
            boolean over = taps || (!off && run + slowNews <= first + AlarmBook.RING_MS + AlarmBook.SNOOZE_MS - 5_000 && !siteMisses);
            if (over && rings > 1) { many++; if (!old && many < 4) System.out.println("  evening " + k + ": " + rings + " rings, taps " + taps + " off " + off + " news every " + every / 1000 + " s, website " + (web - real) / 1000 + " s, Stop after " + tapAfter / 1000 + " s, first " + (first - real) / 1000 + " s, ran on " + (run - real) / 1000 + " s"); }
        }
        if (old) return many;
        eq(0, many, "one ring for one swap in every evening");
        eq(0, none, "and no evening without a ring");
        eq(0, wrong, "no \"finished\" while a pause is open");
        ok(lateMost <= 180, "rings at most 3 minutes after the real stop, latest " + lateMost + " s");
        return many;
    }

    /** v3.21: the Snapmaker and Bambu apps' own notifications. */
    static void heard() throws Json.Bad {
        eq("U1", Heard.printer("com.snapmaker.app"), "Snapmaker app"); eq("A1", Heard.printer("bbl.intl.bambulab.com"), "Bambu app");
        eq("A1", Heard.printer("Bambu Handy"), "by its name"); ok(Heard.printer("com.whatsapp") == null, "no other app");
        for (String s : new String[] {"Print paused. Your U1 has paused", "Printer paused", "Paused. Layer 176/925", "Print paused. Please change the filament"}) eq(Heard.PAUSED, Heard.kind(s), s);
        for (String s : new String[] {"Print completed. Coder-150mm", "Your print has finished", "Printing finished", "Print job complete", "A1. The print was successful", "Print is done"}) eq(Heard.FINISHED, Heard.kind(s), s);
        for (String s : new String[] {"", "Printing 45%. 2h left", "Print resumed", "Printing continued after pause: resumed", "Print failed", "Print cancelled", "Firmware update completed for your printer", "Print will be finished at 14:12",
                "Print not completed", "Christmas sale: complete your workshop", "Upload finished, ready to print", "Slicing completed. Print now", "Estimated time to print: 3 h"}) ok(Heard.kind(s) == null, s);
        // v3.22: "just run on swap pause finish not on print error or anything"
        for (String s : new String[] {"Filament runout. Please load", "The filament has run out", "Print paused. Filament runout", "Print paused: AMS filament ran out", "Printing paused due to an error", "Print paused. Nozzle clog detected",
                "Paused: spaghetti detected", "HMS 0700. Print paused", "Print finished with errors", "Print failed", "Paused after a power outage"}) ok(Heard.kind(s) == null, "a fault does not ring: " + s);
        {   // the website stood still at "paused" at another layer (the U1 loading a spool when the PC went off): the next real swap still counts
            List<FeedPlan.Print> l = FeedPlan.read(feedJson("printing", pause(2, NOW + 5 * MIN, true, null), "null"));
            FeedPlan.Print p = l.get(0); p.printer = "U1"; p.status = "paused"; p.layer = p.open().layer - 55; p.liveAt = NOW - 80 * MIN;
            eq(1, Heard.apply(l, new Heard.News("U1", Heard.PAUSED, NOW), NOW).size(), "old 'paused' somewhere else: the swap rings");
            l = FeedPlan.read(feedJson("printing", pause(2, NOW + 5 * MIN, true, null), "null")); p = l.get(0); p.printer = "U1"; p.status = "paused"; p.layer = p.open().layer - 55; p.liveAt = NOW - MIN;
            eq(0, Heard.apply(l, new Heard.News("U1", Heard.PAUSED, NOW), NOW).size(), "it stands somewhere else now: not a swap");
        }
        java.util.Set<String> none = Collections.emptySet();
        // the printer pauses 4 minutes before the plan, the website still says "printing", 10 layers before it: the app's word rings now
        for (int early = 0; early <= 7; early++) {
            List<FeedPlan.Print> l = FeedPlan.read(feedJson("printing", pause(2, NOW + early * MIN, true, null), "null"));
            eq(1, l.size(), "one print"); l.get(0).liveAt = NOW - 3 * MIN; l.get(0).layer = 190;
            eq(1, Heard.apply(l, new Heard.News("U1", Heard.PAUSED, NOW), NOW).size(), "the plan takes it, " + early + " min early");
            List<AlarmBook.Entry> a = good(FeedPlan.link(l.get(0), "yours3dindia.com", none, NOW)).alarms;
            eq(NOW + FeedPlan.RING_NOW_MS, a.get(0).at, "rings now");
            ok(FeedPlan.link(l.get(0), "yours3dindia.com", Collections.singleton("saint/figure/2"), NOW) == null, "it rang already: not again");
        }
        List<FeedPlan.Print> l = FeedPlan.read(feedJson("printing", pause(2, NOW + 40 * MIN, true, null), "null"));
        l.get(0).printer = "U1"; l.get(0).liveAt = NOW - 2 * MIN; l.get(0).layer = 150;
        eq(0, Heard.apply(l, new Heard.News("U1", Heard.PAUSED, NOW), NOW).size(), "40 min before the next pause: the U1 loads the new spool by itself, no ring");
        l.get(0).liveAt = NOW - HOUR; l.get(0).pauses.get(0).at = NOW + 20 * MIN;
        eq(1, Heard.apply(l, new Heard.News("U1", Heard.PAUSED, NOW), NOW).size(), "PC off for an hour: 20 min early still counts");
        l = FeedPlan.read(feedJson("printing", pause(2, NOW, true, null), "null")); l.get(0).layer = 199; l.get(0).liveAt = NOW - MIN;
        eq(0, Heard.apply(l, new Heard.News("A1", Heard.PAUSED, NOW), NOW).size(), "the other printer");
        eq(0, Heard.apply(l, new Heard.News("U1", Heard.PAUSED, NOW - 11 * MIN), NOW).size(), "old news");
        eq(0, Heard.apply(l, new Heard.News("U1", Heard.PAUSED, NOW - 5 * MIN), NOW).size(), "the website saw it print again after that");
        eq(0, Heard.apply(l, new Heard.News("U1", Heard.FINISHED, NOW), NOW).size(), "not finished while a pause is open");
        l = FeedPlan.read(feedJson("printing", pause(1, NOW - HOUR, true, NOW - 50 * MIN), "{\"at\":" + (NOW + 2 * MIN) + ",\"sure\":true}")); l.get(0).printer = "U1"; l.get(0).liveAt = NOW - MIN; l.get(0).layers = 300; l.get(0).layer = 296;
        eq(1, Heard.apply(l, new Heard.News("U1", Heard.FINISHED, NOW), NOW).size(), "finished"); ok(FeedPlan.finished(l.get(0)), "and rings as finished");
        ok(Heard.nobody(l, "A1") && !Heard.nobody(FeedPlan.read(feedJson("printing", pause(2, NOW, true, null), "null")), "U1"), "a print nobody follows");
        Heard.News n = new Heard.News("U1", Heard.PAUSED, NOW);
        ok(Heard.same(n, Heard.PAUSED, NOW + MIN) && !Heard.same(n, Heard.PAUSED, NOW + 11 * MIN) && !Heard.same(n, Heard.FINISHED, NOW + MIN) && !Heard.same(null, Heard.PAUSED, NOW), "the same stop told twice");
    }

    public static void main(String[] args) throws Json.Bad {
        int before = oneRing(true);
        ok(before > 0, "the test sees the fault of 3.19: " + before);
        System.out.println("evenings of 4000 with more than one ring: 3.19 " + before + ", now " + oneRing(false));
        links();
        colours();
        plans();
        book();
        printerWaits();
        edits();
        finish();
        reports();
        feed();
        heard();
        System.out.println(passed + " checks passed");
    }
}
