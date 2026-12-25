package app.yours3d.printalarm;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

/**
 * v3.21 (owner 2026-12-26: "Can't it check with printer instead of fixed time just as we get notifications from snapmaker
 * or bambu app when it pause or finish"): what a notification of a printer maker's own app means, and what that changes in
 * the plan from the website. Plain Java, tested on the PC; PrinterNews.java gets the notifications on the phone.
 */
final class Heard {
    static final String PAUSED = "paused", FINISHED = "finished";
    /** A notification counts this long; after that only the website's news and the set times. */
    static final long KEEP_MS = 10 * 60_000;
    /** The same word again within this time is the same stop. */
    static final long SAME_MS = 10 * 60_000, SAME_END_MS = 30 * 60_000;
    /** A pause may come this much before its planned time. Wider when the website has no fresh word of the printer (PC off).
     *  Anything earlier is not a swap: no ring. */
    static final long EARLY_MS = 8 * 60_000, EARLY_BLIND_MS = 25 * 60_000;
    /** "Finished" while the printer said a moment ago that this many layers are left: another print. */
    static final int LAYERS_LEFT = 40;

    private static final Pattern PAUSE = Pattern.compile("\\bpaus(e|ed|ing)\\b");
    /** v3.22 (owner 2026-12-26 "I want it to just run on swap pause finish not on print error or anything"): a stop with one of these words is a fault. */
    private static final Pattern FAULT = Pattern.compile("\\brun-?out\\b|\\b(run|ran|running) out\\b|\\bempty\\b|error|fail|fault|abnormal|warning|\\bjam|clog|tangl|detach|spaghetti|detected|collision|stuck|broken|overheat|\\bhms\\b|power (loss|outage|failure)|offline|disconnect");
    private static final Pattern NO_PAUSE = Pattern.compile("resum|\\bun-?paus|\\bcontinu(e|ed|ing) printing|no longer|will pause|to pause\\b");
    private static final Pattern END = Pattern.compile("\\b(completed|finished|succeeded|successful|successfully)\\b|\\bprint(ing)? (job |task )?(is |has been )?(complete|done)\\b");
    private static final Pattern ABOUT_PRINT = Pattern.compile("\\bprint(s|ing|ed)?\\b|\\bjob\\b|\\btask\\b");
    private static final Pattern NO_END = Pattern.compile("\\bnot\\b|unfinished|incomplete|\\bfail|cancel|\\bwill\\b|estimated|remaining|\\bleft\\b|firmware|update|upload|download|slic(e|ed|ing)|calibrat|level(l)?ing");

    static final class News {
        final String printer, kind;
        final long at;
        News(String printer, String kind, long at) { this.printer = printer; this.kind = kind; this.at = at; }
    }

    private Heard() {}

    /** "U1", "A1" or null: whose app this is, by its package or its name. */
    static String printer(String app) {
        String s = app == null ? "" : app.toLowerCase(Locale.ROOT);
        return s.contains("snapmaker") ? "U1" : s.contains("bambu") ? "A1" : null;
    }

    /** PAUSED, FINISHED or null. */
    static String kind(String text) {
        String s = text == null ? "" : text.toLowerCase(Locale.ROOT).replaceAll("\\s+", " ").trim();
        if (s.isEmpty() || s.length() > 400) return null;
        if (FAULT.matcher(s).find()) return null;
        if (PAUSE.matcher(s).find() && !NO_PAUSE.matcher(s).find()) return PAUSED;
        if (END.matcher(s).find() && ABOUT_PRINT.matcher(s).find() && !NO_END.matcher(s).find()) return FINISHED;
        return null;
    }

    /** The same stop told twice. */
    static boolean same(News before, String kind, long now) {
        return before != null && before.kind.equals(kind) && now - before.at < (kind.equals(FINISHED) ? SAME_END_MS : SAME_MS) && now >= before.at;
    }

    /**
     * The printer's own word put into the website's answer: the print then looks "paused" at its next pause, or "finished",
     * and everything else (one ring per swap, Stop, moving the later pauses) works as when the website says it.
     * Returns the prints that changed.
     */
    static List<FeedPlan.Print> apply(List<FeedPlan.Print> prints, News n, long now) {
        List<FeedPlan.Print> changed = new ArrayList<>();
        if (n == null || now - n.at > KEEP_MS || n.at > now) return changed;
        FeedPlan.Print best = null;
        for (FeedPlan.Print p : prints) if (fits(p, n, now) && (best == null || due(p, n) < due(best, n))) best = p;
        if (best == null) return changed;
        if (n.kind.equals(FINISHED)) best.status = "finished";
        else {
            FeedPlan.Pause a = best.open();
            best.status = "paused";
            best.layer = a.layer;
            best.liveAt = n.at;
            a.sure = true;
            a.at = Math.min(a.at, n.at);   // as the website does once it knows of the stop
        }
        changed.add(best);
        return changed;
    }

    /** No print of this printer is followed: its end rings with the plain words (a pause does not: it may be a fault). */
    static boolean nobody(List<FeedPlan.Print> prints, String printer) {
        for (FeedPlan.Print p : prints) if (printer.equalsIgnoreCase(p.printer) && !FeedPlan.ended(p)) return false;
        return true;
    }

    private static long due(FeedPlan.Print p, News n) {
        if (n.kind.equals(FINISHED)) return p.finishAt > 0 ? p.finishAt : Long.MAX_VALUE;
        return p.open().at;
    }

    private static boolean fits(FeedPlan.Print p, News n, long now) {
        if (!n.printer.equalsIgnoreCase(p.printer) || FeedPlan.ended(p)) return false;
        boolean fresh = p.liveAt > 0 && now - p.liveAt <= FeedPlan.STALE_MS;
        FeedPlan.Pause open = p.open();
        if (n.kind.equals(FINISHED)) return open == null && !(fresh && p.layers > 0 && p.layer > 0 && p.layer < p.layers - LAYERS_LEFT);
        if (open == null || FeedPlan.atPause(p.status, p.layer, open.layer)) return false; // no swap left, or the website says it already
        if ("paused".equals(p.status) && fresh) return false;                        // it stands somewhere else a moment ago: not a swap (3.21 stopped here for good, however old that news was)
        if ("printing".equals(p.status) && p.liveAt > n.at + 30_000) return false;    // it runs again
        if (p.layer > 0 && open.layer > 0 && p.layer > open.layer) return false;
        return n.at >= open.at - (fresh ? EARLY_MS : EARLY_BLIND_MS);
    }
}
