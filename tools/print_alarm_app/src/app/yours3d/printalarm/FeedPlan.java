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
 *  - a pause that was continued, or whose time is only a guess (sure=false: an earlier pause still waits),
 *    gets no alarm: it must never ring before the real pause (owner: "rang 9 min early");
 *  - the printer stopped (live.status paused) at its next pause before the alarm: ring now, once;
 *  - the finish only when its time is sure.
 */
final class FeedPlan {
    static final int MAX_PRINTS = 30;
    static final long RING_NOW_MS = 5_000;
    private static final Pattern PRINT_ID = Pattern.compile("[A-Za-z0-9][A-Za-z0-9._:-]{0,30}/[A-Za-z0-9][A-Za-z0-9._:-]{0,30}");
    private static final Pattern KEY = Pattern.compile("[A-Za-z0-9]{16,80}");

    static final class Pause {
        int n, layer;
        long at;
        boolean sure, continued;
        String out, in;
    }

    static final class Print {
        String id, name, report, status; // status: what the printer last said, or null
        long startedAt, finishAt;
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
            p.name = LinkParser.clean(Json.str(m, "name"), LinkParser.MAX_NAME);
            String report = Json.str(m, "report");
            p.report = report != null && KEY.matcher(report).matches() ? report : null;
            p.startedAt = Json.num(m, "startedAt", 0);
            Map<?, ?> live = Json.obj(m.get("live"));
            p.status = live == null ? null : Json.str(live, "status");
            List<?> pauses = Json.list(m.get("pauses"));
            if (pauses != null) for (Object x : pauses) {
                Map<?, ?> q = Json.obj(x);
                long n = Json.num(q, "n", 0), at = Json.num(q, "at", 0), layer = Json.num(q, "layer", 0);
                if (q == null || n < 1 || n > LinkParser.MAX_PAUSES || at <= 0) continue;
                Pause a = new Pause();
                a.n = (int) n;
                a.at = at;
                a.sure = Json.bool(q, "sure");
                a.continued = Json.num(q, "continued", 0) > 0;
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

    private static String spool(String s) {
        String c = LinkParser.clean(s == null ? "" : s.replace('|', ' ').replace('#', ' '), LinkParser.MAX_NAME);
        return c.isEmpty() ? "?" : c;
    }

    /** The plan link for one print, or null when it has no alarm to set now. `rung`: pauses that already rang. */
    static String link(Print p, String site, Set<String> rung, long now) {
        StringBuilder b = new StringBuilder(LinkParser.PREFIX).append("plan?id=").append(enc(p.id));
        if (!p.name.isEmpty()) b.append("&job=").append(enc(p.name.replace('|', ' ').replace('#', ' ')));
        if (p.startedAt > 0 && p.startedAt <= now) b.append("&start=").append(p.startedAt);
        if (site != null && p.report != null) b.append("&site=").append(enc(site)).append("&key=").append(p.report);
        Pause open = p.open();
        boolean any = false;
        for (Pause a : p.pauses) {
            if (a.continued || !a.sure) continue;
            long at = a.at;
            if (a == open && "paused".equals(p.status) && at <= now + RING_NOW_MS && !rung.contains(p.id + "/" + a.n)) at = now + RING_NOW_MS;
            if (at <= now) continue; // over: it rang already, or he swapped
            b.append("&p").append(a.n).append('=').append(enc(at + "|" + a.out + "|" + a.in + "|" + (a.layer > 0 ? a.layer : "")));
            any = true;
        }
        if (p.finishAt > now && p.finishSure) {
            String text = (p.name.isEmpty() ? "Print" : p.name) + " finished.";
            b.append("&end=").append(enc(p.finishAt + "|" + text));
            any = true;
        }
        return any ? b.toString() : null;
    }

    /** The finish of a print that left the feed rings now only if the printer itself was printing its last part. */
    static boolean finishedForReal(Print last) {
        return last != null && "printing".equals(last.status) && last.open() == null;
    }

    private static String enc(String s) {
        try {
            return URLEncoder.encode(s, "UTF-8");
        } catch (UnsupportedEncodingException e) {
            throw new IllegalStateException(e);
        }
    }
}
