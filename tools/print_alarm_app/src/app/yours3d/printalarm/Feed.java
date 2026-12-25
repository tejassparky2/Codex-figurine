package app.yours3d.printalarm;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.net.ConnectivityManager;
import android.os.BatteryManager;
import android.os.PowerManager;
import android.os.SystemClock;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * v3.6: follows the website's live print feed (GET https://<site>/api/print-live?key=...), so pause and finish
 * alarms are set, moved and removed by themselves (owner 2026-12-18: "whenever print starts pause and finish
 * alarm goes straight to app ... without much manual input"). Every minute while something prints, every 10
 * minutes otherwise. The key arrives inside an alarm link from the website (live=...). Only the shop's own
 * sites; the answer is checked by FeedPlan + LinkParser like a link; nothing is loaded or run.
 */
final class Feed {
    static final int LOW_BATTERY = 30; // owner 2026-12-18: "every 10 minute ... if battery is draining alot if battery is ok then 1 minute works"
    private static final int TIMEOUT_MS = 10_000, RING_TIMEOUT_MS = 4_000, MAX_RANG = 300;
    private static final String SITE = "site", KEY = "key", ON = "on", FOLLOWED = "followed", RANG = "rang", HAND = "hand",
            CHECKED = "checked", RESULT = "result", COUNT = "count", SLOW = "slow", EARLY = "early", PLAN = "plan", MISS = "miss", LAST_OK = "last_ok",
            BAD_SINCE = "bad_since", FAILS = "fails", WARNED = "warned", WHY = "why", PLANNED = "planned", HELD_FROM = "held_from", HELD_TO = "held_to", NEWS = "news";
    /** v3.15: the status line turns amber, then red, this long after the last good answer. */
    static final long AMBER_MS = 35 * 60_000L, RED_MS = 60 * 60_000L;

    /** The last result, for the status line. */
    static final int OK = 0, NO_NET = 1, REFUSED = 2, BROKEN = 3;

    private Feed() {}

    private static SharedPreferences prefs(Context c) {
        return c.createDeviceProtectedStorageContext().getSharedPreferences("feed", Context.MODE_PRIVATE);
    }

    /** v3.9: a key from a website link wins; else the one built into the app (no tap needed). */
    private static String site(Context c) {
        String s = prefs(c).getString(SITE, null);
        return s != null ? s : builtIn(c, R.string.feed_site);
    }

    private static String key(Context c) {
        String k = prefs(c).getString(KEY, null);
        return k != null ? k : builtIn(c, R.string.feed_key);
    }

    private static String builtIn(Context c, int id) {
        String s = c.getString(id);
        return s.isEmpty() ? null : s;
    }

    static boolean known(Context c) { return key(c) != null && site(c) != null; }

    static boolean on(Context c) { return prefs(c).getBoolean(ON, true); }

    /** His Settings switch: every 10 minutes even while printing. */
    static boolean slow(Context c) { return prefs(c).getBoolean(SLOW, false); }

    static void setSlow(Context c, boolean slow) {
        prefs(c).edit().putBoolean(SLOW, slow).commit();
        schedule(c, 0);
    }

    /** Every 10 min instead of every minute: his switch, the phone's power saving, or battery at 30 % or less and not charging. */
    static boolean saving(Context c) {
        if (slow(c)) return true;
        PowerManager pm = c.getSystemService(PowerManager.class);
        if (pm != null && pm.isPowerSaveMode()) return true;
        Intent b = c.getApplicationContext().registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED)); // the last battery news, no receiver kept
        if (b == null || b.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0) != 0) return false;
        int level = b.getIntExtra(BatteryManager.EXTRA_LEVEL, -1), scale = b.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
        return level >= 0 && scale > 0 && level * 100 <= LOW_BATTERY * scale;
    }

    static void setOn(Context c, boolean on) {
        prefs(c).edit().putBoolean(ON, on).commit();
        schedule(c, on ? 1_000 : -1);
    }

    /** From a website link: where the feed is and its key. Starts following at once. */
    static void remember(Context c, String site, String key) {
        SharedPreferences p = prefs(c);
        if (site.equals(p.getString(SITE, null)) && key.equals(p.getString(KEY, null))) return;
        p.edit().putString(SITE, site).putString(KEY, key).remove(RESULT).commit();
        schedule(c, 1_000);
    }

    /** An alarm rang (or rings now): the feed never sets, moves or removes it again. */
    static synchronized void rang(Context c, String id) {
        List<String> l = new ArrayList<>(Arrays.asList(prefs(c).getString(RANG, "").split("\n")));
        l.remove("");
        if (l.contains(id)) return;
        l.add(id);
        while (l.size() > MAX_RANG) l.remove(0);
        prefs(c).edit().putString(RANG, String.join("\n", l)).commit();
    }

    private static Set<String> set(Context c, String key) {
        Set<String> s = new LinkedHashSet<>(Arrays.asList(prefs(c).getString(key, "").split("\n")));
        s.remove("");
        return s;
    }

    /** v3.13: the whole plan of this print as the website last gave it, or null. */
    static FeedPlan.Print plan(Context c, String print) {
        if (!known(c) || !on(c)) return null;
        for (FeedPlan.Print p : FeedPlan.load(prefs(c).getString(PLAN, ""))) if (p.id.equals(print)) return p;
        return null;
    }

    /** Changes when the website's plan changes, so the main screen rebuilds. */
    static String planKey(Context c) { return prefs(c).getString(PLAN, ""); }

    /** The printer as the feed last showed it for this print, or null when the app does not follow it. */
    static FeedPlan.Print last(Context c, String print) {
        if (!known(c) || !on(c)) return null;
        return loadFollowed(prefs(c).getString(FOLLOWED, "")).get(print);
    }

    /** Stop came before the real pause: the feed sets this pause again, to ring once the printer really paused. */
    static synchronized void stoppedEarly(Context c, String id) {
        List<String> l = new ArrayList<>(Arrays.asList(prefs(c).getString(RANG, "").split("\n")));
        l.remove(id);
        l.remove("");
        List<String> e = new ArrayList<>(set(c, EARLY));
        if (!e.contains(id)) e.add(id);
        while (e.size() > MAX_RANG) e.remove(0);
        prefs(c).edit().putString(RANG, String.join("\n", l)).putString(EARLY, String.join("\n", e)).commit();
    }

    /** He moved or edited an alarm of this print by hand: the feed keeps his times (a website link undoes it). */
    static synchronized void byHand(Context c, String print, boolean yes) {
        Set<String> s = set(c, HAND);
        if (yes ? !s.add(print) : !s.remove(print)) return;
        prefs(c).edit().putString(HAND, String.join("\n", s)).commit();
    }

    /** Ask the website now and set the alarms. Not on the main thread. */
    static void check(Context c) { check(c, TIMEOUT_MS); }

    /**
     * v3.8: just before a pause rings: a short look, so the sound is never held up long. v3.15: it waits at most
     * RING_WAIT_MS for the answer, then rings as set; an answer that comes later still updates the other alarms.
     */
    static void checkBeforeRing(Context c) {
        Thread t = new Thread(() -> check(c, RING_TIMEOUT_MS), "look");
        t.start();
        try { t.join(RING_WAIT_MS); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }

    static final long RING_WAIT_MS = 5_000;

    /** v3.15: the network call holds no lock, so a ring never waits behind another look. */
    private static void check(Context c, int timeout) {
        String site, key;
        long started;
        synchronized (Feed.class) {
            site = site(c);
            key = key(c);
            if (site == null || key == null || !on(c) || !Report.SITES.contains(site)) return;
            started = System.currentTimeMillis();
        }
        int[] code = {-1, 0};
        String body = get("https://" + site + "/api/print-live?key=" + key, code, timeout);
        apply(c, site, started, body, code);
    }

    private static synchronized void apply(Context c, String site, long started, String body, int[] code) {
        SharedPreferences p = prefs(c);
        if (p.getLong(CHECKED, 0) > started) return; // a newer look already answered
        long now = System.currentTimeMillis();
        if (body == null || code[0] != 200) {
            bad(c, code[0] == 403 || code[0] == 429 ? REFUSED : NO_NET, why(c, code), now);
            List<FeedPlan.Print> kept = FeedPlan.load(p.getString(PLAN, "")); // v3.21: the website is silent, the printer's app is not
            for (FeedPlan.Print print : hear(c, kept, now)) {
                try {
                    if (FeedPlan.finished(print)) Alarms.finished(c, print.id, print.name, set(c, RANG));
                    else alarms(c, site, print, set(c, RANG), set(c, HAND), false, now);
                } catch (SecurityException notAllowed) { /* the app's checks say what to switch on */ }
            }
            return;
        }
        List<FeedPlan.Print> prints;
        try {
            prints = FeedPlan.read(body);
        } catch (Json.Bad e) {
            bad(c, BROKEN, c.getString(R.string.why_broken), now);
            return;
        }
        String plan = FeedPlan.save(prints); // as the website gave it
        hear(c, prints, now);                // v3.21
        Set<String> rang = set(c, RANG), hand = set(c, HAND), miss = set(c, MISS);
        Map<String, FeedPlan.Print> last = loadFollowed(p.getString(FOLLOWED, ""));
        Map<String, FeedPlan.Print> seen = new HashMap<>();
        for (FeedPlan.Print print : prints) {
            seen.put(print.id, print);
            miss.remove(print.id);
            FeedPlan.Print before = last.get(print.id); // v3.15: when the layer last changed
            if (before == null || !String.valueOf(before.status).equals(String.valueOf(print.status)))
                Diary.add(c, (before == null ? "New from the website: " : "") + print.name + ", " + (print.status == null ? "printing" : print.status)
                        + (print.layer > 0 ? " at layer " + print.layer : ""));
            print.movedAt = before != null && before.layer == print.layer && before.movedAt > 0 ? before.movedAt : now;
            Report.Target target = print.report == null ? null : Report.target(site, print.report);
            if (target != null) Reports.remember(c, print.id, target); // his taps go back, also for a print with no alarm yet
            if (FeedPlan.ended(print)) { // v3.11: the printer's own word: finished = the finish rings now, cancelled = quiet
                try {
                    if (FeedPlan.finished(print)) Alarms.finished(c, print.id, print.name, rang);
                    else Alarms.left(c, print.id, rang, false);
                } catch (SecurityException notAllowed) { /* the app's checks say what to switch on */ }
                continue;
            }
            for (FeedPlan.Pause a : print.pauses) // v3.19; v3.20: or its layer says so
                if (a.continued || FeedPlan.over(print, a, rang, now)) Alarms.ranOn(c, print.id + "/" + a.n, a.continued ? a.continuedAt : now);
            alarms(c, site, print, rang, hand, before == null, now);
        }
        for (Map.Entry<String, FeedPlan.Print> gone : last.entrySet()) {
            if (seen.containsKey(gone.getKey())) continue;
            if (miss.add(gone.getKey())) {   // v3.15: one missing answer is not enough: keep it, look again in a minute
                seen.put(gone.getKey(), gone.getValue());
                continue;
            }
            miss.remove(gone.getKey());
            try {
                Alarms.left(c, gone.getKey(), rang, FeedPlan.finishedForReal(gone.getValue()));
            } catch (SecurityException notAllowed) { /* as above */ }
            byHand(c, gone.getKey(), false);
        }
        long badSince = p.getLong(BAD_SINCE, 0);
        if (badSince > 0) {
            Diary.add(c, "Website reached again after " + When.about(now - badSince));
            Notes.lostGone(c);
        }
        p.edit().putLong(BAD_SINCE, 0).putInt(FAILS, 0).putString(PLAN, plan).putString(FOLLOWED, saveFollowed(seen.values())).putString(MISS, String.join("\n", miss))
                .putInt(RESULT, OK).putInt(COUNT, seen.size()).putLong(CHECKED, now).putLong(LAST_OK, now).commit();
    }

    /** The alarms of one print as the plan says now. */
    private static void alarms(Context c, String site, FeedPlan.Print print, Set<String> rang, Set<String> hand, boolean first, long now) {
        String link = FeedPlan.link(print, site, rang, set(c, EARLY), now);
        List<AlarmBook.Entry> want = Collections.emptyList();
        if (link != null) {
            try {
                LinkParser.Link l = LinkParser.parse(link, now);
                want = l.alarms;
                FeedPlan.guesses(print, want); // v3.18
                if (l.report != null) Reports.remember(c, l.print(), l.report);
            } catch (LinkParser.BadLink bad) {
                return; // this print's times do not pass the link checks: leave its alarms as they are
            }
        }
        try {
            Alarms.follow(c, print.id, want, rang, !hand.contains(print.id));
            if (first) {
                int n = 0;
                for (AlarmBook.Entry e : Alarms.book(c).coming()) if (e.group().equals(print.id)) n++;
                if (n > 0) Notes.ready(c, print.name, n); // v3.18: now the internet may go off
            }
        } catch (SecurityException notAllowed) { /* "Alarms & reminders" off: the app's checks say so */ }
    }

    // ---- v3.21: the printer maker's own app told it

    private static Heard.News news(Context c, String printer) {
        for (String line : prefs(c).getString(NEWS, "").split("\n")) {
            String[] f = line.split("\t", -1);
            if (f.length == 3 && f[0].equals(printer) && f[2].matches("[0-9]{1,15}")) return new Heard.News(f[0], f[1], Long.parseLong(f[2]));
        }
        return null;
    }

    private static final String[] PRINTERS = {"U1", "A1"};

    /** A pause or an end from the Snapmaker or Bambu app. Not on the main thread. */
    static void heard(Context c, String printer, String kind) {
        long now = System.currentTimeMillis();
        synchronized (Feed.class) {
            if (Heard.same(news(c, printer), kind, now)) return;
            StringBuilder b = new StringBuilder(printer + "\t" + kind + "\t" + now);
            for (String other : PRINTERS) {
                Heard.News n = other.equals(printer) ? null : news(c, other);
                if (n != null) b.append('\n').append(n.printer).append('\t').append(n.kind).append('\t').append(n.at);
            }
            prefs(c).edit().putString(NEWS, b.toString()).commit();
        }
        if (known(c) && on(c)) check(c, RING_TIMEOUT_MS); // the website's newest plan with this news in it; no answer: the plan it gave last
        synchronized (Feed.class) {
            List<FeedPlan.Print> plan = known(c) && on(c) ? FeedPlan.load(prefs(c).getString(PLAN, "")) : new ArrayList<FeedPlan.Print>();
            if (!Heard.nobody(plan, printer)) return;
            if (!kind.equals(Heard.FINISHED)) { // v3.22: only planned swaps ring
                Diary.add(c, printer + " paused, no swap planned: no ring");
                return;
            }
            try { // a print the website does not know
                LinkParser.Link l = LinkParser.parse(LinkParser.PREFIX + "set?id=heard/" + printer.toLowerCase(java.util.Locale.ROOT) + "/done"
                        + "&at=" + (now + 3_000 > System.currentTimeMillis() ? now + 3_000 : System.currentTimeMillis() + 3_000)
                        + "&job=" + printer + "&text=" + printer + "%20print%20finished.", System.currentTimeMillis());
                for (AlarmBook.Entry e : l.alarms) Alarms.set(c, e);
            } catch (LinkParser.BadLink | SecurityException bad) {
                Diary.add(c, printer + ": could not ring (" + bad.getMessage() + ")");
            }
        }
    }

    /** Puts what the printers' own apps said into the plan. Returns the prints that changed. */
    private static List<FeedPlan.Print> hear(Context c, List<FeedPlan.Print> prints, long now) {
        List<FeedPlan.Print> changed = new ArrayList<>();
        for (String printer : PRINTERS) changed.addAll(Heard.apply(prints, news(c, printer), now));
        return changed;
    }

    /** v3.17: a look without a good answer: noted, tried again in 2 minutes, a normal notification after 15 (v3.22: no alarm sound). */
    private static void bad(Context c, int result, String why, long now) {
        SharedPreferences p = prefs(c);
        long since = p.getLong(BAD_SINCE, 0);
        if (since == 0 || !why.equals(p.getString(WHY, ""))) Diary.add(c, "Website not reached: " + why);
        if (since == 0) since = now;
        boolean off = offline(c);
        boolean warn = FeedPlan.warn(since, p.getLong(WARNED, 0), now, off);
        int set = setAlarms(c);
        SharedPreferences.Editor e = p.edit().putInt(RESULT, result).putLong(CHECKED, now).putLong(BAD_SINCE, since)
                .putInt(FAILS, p.getInt(FAILS, 0) + 1).putString(WHY, why);
        if (warn) e.putLong(WARNED, now);
        e.commit();
        if (warn) {
            if (off && set > 0) Diary.add(c, "No internet: " + set + " alarms are set and ring anyway");
            else {
                Diary.add(c, off ? "Told you: no internet and no print alarm set" : "Warned you that the website is not reached");
                Notes.lost(c, off ? c.getString(R.string.off_text) : c.getString(R.string.lost_text, why)); // v3.22: never the alarm sound
            }
        }
    }

    /** No internet at all for this app: turned off, or no signal. Power saving is a fault to tell, not his choice. */
    static boolean offline(Context c) {
        ConnectivityManager net = c.getSystemService(ConnectivityManager.class);
        PowerManager pm = c.getSystemService(PowerManager.class);
        return net != null && net.getActiveNetwork() == null && (pm == null || !pm.isPowerSaveMode());
    }

    /** How many alarms of followed prints are set: they ring by their time, with or without the internet. */
    private static int setAlarms(Context c) {
        Set<String> prints = loadFollowed(prefs(c).getString(FOLLOWED, "")).keySet();
        int n = 0;
        for (AlarmBook.Entry e : Alarms.book(c).coming()) if (prints.contains(e.group())) n++;
        return n;
    }

    /** In plain words, what stands between the app and the website. code = {HTTP code or -1, FeedPlan.WHY_...}. */
    private static String why(Context c, int[] code) {
        if (code[0] == 403 || code[0] == 429) return c.getString(R.string.why_refused);
        if (code[0] > 0) return c.getString(R.string.why_http, code[0]);
        ConnectivityManager net = c.getSystemService(ConnectivityManager.class);
        PowerManager pm = c.getSystemService(PowerManager.class);
        boolean none = net != null && net.getActiveNetwork() == null;
        if (none && pm != null && pm.isPowerSaveMode()) return c.getString(R.string.why_saving);
        if (net != null && net.isActiveNetworkMetered() && net.getRestrictBackgroundStatus() == ConnectivityManager.RESTRICT_BACKGROUND_STATUS_ENABLED)
            return c.getString(R.string.why_data_saver);
        if (none) return c.getString(R.string.why_none);
        switch (code[1]) {
            case FeedPlan.WHY_NAME: return c.getString(R.string.why_name);
            case FeedPlan.WHY_TIMEOUT: return c.getString(R.string.why_timeout);
            case FeedPlan.WHY_SECURE: return c.getString(R.string.why_secure);
            case FeedPlan.WHY_CONNECT: return c.getString(R.string.why_connect);
            default: return c.getString(R.string.why_other);
        }
    }

    /** v3.17: did this look come far later than planned? Then no alarm could have come through either. */
    private static void heldBack(Context c) {
        SharedPreferences p = prefs(c);
        long now = System.currentTimeMillis(), planned = p.getLong(PLANNED, 0), booted = now - SystemClock.elapsedRealtime();
        if (planned == 0 || now - planned < FeedPlan.HELD_MS) return;
        SharedPreferences.Editor e = p.edit().putLong(PLANNED, 0);
        if (FeedPlan.held(planned, now, booted)) {
            e.putLong(HELD_FROM, planned).putLong(HELD_TO, now);
            Diary.add(c, "The phone stopped this app from " + When.clock(c, planned) + " to " + When.clock(c, now) + ": nothing could ring");
        } else Diary.add(c, "The phone was off or restarted after " + When.clock(c, planned));
        e.commit();
    }

    /** {from, to} when the phone held the app back within the last day, else null. */
    static long[] held(Context c) {
        SharedPreferences p = prefs(c);
        long to = p.getLong(HELD_TO, 0);
        return to > 0 && System.currentTimeMillis() - to < 24 * 3_600_000L ? new long[] {p.getLong(HELD_FROM, 0), to} : null;
    }

    static void heldSeen(Context c) { prefs(c).edit().putLong(HELD_TO, 0).commit(); }

    /** The answer (at most what Json takes), or null; code[0] = HTTP code or -1, code[1] = the kind of error. */
    private static String get(String url, int[] code, int timeout) {
        HttpURLConnection http = null;
        try {
            http = (HttpURLConnection) new URL(url).openConnection();
            http.setConnectTimeout(timeout);
            http.setReadTimeout(timeout);
            http.setInstanceFollowRedirects(false);
            http.setUseCaches(false);
            http.setRequestProperty("User-Agent", "PrintAlarm");
            http.setRequestProperty("Accept", "application/json");
            code[0] = http.getResponseCode();
            if (code[0] != 200) return null;
            StringBuilder b = new StringBuilder();
            try (InputStream in = http.getInputStream(); Reader r = new InputStreamReader(in, StandardCharsets.UTF_8)) {
                char[] buf = new char[8192];
                for (int n; (n = r.read(buf)) > 0; ) {
                    b.append(buf, 0, n);
                    if (b.length() > Json.MAX_CHARS) return null;
                }
            }
            return b.toString();
        } catch (IOException | RuntimeException e) {
            code[1] = FeedPlan.why(e);
            return null;
        } finally {
            if (http != null) http.disconnect();
        }
    }

    /** What each followed print last looked like (for "finished for real"): id, printer status, a pause still open. */
    private static String saveFollowed(Iterable<FeedPlan.Print> prints) {
        StringBuilder b = new StringBuilder();
        for (FeedPlan.Print p : prints) {
            b.append(p.id).append('\t').append(p.status == null ? "" : p.status).append('\t').append(p.open() == null ? 0 : 1)
                    .append('\t').append(p.layer).append('\t').append(p.layers).append('\t').append(p.movedAt).append('\t').append(p.liveAt).append('\n');
        }
        return b.toString();
    }

    private static Map<String, FeedPlan.Print> loadFollowed(String s) {
        Map<String, FeedPlan.Print> m = new HashMap<>();
        for (String line : s.split("\n")) {
            String[] f = line.split("\t", -1);
            if ((f.length != 3 && f.length != 5 && f.length != 7) || f[0].isEmpty()) continue;
            FeedPlan.Print p = new FeedPlan.Print();
            p.id = f[0];
            p.name = "";
            p.status = f[1].isEmpty() ? null : f[1];
            if ("1".equals(f[2])) p.pauses.add(new FeedPlan.Pause());
            if (f.length == 7 && f[5].matches("[0-9]{1,15}")) p.movedAt = Long.parseLong(f[5]);
            if (f.length == 7 && f[6].matches("[0-9]{1,15}")) p.liveAt = Long.parseLong(f[6]);
            if (f.length >= 5) {
                p.layer = f[3].matches("[0-9]{1,6}") ? Integer.parseInt(f[3]) : 0;
                p.layers = f[4].matches("[0-9]{1,6}") ? Integer.parseInt(f[4]) : 0;
            }
            m.put(p.id, p);
        }
        return m;
    }

    /** One line for the app screen, or null when the website never gave a key. */
    static String status(Context c) {
        SharedPreferences p = prefs(c);
        if (!known(c)) return null;
        if (!on(c)) return c.getString(R.string.feed_off);
        long checked = p.getLong(CHECKED, 0);
        if (checked == 0) return c.getString(R.string.feed_starting);
        String ago = When.about(Math.max(0, System.currentTimeMillis() - checked));
        long ok = p.getLong(LAST_OK, 0);
        int set = setAlarms(c);
        if (p.getLong(BAD_SINCE, 0) > 0 && set > 0) return c.getString(R.string.feed_set, p.getString(WHY, ""), set);
        if (p.getLong(BAD_SINCE, 0) > 0) return ok == 0 ? c.getString(R.string.feed_never, p.getString(WHY, ""))
                : c.getString(R.string.feed_lost, When.about(System.currentTimeMillis() - ok), p.getString(WHY, ""));
        if (level(c) > 0) return c.getString(R.string.feed_old, When.about(System.currentTimeMillis() - ok));
        switch (p.getInt(RESULT, OK)) {
            default:
                int n = p.getInt(COUNT, 0);
                if (n == 0) return c.getString(R.string.feed_none, ago);
                String s = c.getResources().getQuantityString(R.plurals.feed_following, n, n, ago);
                return saving(c) ? s + c.getString(R.string.feed_saving) : s;
        }
    }

    /** v3.15: 0 = fine, 1 = amber, 2 = red. v3.17: also when it follows no print (a new one would be missed), amber from
     *  the first look without a good answer, red after 15 min. */
    static int level(Context c) {
        SharedPreferences p = prefs(c);
        long ok = p.getLong(LAST_OK, 0);
        if (!known(c) || !on(c)) return 0;
        if (p.getLong(BAD_SINCE, 0) > 0 && setAlarms(c) > 0) return 1; // v3.18: they are set and ring anyway
        long now = System.currentTimeMillis(), since = p.getLong(BAD_SINCE, 0), gone = ok == 0 ? 0 : now - ok;
        return gone > RED_MS || (since > 0 && now - since > FeedPlan.WARN_MS) ? 2 : gone > AMBER_MS || since > 0 ? 1 : 0;
    }

    /** v3.15: he deleted this alarm: the feed does not set it again. */
    static void deleted(Context c, String id) { rang(c, id); }

    /** Next check: in `in` ms, or the usual pace when in is 0; -1 = stop. */
    static void schedule(Context c, long in) {
        AlarmManager am = c.getSystemService(AlarmManager.class);
        PendingIntent pi = PendingIntent.getBroadcast(c, 0, new Intent(c, Tick.class), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        if (in < 0 || !known(c) || !on(c)) { am.cancel(pi); prefs(c).edit().putLong(PLANNED, 0).commit(); return; }
        if (in == 0) in = nextLook(c);
        long at = System.currentTimeMillis() + in;
        heldBack(c); // before the plan is written over
        prefs(c).edit().putLong(PLANNED, at).commit();
        try {
            am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
        } catch (SecurityException notAllowed) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
        }
    }

    /** v3.10: ask often only just before a pause or finish of a print it follows. */
    private static long nextLook(Context c) {
        Set<String> prints = loadFollowed(prefs(c).getString(FOLLOWED, "")).keySet();
        AlarmBook b = Alarms.book(c);
        boolean waiting = false;
        for (AlarmBook.Entry e : b.waiting()) {
            if (!prints.contains(e.group())) continue;
            waiting = true;
            if (e.heard && System.currentTimeMillis() - e.at < 20 * 60_000L) return saving(c) ? 3 * 60_000L : 60_000L; // v3.20: he swaps now: see soon that it runs on
        }
        long next = 0;
        for (AlarmBook.Entry e : b.coming()) {
            if (!prints.contains(e.group())) continue;
            if (e.rings > 0) return 60_000L; // v3.20: it rang and may come back: see within a minute that the printer runs again
            next = next == 0 ? e.due() : Math.min(next, e.due());
        }
        if (!set(c, MISS).isEmpty()) return 60_000L; // v3.15: a print went missing: make sure, in a minute
        long usual = FeedPlan.pace(!prints.isEmpty(), saving(c), waiting, next, System.currentTimeMillis());
        int fails = prefs(c).getInt(FAILS, 0);
        return fails > 0 ? Math.min(usual, FeedPlan.retry(fails, saving(c))) : usual; // v3.17
    }

    /** v3.17: Do not disturb is on and blocks alarm sounds: noted once each time (v3.18: it rings through it, so no warning). */
    private static void silentMode(Context c) {
        boolean was = Checks.mutedSince(c) > 0;
        if (!Checks.noteMuted(c) || was) return;
        Diary.add(c, "Do not disturb is on and blocks alarm sounds; Print alarm rings through it");
    }

    /** Android calls this at each check time. */
    public static class Tick extends BroadcastReceiver {
        @Override
        public void onReceive(Context c, Intent intent) {
            PendingResult done = goAsync();
            Context app = c.getApplicationContext();
            new Thread(() -> {
                try { silentMode(app); check(app); }
                finally { schedule(app, 0); done.finish(); }
            }, "feed").start();
        }
    }
}
