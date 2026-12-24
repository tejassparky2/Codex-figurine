package app.yours3d.printalarm;
import java.util.*;
/** End of a print with no pause, 1000 made-up nights: the app's own rules (FeedPlan.pace / link, AlarmBook) against what the PC sends (whole slicer minutes, looks every minute near the end). */
public class FinishSim {
    static final long S = 1000L, M = 60*S; static final String ID = "scarf-lady/dog";
    /** ms after the end at which it rings; Long.MAX = never. doze = shortest time between two looks of a sleeping phone. */
    static long run(long end, boolean saving, long doze, long floor, Random r) throws Exception {
        double v = .966, frac = r.nextDouble(); long extra = (10 + r.nextInt(20))*S;
        AlarmBook b = new AlarmBook(); Set<String> rang = new HashSet<>(); FeedPlan.Print last = null; boolean miss = false;
        long now = end - 3*60*M - r.nextInt((int)(30*M));
        while (now < end + 90*M) {
            FeedPlan.Print p = new FeedPlan.Print(); p.id = ID; p.name = "Dog"; p.layers = 880; p.startedAt = end - 517*M; p.liveAt = now - 20*S;
            boolean gone = now > end + 15*M, more = false;
            if (gone) { if (last != null) { if (!miss) { miss = true; more = true; } else { b.left(ID, rang, FeedPlan.finishedForReal(last), now); last = null; miss = false; } } }
            else if (now > end + 3*S) { p.status = "finished"; p.layer = 880; b.left(ID, rang, true, now); String id = ID + AlarmBook.END;
                if (b.get(id) == null && !rang.contains(id)) b.set(new AlarmBook.Entry(id, now + FeedPlan.RING_NOW_MS, "Dog finished.", Swap.end("Dog", 0), now), now); last = p; }
            else { long sent = now - r.nextInt(50)*S; double leftMin = Math.max(0, (end - extra - sent) / (M*v)); long whole = (long) Math.ceil(leftMin - frac);
                p.status = "printing"; p.layer = whole <= 0 ? 877 : 860; p.finishSure = true; p.finishAt = Math.max(sent + (long)(Math.max(0, whole)*M*v), floor > 0 ? sent + floor : 0);
                String link = FeedPlan.link(p, null, rang, now); List<AlarmBook.Entry> want = link == null ? Collections.<AlarmBook.Entry>emptyList() : LinkParser.parse(link, now).alarms;
                b.follow(ID, want, rang, true, now); last = p; }
            long due = b.coming().isEmpty() ? 0 : b.coming().get(0).due();
            long next = now + S + Math.max(doze, miss ? M : FeedPlan.pace(last != null, saving, false, due, now));
            if (due > 0 && due <= next) return due - end;
            now = next;
        }
        return Long.MAX_VALUE;
    }
    public static void main(String[] a) throws Exception {
        long end = (System.currentTimeMillis()/M + 600)*M; String[] who = {"normal, 1 min looks", "phone asleep, a look per 9 min", "battery saving", "battery saving + asleep"};
        for (long floor : new long[] {0, 2*M}) { System.out.println(floor == 0 ? "AS IT IS" : "WITH THE FIX");
            for (int k = 0; k < 4; k++) { Random r = new Random(7); int never = 0, late = 0, early = 0, n = 2000; long worst = 0, first = 0;
                for (int i = 0; i < n; i++) { long t = run(end, k >= 2, k % 2 == 1 ? 9*M : 0, floor, r); if (t == Long.MAX_VALUE) never++; else { if (t > 5*M) late++; if (t < -3*M) early++; worst = Math.max(worst, t); first = Math.min(first, t); } }
                System.out.printf("  %-32s never %4.1f %%   over 5 min late %4.1f %%   earliest %.1f min  latest %.1f min%n", who[k], 100.*never/n, 100.*late/n, first/(double)M, worst/(double)M); } }
    }
}
