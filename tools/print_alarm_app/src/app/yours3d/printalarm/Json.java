package app.yours3d.printalarm;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * A small strict JSON reader for the website's print feed (v3.6). Plain Java, so it is tested on the PC.
 * Objects are Maps, arrays Lists, numbers Long or Double, plus String, Boolean and null. Anything odd is
 * refused, never guessed; size and depth are capped.
 */
final class Json {
    static final int MAX_CHARS = 300_000, MAX_DEPTH = 16;

    static final class Bad extends Exception {
        Bad(String why) { super(why); }
    }

    private final String s;
    private int i;

    private Json(String s) { this.s = s; }

    static Object parse(String text) throws Bad {
        if (text == null) throw new Bad("no answer");
        if (text.length() > MAX_CHARS) throw new Bad("answer too big");
        Json j = new Json(text);
        Object v = j.value(0);
        j.space();
        if (j.i != text.length()) throw new Bad("extra text");
        return v;
    }

    private void space() {
        while (i < s.length() && (s.charAt(i) == ' ' || s.charAt(i) == '\n' || s.charAt(i) == '\r' || s.charAt(i) == '\t')) i++;
    }

    private Object value(int depth) throws Bad {
        if (depth > MAX_DEPTH) throw new Bad("too deep");
        space();
        if (i >= s.length()) throw new Bad("cut off");
        char c = s.charAt(i);
        if (c == '{') return object(depth);
        if (c == '[') return array(depth);
        if (c == '"') return string();
        if (s.startsWith("true", i)) { i += 4; return Boolean.TRUE; }
        if (s.startsWith("false", i)) { i += 5; return Boolean.FALSE; }
        if (s.startsWith("null", i)) { i += 4; return null; }
        if (c == '-' || (c >= '0' && c <= '9')) return number();
        throw new Bad("unexpected " + c);
    }

    private Map<String, Object> object(int depth) throws Bad {
        Map<String, Object> m = new LinkedHashMap<>();
        i++;
        space();
        if (i < s.length() && s.charAt(i) == '}') { i++; return m; }
        while (true) {
            space();
            if (i >= s.length() || s.charAt(i) != '"') throw new Bad("expected a name");
            String k = string();
            space();
            if (i >= s.length() || s.charAt(i) != ':') throw new Bad("expected :");
            i++;
            if (m.put(k, value(depth + 1)) != null) throw new Bad("a name twice");
            space();
            if (i >= s.length()) throw new Bad("cut off");
            if (s.charAt(i) == ',') { i++; continue; }
            if (s.charAt(i) == '}') { i++; return m; }
            throw new Bad("expected , or }");
        }
    }

    private List<Object> array(int depth) throws Bad {
        List<Object> l = new ArrayList<>();
        i++;
        space();
        if (i < s.length() && s.charAt(i) == ']') { i++; return l; }
        while (true) {
            l.add(value(depth + 1));
            space();
            if (i >= s.length()) throw new Bad("cut off");
            if (s.charAt(i) == ',') { i++; continue; }
            if (s.charAt(i) == ']') { i++; return l; }
            throw new Bad("expected , or ]");
        }
    }

    private String string() throws Bad {
        StringBuilder b = new StringBuilder();
        i++;
        while (true) {
            if (i >= s.length()) throw new Bad("cut off");
            char c = s.charAt(i++);
            if (c == '"') return b.toString();
            if (c < 0x20) throw new Bad("control character");
            if (c != '\\') { b.append(c); continue; }
            if (i >= s.length()) throw new Bad("cut off");
            char e = s.charAt(i++);
            switch (e) {
                case '"': case '\\': case '/': b.append(e); break;
                case 'b': b.append('\b'); break;
                case 'f': b.append('\f'); break;
                case 'n': b.append('\n'); break;
                case 'r': b.append('\r'); break;
                case 't': b.append('\t'); break;
                case 'u':
                    if (i + 4 > s.length()) throw new Bad("cut off");
                    int code = 0;
                    for (int k = 0; k < 4; k++) {
                        int d = Character.digit(s.charAt(i++), 16);
                        if (d < 0) throw new Bad("bad \\u");
                        code = code * 16 + d;
                    }
                    b.append((char) code);
                    break;
                default: throw new Bad("bad escape");
            }
        }
    }

    private Object number() throws Bad {
        int start = i;
        if (s.charAt(i) == '-') i++;
        while (i < s.length() && "0123456789.eE+-".indexOf(s.charAt(i)) >= 0) i++;
        String n = s.substring(start, i);
        if (n.length() > 24) throw new Bad("number too long");
        try {
            if (n.matches("-?(0|[1-9][0-9]{0,17})")) return Long.parseLong(n);
            if (n.matches("-?(0|[1-9][0-9]*)(\\.[0-9]+)?([eE][+-]?[0-9]+)?")) return Double.parseDouble(n);
        } catch (NumberFormatException e) {
            throw new Bad("bad number");
        }
        throw new Bad("bad number");
    }

    // ---- reading helpers: wrong types give the default, so one odd field never breaks the rest

    static Map<?, ?> obj(Object o) { return o instanceof Map ? (Map<?, ?>) o : null; }

    static List<?> list(Object o) { return o instanceof List ? (List<?>) o : null; }

    static String str(Map<?, ?> m, String k) {
        Object v = m == null ? null : m.get(k);
        return v instanceof String ? (String) v : null;
    }

    static long num(Map<?, ?> m, String k, long otherwise) {
        Object v = m == null ? null : m.get(k);
        if (v instanceof Long) return (Long) v;
        if (v instanceof Double && !((Double) v).isNaN() && Math.abs((Double) v) < 9e15) return Math.round((Double) v);
        return otherwise;
    }

    static boolean bool(Map<?, ?> m, String k) {
        Object v = m == null ? null : m.get(k);
        return Boolean.TRUE.equals(v);
    }
}
