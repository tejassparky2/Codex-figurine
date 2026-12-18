package app.yours3d.printalarm;

import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.StandardCharsets;
import java.time.DateTimeException;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Pattern;

/**
 * Reads a link from the website. Anyone can make such a link, so everything is checked here.
 * Plain Java (no Android classes) so the tests run on a PC. Format: README.md.
 */
final class LinkParser {
    static final String PREFIX = "yours3dalarm://";
    static final int MAX_LINK = 2048;
    static final int MAX_TEXT = 120;
    static final int MAX_NAME = 30;
    static final int MAX_PAUSES = 20;
    static final long MAX_AHEAD_MS = 7L * 24 * 60 * 60 * 1000;
    private static final Pattern ID = Pattern.compile("[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}");

    static final class BadLink extends Exception {
        BadLink(String message) { super(message); }
    }

    enum Kind { SET, PLAN, CANCEL }

    static final class Link {
        final Kind kind;
        final String id;                      // the alarm, or the print for PLAN
        final List<AlarmBook.Entry> alarms;   // empty for CANCEL
        Report.Target report;                 // v3.3: where his taps on these alarms go; null = nowhere
        String live;                          // v3.6: key for the website's live print feed, or null
        Link(Kind kind, String id, List<AlarmBook.Entry> alarms) { this.kind = kind; this.id = id; this.alarms = alarms; }
        /** The print these alarms belong to, for the report. */
        String print() { return kind == Kind.PLAN ? id : AlarmBook.group(id); }
    }

    private LinkParser() {}

    static Link parse(String raw, long now) throws BadLink {
        if (raw == null || raw.isEmpty()) throw new BadLink("The link is empty.");
        if (raw.length() > MAX_LINK) throw new BadLink("The link is too long.");
        if (!raw.regionMatches(true, 0, PREFIX, 0, PREFIX.length())) throw new BadLink("This is not a print alarm link.");
        String rest = raw.substring(PREFIX.length());
        int hash = rest.indexOf('#');
        if (hash >= 0) rest = rest.substring(0, hash);
        int q = rest.indexOf('?');
        String action = q < 0 ? rest : rest.substring(0, q);
        if (action.endsWith("/")) action = action.substring(0, action.length() - 1);
        action = action.toLowerCase(Locale.ROOT);
        Map<String, String> p = params(q < 0 ? "" : rest.substring(q + 1));

        if (!action.equals("set") && !action.equals("plan") && !action.equals("cancel")) {
            throw new BadLink("The link does not say set, plan or cancel.");
        }
        String id = p.get("id");
        if (id == null || !ID.matcher(id).matches()) throw new BadLink("The link has no valid alarm id.");
        if (action.equals("cancel")) return new Link(Kind.CANCEL, id, Collections.emptyList());

        long since = now;
        if (p.containsKey("start")) since = Math.min(now, time(p.get("start"))); // only for the countdown picture
        Link link = action.equals("plan") ? plan(id, p, since, now) : one(id, p, since, now);
        link.report = Report.target(p.get("site"), p.get("key"));
        String live = p.get("live");
        link.live = link.report != null && live != null && live.matches("[A-Za-z0-9]{16,80}") ? live : null;
        return link;
    }

    private static Link one(String id, Map<String, String> p, long since, long now) throws BadLink {

        long at = time(p.get("at"));
        checkTime(at, now);
        Swap swap = Swap.NONE;
        String text = clean(p.get("text"), MAX_TEXT);
        if (p.containsKey("from") || p.containsKey("to")) {
            swap = swap(p.get("job"), p.get("from"), p.get("to"), p.get("layer"));
            if (text.isEmpty()) text = swap.text();
        } else if (id.endsWith(AlarmBook.END)) {
            swap = Swap.end(clean(p.get("job"), MAX_NAME), 0);
        } else if (!text.isEmpty()) {
            swap = Swap.fromText(text);
        }
        if (text.isEmpty()) throw new BadLink("The link has no alarm text.");
        return new Link(Kind.SET, id, Collections.singletonList(new AlarmBook.Entry(id, at, text, swap, since)));
    }

    /** plan?id=krishna/figure&job=Krishna&p1=TIME|Red#BB1D11|Black|378&p2=...&end=TIME|Krishna finished. Past times are skipped. */
    private static Link plan(String print, Map<String, String> p, long since, long now) throws BadLink {
        List<AlarmBook.Entry> list = new ArrayList<>();
        boolean any = false;
        int loaded = 0;
        for (int i = 1; i <= MAX_PAUSES; i++) {
            String value = p.get("p" + i);
            if (value == null) continue;
            any = true;
            String[] f = value.split("\\|", -1);
            if (f.length < 3 || f.length > 4) throw new BadLink("Pause " + i + " in the link is not valid.");
            long at = time(f[0]);
            Swap swap = swap(p.get("job"), f[1], f[2], f.length > 3 ? f[3] : "");
            loaded = swap.toColour;
            if (at <= now) continue;
            checkTime(at, now);
            String id = print + "/" + i;
            if (!ID.matcher(id).matches()) throw new BadLink("The link has no valid alarm id.");
            list.add(new AlarmBook.Entry(id, at, swap.text(), swap, since));
        }
        if (p.containsKey("end")) {
            any = true;
            String[] f = p.get("end").split("\\|", 2);
            long at = time(f[0]);
            String text = clean(f.length > 1 ? f[1] : "", MAX_TEXT), job = clean(p.get("job"), MAX_NAME), id = print + AlarmBook.END;
            if (text.isEmpty()) text = job.isEmpty() ? "Print finished" : job + " finished";
            if (!ID.matcher(id).matches()) throw new BadLink("The link has no valid alarm id.");
            if (at > now) {
                checkTime(at, now);
                list.add(new AlarmBook.Entry(id, at, text, Swap.end(job, loaded), since));
            }
        }
        if (!any) throw new BadLink("The link has no pauses.");
        if (list.isEmpty()) throw new BadLink("All pauses of this print have already passed.");
        return new Link(Kind.PLAN, print, list);
    }

    private static void checkTime(long at, long now) throws BadLink {
        if (at <= now) throw new BadLink("That time has already passed.");
        if (at - now > MAX_AHEAD_MS) throw new BadLink("That time is more than 7 days away.");
    }

    /** A spool is a name, or a name with its colour: Red#BB1D11. */
    private static Swap swap(String job, String from, String to, String layer) throws BadLink {
        String[] a = spool(from), b = spool(to);
        return new Swap(clean(job, MAX_NAME), a[0], Integer.parseInt(a[1]), b[0], Integer.parseInt(b[1]), number(layer, 999_999));
    }

    private static String[] spool(String s) throws BadLink {
        if (s == null) s = "";
        int hash = s.lastIndexOf('#');
        String name = clean(hash < 0 ? s : s.substring(0, hash), MAX_NAME);
        if (name.isEmpty()) throw new BadLink("The link does not name both colours.");
        int colour = Swap.colour(name);
        if (hash >= 0) {
            if (!s.substring(hash + 1).matches("[0-9A-Fa-f]{6}")) throw new BadLink("A colour in the link is not valid.");
            colour = Integer.parseInt(s.substring(hash + 1), 16);
        }
        return new String[] {name, String.valueOf(colour < 0 ? Swap.UNKNOWN_COLOUR : colour)};
    }

    private static int number(String s, int max) throws BadLink {
        if (s == null || s.isEmpty()) return 0;
        if (!s.matches("[0-9]{1,6}") || Integer.parseInt(s) > max) throw new BadLink("A number in the link is not valid.");
        return Integer.parseInt(s);
    }

    private static Map<String, String> params(String query) throws BadLink {
        Map<String, String> out = new HashMap<>();
        for (String pair : query.split("&")) {
            if (pair.isEmpty()) continue;
            int eq = pair.indexOf('=');
            String key = decode(eq < 0 ? pair : pair.substring(0, eq));
            String value = decode(eq < 0 ? "" : pair.substring(eq + 1));
            if (out.put(key, value) != null) throw new BadLink("The link says \"" + clean(key, MAX_NAME) + "\" twice.");
        }
        return out;
    }

    /** %XX and + (= space) as browsers write them; wrong codes are refused, not guessed. */
    static String decode(String s) throws BadLink {
        byte[] in = s.getBytes(StandardCharsets.UTF_8);
        byte[] out = new byte[in.length];
        int n = 0;
        for (int i = 0; i < in.length; i++) {
            if (in[i] == '%') {
                int hi = i + 2 < in.length ? Character.digit(in[i + 1], 16) : -1;
                int lo = i + 2 < in.length ? Character.digit(in[i + 2], 16) : -1;
                if (hi < 0 || lo < 0) throw new BadLink("The link is damaged.");
                out[n++] = (byte) (hi << 4 | lo);
                i += 2;
            } else {
                out[n++] = in[i] == '+' ? (byte) ' ' : in[i];
            }
        }
        try {
            return StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(out, 0, n)).toString();
        } catch (CharacterCodingException e) {
            throw new BadLink("The link is damaged.");
        }
    }

    /** Epoch milliseconds (13 digits), or ISO time WITH a zone: 2026-12-17T23:25:00+05:30. */
    private static long time(String s) throws BadLink {
        if (s == null || s.isEmpty()) throw new BadLink("The link has no time.");
        if (s.matches("[0-9]{13}")) return Long.parseLong(s);
        try {
            // an unescaped "+05:30" arrives as " 05:30"
            return OffsetDateTime.parse(s.replace(' ', '+')).toInstant().toEpochMilli();
        } catch (DateTimeException | ArithmeticException e) {
            throw new BadLink("The time in the link is not valid.");
        }
    }

    /** One line of plain text: no control or hidden direction characters, at most max letters. */
    static String clean(String s, int max) {
        if (s == null) return "";
        StringBuilder b = new StringBuilder();
        s.codePoints().forEach(c -> {
            int t = Character.getType(c);
            boolean joiner = c == 0x200C || c == 0x200D; // needed by Indian scripts
            boolean bad = t == Character.CONTROL || t == Character.SURROGATE || t == Character.PRIVATE_USE
                    || t == Character.UNASSIGNED || t == Character.LINE_SEPARATOR
                    || t == Character.PARAGRAPH_SEPARATOR || (t == Character.FORMAT && !joiner);
            b.appendCodePoint(bad || Character.isWhitespace(c) ? ' ' : c);
        });
        String r = b.toString().replaceAll(" +", " ").trim();
        if (r.codePointCount(0, r.length()) <= max) return r;
        return r.substring(0, r.offsetByCodePoints(0, max - 1)).trim() + "…";
    }
}
