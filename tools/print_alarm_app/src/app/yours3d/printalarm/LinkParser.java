package app.yours3d.printalarm;

import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.StandardCharsets;
import java.time.DateTimeException;
import java.time.OffsetDateTime;
import java.util.HashMap;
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
    static final long MAX_AHEAD_MS = 7L * 24 * 60 * 60 * 1000;
    private static final Pattern ID = Pattern.compile("[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}");

    static final class BadLink extends Exception {
        BadLink(String message) { super(message); }
    }

    static final class Link {
        final boolean cancel;
        final String id;
        final long at;
        final String text;
        Link(boolean cancel, String id, long at, String text) {
            this.cancel = cancel; this.id = id; this.at = at; this.text = text;
        }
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

        if (!action.equals("set") && !action.equals("cancel")) throw new BadLink("The link does not say set or cancel.");
        String id = p.get("id");
        if (id == null || !ID.matcher(id).matches()) throw new BadLink("The link has no valid alarm id.");
        if (action.equals("cancel")) return new Link(true, id, 0, "");

        long at = time(p.get("at"));
        if (at <= now) throw new BadLink("That time has already passed.");
        if (at - now > MAX_AHEAD_MS) throw new BadLink("That time is more than 7 days away.");
        String text = clean(p.get("text"));
        if (text.isEmpty()) throw new BadLink("The link has no alarm text.");
        return new Link(false, id, at, text);
    }

    private static Map<String, String> params(String query) throws BadLink {
        Map<String, String> out = new HashMap<>();
        for (String pair : query.split("&")) {
            if (pair.isEmpty()) continue;
            int eq = pair.indexOf('=');
            String key = decode(eq < 0 ? pair : pair.substring(0, eq));
            String value = decode(eq < 0 ? "" : pair.substring(eq + 1));
            if (out.put(key, value) != null) throw new BadLink("The link says \"" + clean(key) + "\" twice.");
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

    /** One line of plain text: no control or hidden direction characters, at most MAX_TEXT. */
    static String clean(String s) {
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
        if (r.codePointCount(0, r.length()) <= MAX_TEXT) return r;
        return r.substring(0, r.offsetByCodePoints(0, MAX_TEXT - 1)).trim() + "…";
    }
}
