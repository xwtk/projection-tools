package epp.ev;

import com.google.android.projection.protocol.SensorSource;

import java.util.Arrays;

/** The battery level Android Auto apps read: which cars offer the fuel sensor, and what it is sent. Run: README.md */
public class AaLevelTest {
    static int fails;

    static void check(String what, Object want, Object got) {
        boolean ok = want.equals(got);
        if (!ok) fails++;
        System.out.println((ok ? "ok   " : "FAIL ") + what + (ok ? "" : ": " + got));
    }

    static Car car(int engine) {
        return new Car(engine, "", 38700, "USA");
    }

    static String offered(int engine, int... sensors) {
        return Arrays.toString(Aa.offer(sensors, car(engine)));
    }

    /** the head unit's sensor source: what it was sent, and which report fails */
    static final class Fake extends SensorSource {
        final StringBuilder got = new StringBuilder();
        String fails = "";

        @Override
        public void reportDiagnosticsData(byte[] b) {
            if (fails.equals("model")) throw new IllegalStateException();
            got.append("model;");
        }

        @Override
        protected void fuel(boolean hasLevel, int level, boolean hasRange, int range, boolean hasLow, boolean low) {
            if (fails.equals("level")) throw new UnsatisfiedLinkError();
            got.append((hasLevel ? level + " % " : "") + (hasRange ? range + " km " : "") + (hasLow ? "low=" + low : "") + ";");
        }
    }

    /** a Snapshot's values: battery in thousandths of a percent, range in km, low battery */
    static int[] values(int soc, int km, int low) {
        return new int[]{0, 77400, 0, soc, km, low, 0, 1, 0};
    }

    static String level(int soc, int km, int low) throws Exception {
        Fake f = new Fake();
        Aa.sendLevel(f, values(soc, km, low));
        return f.got.toString();
    }

    public static void main(String[] a) throws Exception {
        check("model: an EV that gave its capacity", true, Aa.model(car(Car.ELECTRIC)));
        check("model: a plug-in hybrid", true, Aa.model(car(Car.PHEV)));
        check("no model: an EV without its capacity", false, Aa.model(new Car(Car.ELECTRIC, "", -1, "USA")));
        check("no model: a car that doesn't plug in", false, Aa.model(car(Car.GASOLINE)));

        check("an EV: the energy model and the fuel sensor", "[1, 10, 23, 6]", offered(Car.ELECTRIC, 1, 10));
        check("a plug-in hybrid: the energy model only", "[1, 10, 23]", offered(Car.PHEV, 1, 10));
        check("a plug-in hybrid keeps a fuel sensor the head unit offers", "[6, 23]", offered(Car.PHEV, 6));
        check("sensors already there are not added twice", "[6, 23]", offered(Car.ELECTRIC, 6, 23));
        check("only the energy model there", "[23, 6]", offered(Car.ELECTRIC, 23));
        check("only the fuel sensor there", "[6, 23]", offered(Car.ELECTRIC, 6));

        check("percent and range in km", "60 % 250 km low=false;", level(60000, 250, 0));
        check("half a percent rounds up", "61 % 250 km low=false;", level(60500, 250, 0));
        check("less rounds down, and the low flag is the car's", "20 % 80 km low=false;", level(20499, 80, 0));
        check("low battery", "20 % 80 km low=true;", level(20000, 80, 1));
        check("empty", "0 % 0 km low=true;", level(0, 0, 1));

        Fake ev = new Fake();
        Aa.Sender s = new Aa.Sender(ev, true);
        boolean sent = s.send(new byte[1], car(Car.ELECTRIC), values(60000, 250, 0));
        check("an EV is sent both", "true model;60 % 250 km low=false;", sent + " " + ev.got);

        Fake between = new Fake();
        sent = new Aa.Sender(between, true).send(null, car(Car.ELECTRIC), values(60000, 250, 0));
        check("between two models: the level only", "true 60 % 250 km low=false;", sent + " " + between.got);

        Fake phev = new Fake();
        sent = new Aa.Sender(phev, true).send(new byte[1], car(Car.PHEV), values(60000, 40, 0));
        check("a plug-in hybrid is sent the model only", "true model;", sent + " " + phev.got);

        Fake noLevel = new Fake();
        noLevel.fails = "level";
        sent = new Aa.Sender(noLevel, true).send(new byte[1], car(Car.ELECTRIC), values(60000, 250, 0));
        check("the level fails: the model still counts as sent", "true model;", sent + " " + noLevel.got);

        Fake noModel = new Fake();
        noModel.fails = "model";
        String thrown = "nothing";
        try {
            new Aa.Sender(noModel, true).send(new byte[1], car(Car.ELECTRIC), values(60000, 250, 0));
        } catch (IllegalStateException e) {
            thrown = "retry";
        }
        check("the model fails: no level, and the sender retries", "retry ", thrown + " " + noModel.got);

        Fake over = new Fake();
        Aa.Sender ended = new Aa.Sender(over, true);
        ended.end();
        sent = ended.send(new byte[1], car(Car.ELECTRIC), values(60000, 250, 0));
        check("after the session: nothing", "false ", sent + " " + over.got);

        System.exit(fails == 0 ? 0 : 1);
    }
}
