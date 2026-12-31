package android.util;

/** Test only: the SDK's android.jar throws from every method. */
public class Log {
    public static int i(String tag, String s) { return 0; }
    public static int e(String tag, String s) { return 0; }
    public static int e(String tag, String s, Throwable t) { return 0; }
    public static String getStackTraceString(Throwable t) { return String.valueOf(t); }
}
