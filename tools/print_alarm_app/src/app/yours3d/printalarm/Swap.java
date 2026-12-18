package app.yours3d.printalarm;

import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** One colour change: which print, which layer, which spool out, which spool in. Plain Java, tested on a PC.
 *  Owner, 2026-12-17: never a toolhead number (he maps the colours in the slicer), and only the pause layer, not the total. */
final class Swap {
    static final int UNKNOWN_COLOUR = 0x8A8F99;
    static final Swap NONE = new Swap("", "", 0, "", 0, 0);

    /** The owner's spools (docs/filament_seed.json). Colours are for the screen only. */
    static final Map<String, Integer> SPOOLS = new LinkedHashMap<>();
    static {
        SPOOLS.put("Black", 0x0E0E10);
        SPOOLS.put("Pure White", 0xFFFFFF);
        SPOOLS.put("Red", 0xBB1D11);
        SPOOLS.put("Yellow", 0xFFCC33);
        SPOOLS.put("Apricot", 0xE6BAA8);
        SPOOLS.put("Matte Beige", 0xB79A77);
        SPOOLS.put("Light Beige", 0xD7CAAB);
        SPOOLS.put("Dark Brown", 0x4C2C21);
        SPOOLS.put("Rust Copper", 0x8D4931);
        SPOOLS.put("Simply Silver", 0x8C979D);
        SPOOLS.put("Silk Gold", 0xEFC13A);
        SPOOLS.put("Orange", 0xF07A1E); // owner 2026-12-19: "Normal orange not yellow" (was #F9A800 yellow, then #D67842 terracotta)
        SPOOLS.put("Imperial Red", 0x6E0B05);
        SPOOLS.put("Pink", 0xF1B3C0);
        SPOOLS.put("Purple", 0x854C83);
        SPOOLS.put("Royal Blue", 0x01387B);
        SPOOLS.put("Bright Blue", 0x1E6FE0);
        SPOOLS.put("Light Blue", 0x7FB2E5);
        SPOOLS.put("Grass Green", 0x00B51B);
        SPOOLS.put("Dark Green", 0x1F5B34);
        SPOOLS.put("Cool White", 0xEEF3F8);
        SPOOLS.put("Traffic Red", 0xC1121C);
        SPOOLS.put("Silk Molten Gold", 0xD9A441);
        SPOOLS.put("Beige Brown", 0x9A7B5B);
    }
    /** Short words, so "Yellow to White" also gets its colours. */
    private static final String[][] SHORT = {
        {"maroon", "Imperial Red"}, {"skin", "Apricot"}, {"white", "Pure White"}, {"beige", "Matte Beige"},
        {"brown", "Dark Brown"}, {"copper", "Rust Copper"}, {"silver", "Simply Silver"}, {"grey", "Simply Silver"},
        {"gold", "Silk Gold"}, {"blue", "Royal Blue"}, {"green", "Grass Green"}, {"black", "Black"}, {"red", "Red"},
        {"yellow", "Yellow"}, {"orange", "Orange"}, {"pink", "Pink"}, {"purple", "Purple"},
    };
    private static final Pattern TEXT = Pattern.compile(
            "^(?:([^:]{1,40}):\\s*)?(?:pause \\d+[,:]?\\s*)?([^,:]{2,30}?) to ([^,:]{2,30}?)(?:\\s*,.*|\\s+[Ll]\\s*:.*)?$", Pattern.CASE_INSENSITIVE);
    private static final Pattern HEAD = Pattern.compile("[,;]?\\s*\\b(?:tool\\s?)?head\\s?\\d{1,2}\\b", Pattern.CASE_INSENSITIVE);
    private static final Pattern TOTAL = Pattern.compile("\\b(layer\\s\\d{1,6})\\s?(?:of|/)\\s?\\d{1,6}\\b", Pattern.CASE_INSENSITIVE);
    private static final Pattern LAYER = Pattern.compile("\\b(?:layer|L\\s*:)\\s*(\\d{1,6})", Pattern.CASE_INSENSITIVE);

    final String job, from, to;
    final int fromColour, toColour; // 0xRRGGBB
    final int layer;                // 0 = not given

    Swap(String job, String from, int fromColour, String to, int toColour, int layer) {
        this.job = job; this.from = from; this.fromColour = fromColour; this.to = to; this.toColour = toColour;
        this.layer = layer;
    }

    /** The end of a print: no swap. colour: the filament that is loaded then, 0 = not known. */
    static Swap end(String job, int colour) { return new Swap(job, "", colour, "", 0, 0); }

    /** The filament that runs until this moment, for the pictures. */
    int strand() { return fromColour != 0 ? fromColour : UNKNOWN_COLOUR; }

    boolean hasColours() { return !from.isEmpty() && !to.isEmpty(); }

    /** The colour of a spool name, or -1. */
    static int colour(String name) {
        String n = name.toLowerCase(Locale.ROOT).trim();
        for (Map.Entry<String, Integer> e : SPOOLS.entrySet()) if (e.getKey().toLowerCase(Locale.ROOT).equals(n)) return e.getValue();
        for (Map.Entry<String, Integer> e : SPOOLS.entrySet()) if (n.contains(e.getKey().toLowerCase(Locale.ROOT)) && e.getKey().contains(" ")) return e.getValue();
        for (String[] s : SHORT) if ((" " + n + " ").contains(" " + s[0] + " ")) return SPOOLS.get(s[1]);
        return -1;
    }

    /** Reads "Saint: Red to Black, layer 397". Colours only when both names are known spools. */
    static Swap fromText(String text) {
        Matcher l = LAYER.matcher(text);
        int layer = l.find() ? Integer.parseInt(l.group(1)) : 0;
        Matcher m = TEXT.matcher(text);
        if (m.matches() && colour(m.group(2)) >= 0 && colour(m.group(3)) >= 0) {
            String from = m.group(2).trim(), to = m.group(3).trim();
            return new Swap(m.group(1) == null ? "" : m.group(1).trim(), from, colour(from), to, colour(to), layer);
        }
        return new Swap("", "", 0, "", 0, layer);
    }

    /** Takes ", head 3" and " of 479" out of a text, whoever wrote it. */
    static String plain(String text) {
        String t = TOTAL.matcher(HEAD.matcher(text).replaceAll("")).replaceAll("$1").replaceAll("^[,;:\\s]+", "").trim();
        return t.isEmpty() ? text : t;
    }

    /** "Saint: Red to Black, layer 397" */
    String text() {
        StringBuilder b = new StringBuilder();
        if (!job.isEmpty()) b.append(job).append(job.contains(":") ? " · " : ": "); // "Couple bust: Bride · Orange to Pure White"
        b.append(from).append(" to ").append(to);
        if (layer > 0) b.append(", layer ").append(layer);
        return b.toString();
    }

    /** "Layer 397", or "" */
    String place() { return layer > 0 ? "Layer " + layer : ""; }

    /** What the voice says. */
    String spoken() {
        return "Take out " + from + ". Put in " + to + ".";
    }

    /** True when black letters read better than white ones on this colour (WCAG luminance). */
    static boolean isLight(int rgb) {
        double l = 0.2126 * lin(rgb >> 16 & 255) + 0.7152 * lin(rgb >> 8 & 255) + 0.0722 * lin(rgb & 255);
        return l > 0.179;
    }

    private static double lin(int c) {
        double v = c / 255.0;
        return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    }
}
