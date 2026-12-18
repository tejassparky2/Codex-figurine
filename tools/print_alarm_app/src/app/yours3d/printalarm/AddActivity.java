package app.yours3d.printalarm;

import android.app.Activity;
import android.app.TimePickerDialog;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.format.DateFormat;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;

import java.util.Calendar;
import java.util.Collections;
import java.util.Locale;
import java.util.Map;

/** Set or change an alarm by hand: wind the time from now on the spool, or a clock time, the two spools. */
public class AddActivity extends Activity {
    static final String EDIT = "edit"; // the id of the alarm to change
    private final Handler handler = new Handler(Looper.getMainLooper());
    private DialView dial;
    private AlarmBook.Entry old; // null = a new alarm
    private String from = "Red", to = "Black";
    private long exact; // a clock time; 0 = use the dial

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        setContentView(R.layout.add);
        Ui.edges(this, (View) findViewById(R.id.content).getParent(), findViewById(R.id.bottom));
        dial = findViewById(R.id.dial);
        dial.minutes(60);
        dial.onChange = () -> { exact = 0; showTime(); };
        String id = getIntent().getStringExtra(EDIT);
        if (id != null) {
            old = Alarms.book(this).get(id);
            if (old == null || old.waiting) { finish(); return; }
            fill(saved == null);
        }
        if (saved != null) {
            dial.minutes(saved.getInt("m"));
            from = saved.getString("from");
            to = saved.getString("to");
            exact = saved.getLong("exact");
        }
        findViewById(R.id.back).setOnClickListener(v -> finish());
        findViewById(R.id.clock).setOnClickListener(v -> pickClock());
        findViewById(R.id.less).setOnClickListener(v -> hours(-1));
        findViewById(R.id.more).setOnClickListener(v -> hours(1));
        findViewById(R.id.save).setOnClickListener(v -> save());
        spools(R.id.from_row, true);
        spools(R.id.to_row, false);
        show();
    }

    /** The alarm as it is now. first: not after a turn of the phone, then his own changes come back. */
    private void fill(boolean first) {
        ((TextView) findViewById(R.id.title)).setText(R.string.edit_alarm);
        ((TextView) findViewById(R.id.save)).setText(R.string.save_changes);
        Ui.show(findViewById(R.id.move_note), Alarms.book(this).hasLater(old));
        Ui.show(findViewById(R.id.swap_fields), old.swap.hasColours()); // a plain text: only its time
        if (!first) return;
        exact = old.at;
        dial.minutes((int) Math.max(0, (old.at - System.currentTimeMillis()) / 60_000));
        if (!old.swap.hasColours()) return;
        from = old.swap.from;
        to = old.swap.to;
        ((EditText) findViewById(R.id.job)).setText(old.swap.job);
        if (old.swap.layer > 0) ((EditText) findViewById(R.id.layer)).setText(String.valueOf(old.swap.layer));
    }

    /** The website may name a spool that is not in our list: then its own colour stays. */
    private int colour(String name) {
        if (old != null && name.equals(old.swap.from)) return old.swap.fromColour;
        if (old != null && name.equals(old.swap.to)) return old.swap.toColour;
        return Swap.SPOOLS.containsKey(name) ? Swap.SPOOLS.get(name) : Swap.UNKNOWN_COLOUR;
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putInt("m", dial.minutes());
        out.putString("from", from);
        out.putString("to", to);
        out.putLong("exact", exact);
    }

    @Override
    protected void onResume() { super.onResume(); tick(); }

    @Override
    protected void onPause() { super.onPause(); handler.removeCallbacksAndMessages(null); }

    private void tick() {
        showTime();
        handler.removeCallbacksAndMessages(null);
        handler.postDelayed(this::tick, 1_000);
    }

    private void hours(int by) {
        exact = 0;
        dial.minutes(dial.minutes() + by * 60);
        showTime();
    }

    private void spools(int rowId, boolean isFrom) {
        ViewGroup row = findViewById(rowId);
        for (Map.Entry<String, Integer> s : Swap.SPOOLS.entrySet()) {
            String name = s.getKey();
            View item = getLayoutInflater().inflate(R.layout.item_spool, row, false);
            ((SpoolView) item.findViewById(R.id.spool)).one(s.getValue(), 1);
            ((TextView) item.findViewById(R.id.name)).setText(name);
            item.setTag(name);
            item.setOnClickListener(v -> { if (isFrom) from = name; else to = name; show(); });
            row.addView(item);
        }
    }

    private void pickClock() {
        Calendar c = Calendar.getInstance();
        c.setTimeInMillis(at());
        new TimePickerDialog(this, (v, h, m) -> {
            Calendar t = Calendar.getInstance();
            t.set(Calendar.HOUR_OF_DAY, h);
            t.set(Calendar.MINUTE, m);
            t.set(Calendar.SECOND, 0);
            t.set(Calendar.MILLISECOND, 0);
            if (t.getTimeInMillis() <= System.currentTimeMillis()) t.add(Calendar.DAY_OF_YEAR, 1);
            dial.minutes((int) ((t.getTimeInMillis() - System.currentTimeMillis()) / 60_000));
            exact = t.getTimeInMillis();
            showTime();
        }, c.get(Calendar.HOUR_OF_DAY), c.get(Calendar.MINUTE), DateFormat.is24HourFormat(this)).show();
    }

    private long at() {
        return exact > 0 ? exact : System.currentTimeMillis() + dial.minutes() * 60_000L;
    }

    private void showTime() {
        long at = at();
        long min = exact > 0 ? Math.max(0, (at - System.currentTimeMillis() + 30_000) / 60_000) : dial.minutes();
        ((TextView) findViewById(R.id.dial_time)).setText(getString(R.string.dial_time, min / 60, min % 60));
        ((TextView) findViewById(R.id.rings_at)).setText(getString(R.string.two_parts, When.day(this, at), When.clock(this, at)));
    }

    private void show() {
        showTime();
        dial.colour(old != null && !old.swap.hasColours() ? old.swap.strand() : colour(from));
        select(R.id.from_row, from);
        select(R.id.to_row, to);
        ((TextView) findViewById(R.id.from_title)).setText(getString(R.string.take_out_name, from));
        ((TextView) findViewById(R.id.to_title)).setText(getString(R.string.put_in_name, to));
    }

    private void select(int rowId, String name) {
        ViewGroup row = findViewById(rowId);
        for (int i = 0; i < row.getChildCount(); i++) row.getChildAt(i).setSelected(name.equals(row.getChildAt(i).getTag()));
    }

    private void change(long at, Swap s) {
        boolean text = !old.swap.hasColours();
        boolean done = Alarms.edit(this, old.id, at, text ? old.text : s.text(), text ? old.swap : s);
        if (done) Feed.byHand(this, AlarmBook.group(old.id), true); // v3.6: the website's feed keeps his edit
        Toast.makeText(this, done ? getString(R.string.alarm_set, When.clock(this, at)) : getString(R.string.not_changed), Toast.LENGTH_LONG).show();
        finish();
    }

    private void save() {
        long now = System.currentTimeMillis(), at = at();
        boolean sameTime = old != null && at == old.at; // also right while it is snoozed
        if (!sameTime && at - now < 5_000) { Toast.makeText(this, R.string.pick_time, Toast.LENGTH_LONG).show(); return; }
        String name = LinkParser.clean(((EditText) findViewById(R.id.job)).getText().toString(), LinkParser.MAX_NAME);
        String l = ((EditText) findViewById(R.id.layer)).getText().toString();
        int layer = l.matches("[0-9]{1,6}") ? Integer.parseInt(l) : 0;
        Swap s = new Swap(name, from, colour(from), to, colour(to), layer);
        if (old != null) { change(at, s); return; }
        // the same name = the same print, so "Printing again" moves its later pauses
        String print = "hand-" + (name.isEmpty() ? String.valueOf(now) : Integer.toHexString(name.toLowerCase(Locale.ROOT).hashCode()));
        AlarmBook.Entry e = new AlarmBook.Entry(print + "/" + now, at, s.text(), s, now);
        if (!Alarms.hasRoom(this, Collections.singletonList(e))) { Toast.makeText(this, R.string.too_many, Toast.LENGTH_LONG).show(); return; }
        try {
            Alarms.set(this, e);
            Toast.makeText(this, getString(R.string.alarm_set, When.clock(this, at)), Toast.LENGTH_LONG).show();
            finish();
        } catch (SecurityException notAllowed) {
            Toast.makeText(this, R.string.p_exact_why, Toast.LENGTH_LONG).show();
        }
    }
}
