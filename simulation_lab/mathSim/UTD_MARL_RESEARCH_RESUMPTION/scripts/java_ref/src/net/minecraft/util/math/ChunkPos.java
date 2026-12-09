package net.minecraft.util.math;

/** Minimal offline stub of the Minecraft ChunkPos used only to compile the reference harness. */
public class ChunkPos {
    public final int x;
    public final int z;

    public ChunkPos(int x, int z) {
        this.x = x;
        this.z = z;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof ChunkPos)) return false;
        ChunkPos p = (ChunkPos) o;
        return p.x == x && p.z == z;
    }

    @Override
    public int hashCode() {
        return x * 1664525 + z * 1013904223;
    }

    @Override
    public String toString() {
        return "[" + x + ", " + z + "]";
    }
}
