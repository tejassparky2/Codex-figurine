package app.yours3d.printalarm;

import java.io.UnsupportedEncodingException;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * v3.6: the website's live print feed (GET /api/print-live) turned into alarms, so they follow the printer by
 * themselves (owner 2026-12-18: "whenever print starts pause and finish alarm goes straight to app ... without
 * much manual input"). Plain Java, tested on the PC; Feed.java does the network and the alarms on the phone.
 *
 * Each print becomes the same plan link the website's button gives, so every time, name and number goes
 * through LinkParser's checks. Rules:
 *  - a pause that was continued gets no alarm;
 *  - the printer stopped (live.status paused) at its next pause before the alarm: ring now, once;
 *  - v3.18 (owner 2026-12-24, internet off at night: "atlest it should run already set alarm"): the later pauses and
 *    the finish are set too, marked as a guess, so they ring with no internet; with internet the feed moves them, and
 *    a guess never rings while the pause before it is open (AlarmBook.fired).
 */
final class FeedPlan {
    static final int MAX_PRINTS = 30;
    static final long RING_NOW_MS = 5_000;
    /** v3.8: the printer's layer is up to 5 min old (the PC bridge reads the U1 every 5 min), so a pause more than
     *  this many layers ahead of it has not come yet (owner 2026-12-18: the boy's pause rang at layer 450 of 456). */
    static final int LAYERS_BEHIND = 3;
    /** A pause the printer has not reached although its time has come: look again this much later. */
    static final long HOLD_MS = 2 * 60_000;
    /**
     * v3.19 (owner 2026-12-24: "alarm ran 2 time"): on the last layers the website's time is up to a minute early. It rang
     * at layer 567 or 568 of 569, his Stop did not count yet, and it rang again at the real stop. While the printer has
     * just said (NEAR_FRESH_MS) that it still prints below the pause's layer, the ring waits, NEAR_HOLD_MS at a time.
     */
    static final long NEAR_HOLD_MS = 45_000, NEAR_FRESH_MS = 3 * 60_000;
    /** v3.18: a guess is never closer than this: the pause before it is still open. */
    static final long GUESS_HOLD_MS = 15 * 60_000;
    /** A print that leaves the feed this close to its last layer finished; further away it was cancelled. */
    static final int END_LAYERS = 10;
    /** A pause whose time passed this long ago, with no word that the printer stopped, is not rung any more. */
    static final long LATE_MS = 30 * 60_000;
    /**
     * v3.15 (review 2026-12-19): printer news older than this is not trusted, the pause rings by its time. STALE_MS
     * when the website says when the printer last spoke (live.at); STUCK_MS when "printing" shows the same layer.
     */
    static final long STALE_MS = 10 * 60_000, STUCK_MS = 15 * 60_000;
    private static final Pattern PRINT_ID = Pattern.compile("[A-Za-z0-9][A-Za-z0-9._:-]{0,30}/[A-Za-z0-9][A-Za-z0-9._:-]{0,30}");
    private static final Pattern KEY = Pattern.compile("[A-Za-z0-9]{16,80}");

    static final class Pause {
        int n, layer;
        long at;
        boolean sure, continued;
        long continuedAt;                 // v3.19: when the printer ran on, 0 = it has not (or not known)
        String out, in;
    }

    static final class Print {
        String id, name, report, status; // status: what the printer last said, or null
        String printer = "";              // v3.13: "U1", "A1"; "" = not given
        int layer, layers;                // what the printer last said, 0 = not known
        long startedAt, finishAt;
        long liveAt, movedAt;             // v3.15: when the printer last spoke (website), when its layer last changed (app)
        boolean finishSure;
        final List<Pause> pauses = new ArrayList<>();

        /** The next pause the printer has not passed yet, or null. */
        Pause open() {
            for (Pause p : pauses) if (!p.continued) return p;
            return null;
        }
    }

    private FeedPlan() {}

    /** The feed's answer. Throws on a broken answer; a print with an odd field is left out, the rest kept. */
    static List<Print> read(String body) throws Json.Bad {
        Map<?, ?> root = Json.obj(Json.parse(body));
        List<?> prints = root == null ? null : Json.list(root.get("prints"));
        if (prints == null) throw new Json.Bad("no print list");
        List<Print> out = new ArrayList<>();
        for (Object o : prints) {
            Map<?, ?> m = Json.obj(o);
            String id = Json.str(m, "id");
            if (m == null || id == null || !PRINT_ID.matcher(id).matches() || out.size() >= MAX_PRINTS) continue;
            Print p = new Print();
            p.id = id;
            p.name = label(LinkParser.clean(Json.str(m, "name"), 80), piece(id)); // v3.13: "Couple bust: Bride"
            p.printer = LinkParser.clean(Json.str(m, "printer"), 12);
            String report = Json.str(m, "report");
            p.report = report != null && KEY.matcher(report).matches() ? report : null;
            p.startedAt = Json.num(m, "startedAt", 0);
            Map<?, ?> live = Json.obj(m.get("live"));
            p.status = live == null ? null : Json.str(live, "status");
            p.liveAt = Json.num(live, "at", 0);
            long liveLayer = Json.num(live, "layer", 0), layers = Json.num(live, "layers", 0);
            p.layer = liveLayer > 0 && liveLayer <= 999_999 ? (int) liveLayer : 0;
            p.layers = layers > 0 && layers <= 999_999 ? (int) layers : 0;
            List<?> pauses = Json.list(m.get("pauses"));
            if (pauses != null) for (Object x : pauses) {
                Map<?, ?> q = Json.obj(x);
                long n = Json.num(q, "n", 0), at = Json.num(q, "at", 0), layer = Json.num(q, "layer", 0);
                if (q == null || n < 1 || n > LinkParser.MAX_PAUSES || at <= 0) continue;
                Pause a = new Pause();
                a.n = (int) n;
                a.at = at;
                a.sure = Json.bool(q, "sure");
                a.continuedAt = Json.num(q, "continued", 0);
                a.continued = a.continuedAt > 0;
                a.layer = layer > 0 && layer <= 999_999 ? (int) layer : 0;
                a.out = spool(Json.str(q, "out"));
                a.in = spool(Json.str(q, "in"));
                p.pauses.add(a);
            }
            Collections.sort(p.pauses, (x, y) -> Integer.compare(x.n, y.n));
            Map<?, ?> fin = Json.obj(m.get("finish"));
            p.finishAt = Json.num(fin, "at", 0);
            p.finishSure = Json.bool(fin, "sure");
            out.add(p);
        }
        return out;
    }

    /** v3.15: the printer's news is too old to hold a pause back (the bridge or the website stopped). */
    static boolean stale(Print p, long now) {
        // v3.16 (website session): the bridge sends progress only while printing, so a paused print's news ages
        // by design during a long wait: only "printing" news can be too old.
        if (!"printing".equals(p.status)) return false;
        if (p.liveAt > 0 && now - p.liveAt > STALE_MS) return true;
        return p.layer > 0 && p.movedAt > 0 && now - p.movedAt > STUCK_MS;
    }

    /** v3.13: the piece's name from its id ("couple-bust/bride" -> "Bride"); "" for a one-piece word like "figure". */
    static String piece(String id) {
        String key = id.substring(id.indexOf('/') + 1);
        if (!key.matches("[a-z][a-z0-9-]{1,30}") || key.matches("(figure|piece|model|print|main|part)(-?[0-9]+)?|p[0-9]+")) return "";
        StringBuilder b = new StringBuilder();
        for (String w : key.split("-+")) if (!w.isEmpty()) b.append(b.length() == 0 ? "" : " ").append(Character.toUpperCase(w.charAt(0))).append(w.substring(1));
        return b.toString();
    }

    /**
     * v3.13 (owner 2026-12-19: "Couple bust: Bride", not "Couple bust, glasses and saree": the groom may print on
     * the other printer): the job's short name and the piece, at most MAX_NAME letters.
     */
    static String label(String name, String piece) {
        if (piece.isEmpty() || name.toLowerCase(java.util.Locale.ROOT).contains(piece.toLowerCase(java.util.Locale.ROOT)))
            return LinkParser.clean(name, LinkParser.MAX_NAME);
        String job = name.split(",|\\(| - ", 2)[0].trim();
        int room = LinkParser.MAX_NAME - piece.length() - 2;
        if (job.isEmpty() || room < 4) return LinkParser.clean(piece, LinkParser.MAX_NAME);
        if (job.length() > room) job = job.substring(0, room - 1).trim() + "…";
        return job + ": " + piece;
    }

    // ---- v3.13: the last feed, kept for the main screen (whole plan, printer, progress)

    static String save(List<Print> prints) {
        StringBuilder b = new StringBuilder();
        for (Print p : prints) {
            b.append("P\t").append(p.id).append('\t').append(p.name).append('\t').append(p.printer).append('\t')
                    .append(p.status == null ? "" : p.status).append('\t').append(p.layer).append('\t').append(p.layers).append('\t')
                    .append(p.finishAt).append('\t').append(p.finishSure ? 1 : 0).append('\n');
            for (Pause a : p.pauses) {
                b.append("S\t").append(a.n).append('\t').append(a.at).append('\t').append(a.sure ? 1 : 0).append('\t')
                        .append(a.continued ? 1 : 0).append('\t').append(a.layer).append('\t').append(a.out).append('\t').append(a.in).append('\n');
            }
        }
        return b.toString();
    }

    static List<Print> load(String s) {
        List<Print> out = new ArrayList<>();
        Print p = null;
        for (String line : s.split("\n")) {
            String[] f = line.split("\t", -1);
            try {
                if (f.length == 9 && f[0].equals("P")) {
                    p = new Print();
                    p.id = f[1]; p.name = f[2]; p.printer = f[3]; p.status = f[4].isEmpty() ? null : f[4];
                    p.layer = Integer.parseInt(f[5]); p.layers = Integer.parseInt(f[6]);
                    p.finishAt = Long.parseLong(f[7]); p.finishSure = f[8].equals("1");
                    out.add(p);
                } else if (f.length == 8 && f[0].equals("S") && p != null) {
                    Pause a = new Pause();
                    a.n = Integer.parseInt(f[1]); a.at = Long.parseLong(f[2]); a.sure = f[3].equals("1"); a.continued = f[4].equals("1");
                    a.layer = Integer.parseInt(f[5]); a.out = f[6]; a.in = f[7];
                    p.pauses.add(a);
                }
            } catch (NumberFormatException bad) { /* skip a damaged line */ }
        }
        return out;
    }

    /** Progress in whole percent, or -1 when the printer did not say. */
    static int percent(Print p) {
        return p.layers > 0 && p.layer > 0 ? Math.min(100, p.layer * 100 / p.layers) : -1;
    }

    private static String spool(String s) {
        String c = LinkParser.clean(s == null ? "" : s.replace('|', ' ').replace('#', ' '), LinkParser.MAX_NAME);
        return c.isEmpty() ? "?" : c;
    }

    /** The plan link for one print, or null when it has no alarm to set now. `rung`: pauses that already rang. */
    static String link(Print p, String site, Set<String> rung, long now) { return link(p, site, rung, Collections.<String>emptySet(), now); }

    /** early: pauses he stopped before the printer got there; they ring again only once it really paused. */
    static String link(Print p, String site, Set<String> rung, Set<String> early, long now) {
        if (ended(p)) return null; // v3.11: finished or cancelled: Feed.check rings or clears it
        StringBuilder b = new StringBuilder(LinkParser.PREFIX).append("plan?id=").append(enc(p.id));
        if (!p.name.isEmpty()) b.append("&job=").append(enc(p.name.replace('|', ' ').replace('#', ' ')));
        if (p.startedAt > 0 && p.startedAt <= now) b.append("&start=").append(p.startedAt);
        if (site != null && p.report != null) b.append("&site=").append(enc(site)).append("&key=").append(p.report);
        Pause open = null;
        for (Pause a : p.pauses) if (!a.continued && !over(p, a, rung, now)) { open = a; break; }
        boolean any = false, fresh = !stale(p, now);
        String status = fresh ? p.status : null;   // v3.15: old printer news: ring by time
        int layer = fresh ? p.layer : 0;
        for (Pause a : p.pauses) {
            if (a.continued || over(p, a, rung, now)) continue;
            long at = a.at;
            boolean rang = rung.contains(p.id + "/" + a.n);
            if (!a.sure) {
                if (rang) continue;
                b.append("&p").append(a.n).append('=').append(enc(Math.max(at, now + GUESS_HOLD_MS) + "|" + a.out + "|" + a.in + "|" + (a.layer > 0 ? a.layer : "")));
                any = true;
                continue;
            }
            if (almost(p, a.layer, now)) {
                if (at <= now + NEAR_HOLD_MS) at = now + NEAR_HOLD_MS; // v3.19: a layer or two to go
            } else if (notThereYet(status, layer, a.layer) || (early.contains(p.id + "/" + a.n) && !stopCounts(status, layer, a.layer))) {
                if (at <= now + HOLD_MS) at = now + HOLD_MS;          // never before the printer gets there
            } else if (a == open && !rang && (atPause(status, layer, a.layer) || (at <= now + RING_NOW_MS && (at > now - LATE_MS || !fresh)))) {
                at = now + RING_NOW_MS;                               // it is there (or paused, or no fresh news): ring now
            }
            if (at <= now || (rang && at <= now + RING_NOW_MS)) continue; // over: it rang already, or he swapped
            b.append("&p").append(a.n).append('=').append(enc(at + "|" + a.out + "|" + a.in + "|" + (a.layer > 0 ? a.layer : "")));
            any = true;
        }
        // v3.20: a pause is still open: the end moves on with it, or "finished" rang at 01:17 while the lady stood at her pause since 20:22
        long end = p.finishAt > 0 && !p.finishSure && open != null ? Math.max(p.finishAt, now + GUESS_HOLD_MS) : p.finishAt;
        if (end > now) {
            String text = (p.name.isEmpty() ? "Print" : p.name) + " finished.";
            b.append("&end=").append(enc(end + "|" + text));
            any = true;
        }
        return any ? b.toString() : null;
    }

    /** v3.18: marks the alarms from link() whose time still depends on an earlier pause. */
    static void guesses(Print p, List<AlarmBook.Entry> alarms) {
        for (AlarmBook.Entry e : alarms) {
            if (e.isEnd()) e.guess = !p.finishSure;
            else for (Pause a : p.pauses) if (e.id.equals(p.id + "/" + a.n)) e.guess = !a.sure;
        }
    }

    /**
     * v3.10 (owner 2026-12-19: "only ask or send request few minutes before pause or finish to check if anything
     * change constant asking is no need"): when to read the feed next.
     *   nothing printing: every 15 min (to see a new print start), 30 min when saving battery;
     *   printing: every 15 min while the next pause or finish is far, every minute in its last 10 minutes
     *   (every 3 min when saving battery); a pause waiting for him: every 5 min, until the printer runs again.
     * nextDue: the soonest alarm of a followed print, 0 = none.
     */
    static long pace(boolean printing, boolean saving, boolean waiting, long nextDue, long now) {
        long far = saving ? 30 * 60_000L : 15 * 60_000L;
        if (!printing) return far;
        if (waiting) return saving ? 10 * 60_000L : 5 * 60_000L;
        if (nextDue <= 0) return far;
        long left = nextDue - now;
        if (left <= WINDOW_MS) return saving ? 3 * 60_000L : 60_000L;
        return Math.max(60_000L, Math.min(far, left - WINDOW_MS));
    }

    static final long WINDOW_MS = 10 * 60_000L;

    // ---- v3.17 (24 Dec 2026: the phone lost the website between two prints; the lady's 4 pauses never came, no warning)

    /** No good answer for this long: a loud warning, and once more every 3 hours while it lasts. */
    static final long WARN_MS = 15 * 60_000L, WARN_AGAIN_MS = 3 * 3_600_000L;
    /** A look that comes this much later than planned: the phone held the app back. */
    static final long HELD_MS = 25 * 60_000L;

    /** When to look again after `fails` looks in a row without a good answer (never later than the usual pace). */
    static long retry(int fails, boolean saving) {
        return (saving ? (fails <= 3 ? 3 : 10) : (fails <= 5 ? 2 : 5)) * 60_000L;
    }

    /**
     * Warn now? badSince: the first bad look (0 = fine); warned: the last warning (0 = never). off: the phone has no
     * internet at all (v3.18: he turns it off to sleep): no waiting, and only once.
     */
    static boolean warn(long badSince, long warned, long now, boolean off) {
        if (badSince <= 0) return false;
        if (off) return warned < badSince;
        return now - badSince >= WARN_MS && (warned < badSince || now - warned >= WARN_AGAIN_MS);
    }

    static final int WHY_HTTP = 0, WHY_NAME = 1, WHY_TIMEOUT = 2, WHY_SECURE = 3, WHY_CONNECT = 4, WHY_OTHER = 5;

    /** The kind of network error, for the plain words on the screen. */
    static int why(Throwable e) {
        if (e == null) return WHY_HTTP;
        String n = e.getClass().getName();
        if (n.contains("UnknownHost")) return WHY_NAME;
        if (n.contains("Timeout")) return WHY_TIMEOUT;
        if (n.contains("ssl") || n.contains("Cert")) return WHY_SECURE;
        if (n.contains("Connect") || n.contains("NoRoute") || n.contains("SocketException")) return WHY_CONNECT;
        return WHY_OTHER;
    }

    /** From..to nobody looked. Up all that time = the phone held this app (or the whole work side) back; else it was off. */
    static boolean held(long planned, long now, long bootedAt) {
        return planned > 0 && now - planned >= HELD_MS && bootedAt < planned;
    }

    /** v3.11: the website keeps a finished print 15 min with live.status "finished", a cancelled one with "cancelled". */
    static boolean finished(Print p) { return "finished".equals(p.status); }

    static boolean cancelled(Print p) { return "cancelled".equals(p.status); }

    static boolean ended(Print p) { return finished(p) || cancelled(p); }

    /**
     * v3.12 (owner 2026-12-19, via the website session): the printer stopped AT this pause: "paused" within
     * LAYERS_BEHIND layers of it (or a layer not known). A "paused" anywhere else is the U1 loading the new filament
     * by itself after a swap (tonight layer 476, the pause was 456): no ring, the alarms stay.
     */
    static boolean atPause(String status, int liveLayer, int pauseLayer) {
        return "paused".equals(status) && (liveLayer <= 0 || pauseLayer <= 0 || Math.abs(liveLayer - pauseLayer) <= LAYERS_BEHIND);
    }

    /** The printer is clearly not at this pause yet: printing (not paused) and more than LAYERS_BEHIND below its layer. */
    static boolean notThereYet(String status, int liveLayer, int pauseLayer) {
        return !atPause(status, liveLayer, pauseLayer) && liveLayer > 0 && pauseLayer > 0 && liveLayer < pauseLayer - LAYERS_BEHIND;
    }

    /** v3.19: the printer said a moment ago that it still prints, 1 to LAYERS_BEHIND layers below this pause. */
    static boolean almost(Print p, int pauseLayer, long now) {
        return "printing".equals(p.status) && p.layer > 0 && p.layer < pauseLayer && p.layer >= pauseLayer - LAYERS_BEHIND
                && p.liveAt > 0 && now - p.liveAt <= NEAR_FRESH_MS;
    }

    /** v3.8: Stop counts (and goes to the website) only once the printer really paused: "paused", or at or past the
     *  pause's layer. Before that Stop only quiets it; it rings again at the real pause. Unknown layers: it counts. */
    static boolean stopCounts(String status, int liveLayer, int pauseLayer) {
        return atPause(status, liveLayer, pauseLayer) || liveLayer <= 0 || pauseLayer <= 0 || liveLayer >= pauseLayer;
    }

    /**
     * v3.20 (owner 2026-12-25 "Today alarm ran 3 times for single swap twice make sure it won't happen"): what his Stop on a pause
     * means. SWAPPED: as before, swapped and printing again (the printer is past it, or nobody can tell: no news, old news, no
     * internet). HEARD: the printer stands at the pause, or is 1 to LAYERS_BEHIND layers before it: quiet, never rung again for this
     * pause; the printer itself tells when it runs on. AGAIN: it rang long before the pause (v3.8): it comes back at the real one.
     */
    static final int SWAPPED = 0, HEARD = 1, AGAIN = 2;

    static int stopMeans(Print last, int pauseLayer, boolean offline, long now) {
        if (last == null || last.status == null || offline || stale(last, now)) return SWAPPED;
        if (atPause(last.status, last.layer, pauseLayer)) return HEARD;
        if (stopCounts(last.status, last.layer, pauseLayer)) return SWAPPED;
        return last.layer >= pauseLayer - LAYERS_BEHIND ? HEARD : AGAIN;
    }

    /**
     * v3.20: this pause RANG, and the printer prints again past it: over, also when the website missed that it ran on. Never for a
     * pause that did not ring yet: the website may hold the layers of another file.
     */
    static boolean over(Print p, Pause a, Set<String> rung, long now) {
        return rung.contains(p.id + "/" + a.n) && "printing".equals(p.status) && p.layer > 0 && a.layer > 0 && p.layer > a.layer + 1 && !stale(p, now);
    }

    /** A print that left the feed: its finish rings now only if the printer was on its last layers (finished);
     *  further away it was cancelled, and its alarms just go. */
    static boolean finishedForReal(Print last) {
        if (last == null || last.open() != null || !"printing".equals(last.status)) return false;
        return last.layers <= 0 || last.layer >= last.layers - END_LAYERS;
    }

    private static String enc(String s) {
        try {
            return URLEncoder.encode(s, "UTF-8");
        } catch (UnsupportedEncodingException e) {
            throw new IllegalStateException(e);
        }
    }
}
