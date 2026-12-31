package com.google.android.projection.protocol;

/** Compile-only: HKMC_GPM's class. */
public class SensorSource {
    public void reportDiagnosticsData(byte[] b) {}

    /** the native call Aa makes by reflection; the head unit's returns its result and nothing overrides it */
    private int nativeReportFuelData(boolean hasLevel, int level, boolean hasRange, int range, boolean hasLow, boolean low) {
        fuel(hasLevel, level, hasRange, range, hasLow, low);
        return 0;
    }

    /** for aatest only: what nativeReportFuelData was given */
    protected void fuel(boolean hasLevel, int level, boolean hasRange, int range, boolean hasLow, boolean low) {}
}
