package app.yours3d.printalarm;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.os.BatteryManager;
import android.os.PowerManager;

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
            CHECKED = "checked", RESULT = "result", COUNT = "count", SLOW = "slow", EARLY = "early", PLAN = "plan", MISS = "miss", LAST_OK = "last_ok";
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
        int[] code = {-1};
        String body = get("https://" + site + "/api/print-live?key=" + key, code, timeout);
        apply(c, site, started, body, code[0]);
    }

    private static synchronized void apply(Context c, String site, long started, String body, int http) {
        SharedPreferences p = prefs(c);
        if (p.getLong(CHECKED, 0) > started) return; // a newer look already answered
        long now = System.currentTimeMillis();
        int[] code = {http};
        if (body == null || code[0] != 200) {
            p.edit().putInt(RESULT, code[0] == 403 || code[0] == 429 ? REFUSED : NO_NET).putLong(CHECKED, now).commit();
            return;
        }
        List<FeedPlan.Print> prints;
        try {
            prints = FeedPlan.read(body);
        } catch (Json.Bad e) {
            p.edit().putInt(RESULT, BROKEN).putLong(CHECKED, now).commit();
            return;
        }
        Set<String> rang = set(c, RANG), hand = set(c, HAND), miss = set(c, MISS);
        Map<String, FeedPlan.Print> last = loadFollowed(p.getString(FOLLOWED, ""));
        Map<String, FeedPlan.Print> seen = new HashMap<>();
        for (FeedPlan.Print print : prints) {
            seen.put(print.id, print);
            miss.remove(print.id);
            FeedPlan.Print before = last.get(print.id); // v3.15: when the layer last changed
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
            String link = FeedPlan.link(print, site, rang, set(c, EARLY), now);
            List<AlarmBook.Entry> want = Collections.emptyList();
            if (link != null) {
                try {
                    LinkParser.Link l = LinkParser.parse(link, now);
                    want = l.alarms;
                    if (l.report != null) Reports.remember(c, l.print(), l.report);
                } catch (LinkParser.BadLink bad) {
                    continue; // this print's times do not pass the link checks: leave its alarms as they are
                }
            }
            try {
                Alarms.follow(c, print.id, want, rang, !hand.contains(print.id));
            } catch (SecurityException notAllowed) { /* "Alarms & reminders" off: the app's checks say so */ }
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
        p.edit().putString(PLAN, FeedPlan.save(prints)).putString(FOLLOWED, saveFollowed(seen.values())).putString(MISS, String.join("\n", miss))
                .putInt(RESULT, OK).putInt(COUNT, seen.size()).putLong(CHECKED, now).putLong(LAST_OK, now).commit();
    }

    /** The answer (at most what Json takes), or null; code[0] = HTTP code or -1. */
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
        if (level(c) > 0) return c.getString(R.string.feed_lost, When.about(System.currentTimeMillis() - ok));
        switch (p.getInt(RESULT, OK)) {
            case REFUSED: return c.getString(R.string.feed_refused);
            case NO_NET: return c.getString(R.string.feed_no_net, ago);
            case BROKEN: return c.getString(R.string.feed_broken, ago);
            default:
                int n = p.getInt(COUNT, 0);
                if (n == 0) return c.getString(R.string.feed_none, ago);
                String s = c.getResources().getQuantityString(R.plurals.feed_following, n, n, ago);
                return saving(c) ? s + c.getString(R.string.feed_saving) : s;
        }
    }

    /** v3.15: 0 = fine, 1 = no good answer for 30 min (amber), 2 = for an hour (red). Only while it follows prints. */
    static int level(Context c) {
        SharedPreferences p = prefs(c);
        long ok = p.getLong(LAST_OK, 0);
        if (!known(c) || !on(c) || ok == 0 || p.getInt(COUNT, 0) == 0) return 0;
        long gone = System.currentTimeMillis() - ok;
        return gone > RED_MS ? 2 : gone > AMBER_MS ? 1 : 0;
    }

    /** v3.15: he deleted this alarm: the feed does not set it again. */
    static void deleted(Context c, String id) { rang(c, id); }

    /** Next check: in `in` ms, or the usual pace when in is 0; -1 = stop. */
    static void schedule(Context c, long in) {
        AlarmManager am = c.getSystemService(AlarmManager.class);
        PendingIntent pi = PendingIntent.getBroadcast(c, 0, new Intent(c, Tick.class), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        if (in < 0 || !known(c) || !on(c)) { am.cancel(pi); return; }
        if (in == 0) in = nextLook(c);
        long at = System.currentTimeMillis() + in;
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
        for (AlarmBook.Entry e : b.waiting()) waiting |= prints.contains(e.group());
        long next = 0;
        for (AlarmBook.Entry e : b.coming()) {
            if (!prints.contains(e.group())) continue;
            next = next == 0 ? e.due() : Math.min(next, e.due());
        }
        if (!set(c, MISS).isEmpty()) return 60_000L; // v3.15: a print went missing: make sure, in a minute
        return FeedPlan.pace(!prints.isEmpty(), saving(c), waiting, next, System.currentTimeMillis());
    }

    /** Android calls this at each check time. */
    public static class Tick extends BroadcastReceiver {
        @Override
        public void onReceive(Context c, Intent intent) {
            PendingResult done = goAsync();
            Context app = c.getApplicationContext();
            new Thread(() -> {
                try { check(app); }
                finally { schedule(app, 0); done.finish(); }
            }, "feed").start();
        }
    }
}
