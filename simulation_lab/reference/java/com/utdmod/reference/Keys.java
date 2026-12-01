package com.utdmod.reference;

/** Packed chunk keys for config maps (x in high 32 bits, z in low 32 bits). */
public final class Keys {
    private Keys() {}

    public static long of(int x, int z) {
        return ((long) x << 32) ^ (z & 0xffffffffL);
    }

    public static int x(long key) {
        return (int) (key >> 32);
    }

    public static int z(long key) {
        return (int) key;
    }
}
