package app.yours3d.printalarm;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * v3.3: what he tapped on a ringing alarm goes back to the website, so he does not have to tap it there too
 * (owner 2026-12-18: "i only do in print alarm not in website so take input from it").
 * Plain Java (tested on the PC); Reports.java does the sending on the phone.
 *
 * Only to the shop's own sites, only for prints whose link brought a key, and only these four words:
 *   stop   he is at the printer and swaps now (a finish: he takes the print off)
 *   later  he is out or cannot swap now, and does it when he is back
 *   again  "Printing again" after a pause
 *   done   "Done" after Later on a finish
 * POST https://<site>/api/print-alarm {"id":"saint/figure/1","event":"stop","at":1797529500000,"key":"..."}
 */
final class Report {
    static final Set<String> SITES = Collections.unmodifiableSet(new HashSet<>(Arrays.asList("yours3dindia.com", "sparky3dcraft.tech")));
    static final String PATH = "/api/print-alarm";
    private static final Pattern KEY = Pattern.compile("[A-Za-z0-9]{16,80}");
    static final Set<String> EVENTS = Collections.unmodifiableSet(new HashSet<>(Arrays.asList("stop", "later", "again", "done")));
    static final long KEEP_MS = 3L * 24 * 60 * 60_000; // the website refuses older taps too
    static final int MAX_WAITING = 50;
    static final int MAX_PRINTS = 30;

    /** Where one print's taps go. */
    static final class Target {
        final String site, key;
        Target(String site, String key) { this.site = site; this.key = key; }
    }

    /** One tap still to send. */
    static final class Item {
        final String id, event;
        final long at;
        Item(String id, String event, long at) { this.id = id; this.event = event; this.at = at; }
        String json(String key) {
            return "{\"id\":\"" + esc(id) + "\",\"event\":\"" + esc(event) + "\",\"at\":" + at + ",\"key\":\"" + esc(key) + "\"}";
        }
        @Override public boolean equals(Object o) {
            return o instanceof Item && ((Item) o).id.equals(id) && ((Item) o).event.equals(event) && ((Item) o).at == at;
        }
        @Override public int hashCode() { return id.hashCode() * 31 + event.hashCode() + Long.hashCode(at); }
    }

    private Report() {}

    /** From the link: site=yours3dindia.com&key=... Anything else is ignored, the alarms are still set. */
    static Target target(String site, String key) {
        if (site == null || key == null || !SITES.contains(site) || !KEY.matcher(key).matches()) return null;
        return new Target(site, key);
    }

    /** The word for the website. A finish has no "Printing again": that button says Done there. */
    static String event(boolean later, boolean resumed, boolean isEnd) {
        if (resumed) return isEnd ? "done" : "again";
        return later ? "later" : "stop";
    }

    /** Sent, or refused for good (a wrong key, a print that is over): drop it. Else try again later. */
    static boolean finished(int httpCode) {
        return httpCode >= 200 && httpCode < 500 && httpCode != 408 && httpCode != 429;
    }

    static String url(Target t) { return "https://" + t.site + PATH; }

    // --- saved as plain lines; ids and keys never hold a tab (LinkParser and target() check them)

    static String saveItems(List<Item> items) {
        StringBuilder b = new StringBuilder();
        for (Item i : items) b.append(i.id).append('\t').append(i.event).append('\t').append(i.at).append('\n');
        return b.toString();
    }

    /** Old taps (more than 3 days) and damaged lines are left out; at most the newest 50. */
    static List<Item> loadItems(String saved, long now) {
        List<Item> out = new ArrayList<>();
        for (String line : saved.split("\n")) {
            String[] f = line.split("\t", -1);
            if (f.length != 3 || !EVENTS.contains(f[1])) continue;
            try {
                long at = Long.parseLong(f[2]);
                if (now - at <= KEEP_MS) out.add(new Item(f[0], f[1], at));
            } catch (NumberFormatException e) {
                // skip it
            }
        }
        return out.size() > MAX_WAITING ? new ArrayList<>(out.subList(out.size() - MAX_WAITING, out.size())) : out;
    }

    static String saveTargets(Map<String, Target> t) {
        StringBuilder b = new StringBuilder();
        for (Map.Entry<String, Target> e : t.entrySet()) b.append(e.getKey()).append('\t').append(e.getValue().site).append('\t').append(e.getValue().key).append('\n');
        return b.toString();
    }

    static Map<String, Target> loadTargets(String saved) {
        Map<String, Target> out = new LinkedHashMap<>();
        for (String line : saved.split("\n")) {
            String[] f = line.split("\t", -1);
            Target t = f.length == 3 ? target(f[1], f[2]) : null;
            if (t != null) out.put(f[0], t);
        }
        return out;
    }

    /** A new link for this print: its target is the newest; only the last 30 prints are kept. */
    static void remember(Map<String, Target> all, String print, Target t) {
        all.remove(print);
        all.put(print, t);
        while (all.size() > MAX_PRINTS) all.remove(all.keySet().iterator().next());
    }

    private static String esc(String s) {
        StringBuilder b = new StringBuilder();
        for (char c : s.toCharArray()) {
            if (c == '"' || c == '\\') b.append('\\').append(c);
            else if (c < 0x20) b.append(String.format(Locale.ROOT, "\\u%04x", (int) c));
            else b.append(c);
        }
        return b.toString();
    }
}
