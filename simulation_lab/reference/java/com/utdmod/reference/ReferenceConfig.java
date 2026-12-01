package com.utdmod.reference;

import com.utdmod.tension.AspectType;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * Repeatable, configuration-file driven experiment definition.
 *
 * <p>Format is line oriented ({@code key = value}); keys may repeat for schedules:
 * <pre>
 * experiment.id = phase1-smoke-single
 * experiment.family = PHASE1
 * experiment.class = CLASS_A
 * grid.width = 1
 * grid.height = 1
 * grid.loaded = all
 * initial.materialize = loaded
 * initial.default = 0,0,0,0,0.5
 * ticks = 20
 * integration.every = 5
 * snapshot.mode = integration
 * modal.enabled = false
 * input = 10,0,0,MINING_STONE
 * input.range = 20,60,4,0,0,WALK
 * aspect = 10,0,0,EXTRACTIVE,0.08
 * </pre>
 */
public final class ReferenceConfig {
    public static final class ExtraAspect {
        public final long tick;
        public final int chunkX;
        public final int chunkZ;
        public final AspectType aspect;
        public final double value;

        ExtraAspect(long tick, int chunkX, int chunkZ, AspectType aspect, double value) {
            this.tick = tick;
            this.chunkX = chunkX;
            this.chunkZ = chunkZ;
            this.aspect = aspect;
            this.value = value;
        }
    }

    public final String experimentId;
    public final String family;
    public final String experimentClass;
    public final int width;
    public final int height;
    public final boolean allLoaded;
    public final Set<Long> loadedKeys;
    public final boolean materializeLoaded;
    public final double[] defaultInitial;
    public final Map<Long, double[]> initialCells;
    public final Map<Long, double[]> initialTimers;
    public final long totalTicks;
    public final int integrationEvery;
    public final String snapshotMode;
    public final boolean modalEnabled;
    public final Path outputDir;
    public final List<ScheduledInput> schedule;
    public final Map<Long, List<ExtraAspect>> extraAspects;

    private ReferenceConfig(String experimentId, String family, String experimentClass,
                            int width, int height, boolean allLoaded, Set<Long> loadedKeys,
                            boolean materializeLoaded, double[] defaultInitial,
                            Map<Long, double[]> initialCells, Map<Long, double[]> initialTimers,
                            long totalTicks, int integrationEvery, String snapshotMode,
                            boolean modalEnabled, Path outputDir, List<ScheduledInput> schedule,
                            Map<Long, List<ExtraAspect>> extraAspects) {
        this.experimentId = experimentId;
        this.family = family;
        this.experimentClass = experimentClass;
        this.width = width;
        this.height = height;
        this.allLoaded = allLoaded;
        this.loadedKeys = loadedKeys;
        this.materializeLoaded = materializeLoaded;
        this.defaultInitial = defaultInitial;
        this.initialCells = initialCells;
        this.initialTimers = initialTimers;
        this.totalTicks = totalTicks;
        this.integrationEvery = integrationEvery;
        this.snapshotMode = snapshotMode;
        this.modalEnabled = modalEnabled;
        this.outputDir = outputDir;
        this.schedule = schedule;
        this.extraAspects = extraAspects;
    }

    public boolean isLoaded(int x, int z) {
        return allLoaded || loadedKeys.contains(Keys.of(x, z));
    }

    public boolean inBounds(int x, int z) {
        return x >= 0 && z >= 0 && x < width && z < height;
    }

    public static ReferenceConfig load(Path file) throws IOException {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        return parse(Files.readAllLines(file, StandardCharsets.UTF_8), root);
    }

    public static ReferenceConfig load(Path file, Path repoRoot) throws IOException {
        return parse(Files.readAllLines(file, StandardCharsets.UTF_8), repoRoot);
    }

    public static ReferenceConfig parse(List<String> lines, Path baseDir) {
        Map<String, List<String>> raw = new LinkedHashMap<>();
        for (String rawLine : lines) {
            String line = rawLine;
            int comment = line.indexOf('#');
            if (comment >= 0) {
                line = line.substring(0, comment);
            }
            line = line.trim();
            if (line.isEmpty()) {
                continue;
            }
            int eq = line.indexOf('=');
            if (eq <= 0) {
                throw new IllegalArgumentException("malformed config line: " + rawLine);
            }
            String key = line.substring(0, eq).trim();
            String value = line.substring(eq + 1).trim();
            raw.computeIfAbsent(key, k -> new ArrayList<>()).add(value);
        }

        String id = scalar(raw, "experiment.id", "unnamed");
        String family = scalar(raw, "experiment.family", "PHASE1");
        String experimentClass = scalar(raw, "experiment.class", "CLASS_A");
        int width = integer(raw, "grid.width", 1);
        int height = integer(raw, "grid.height", 1);
        if (width < 1 || height < 1) {
            throw new IllegalArgumentException("grid.width/height must be >= 1");
        }

        String loadedValue = scalar(raw, "grid.loaded", "all");
        boolean allLoaded = "all".equalsIgnoreCase(loadedValue);
        Set<Long> loadedKeys = new LinkedHashSet<>();
        if (!allLoaded) {
            for (String token : loadedValue.split(";")) {
                String t = token.trim();
                if (t.isEmpty()) continue;
                int[] xy = ints(t, 2);
                requireInBounds(xy[0], xy[1], width, height, "grid.loaded");
                loadedKeys.add(Keys.of(xy[0], xy[1]));
            }
        }

        double[] defaultInitial = null;
        if (raw.containsKey("initial.default")) {
            double[] v = doubles(scalar(raw, "initial.default", ""), 5);
            defaultInitial = new double[] {v[0], v[1], v[2], v[3], v[4]};
        }
        String materializeMode = scalar(raw, "initial.materialize",
            defaultInitial == null ? "explicit" : "loaded");
        if (!List.of("loaded", "explicit", "none").contains(materializeMode)) {
            throw new IllegalArgumentException("initial.materialize must be loaded|explicit|none");
        }
        boolean materializeLoaded = "loaded".equals(materializeMode);

        Map<Long, double[]> initialCells = new LinkedHashMap<>();
        for (String value : all(raw, "initial.cell")) {
            double[] v = doubles(value, 7);
            int x = (int) v[0];
            int z = (int) v[1];
            requireInBounds(x, z, width, height, "initial.cell");
            initialCells.put(Keys.of(x, z),
                new double[] {v[2], v[3], v[4], v[5], v[6]});
        }

        Map<Long, double[]> initialTimers = new LinkedHashMap<>();
        for (String value : all(raw, "initial.timers")) {
            double[] v = doubles(value, 6);
            int x = (int) v[0];
            int z = (int) v[1];
            requireInBounds(x, z, width, height, "initial.timers");
            double flow = v.length > 6 ? v[6] : 0.0;
            initialTimers.put(Keys.of(x, z),
                new double[] {v[2], v[3], v[4], v[5], flow});
        }

        long totalTicks = integer(raw, "ticks", 20);
        int integrationEvery = integer(raw, "integration.every", 5);
        if (integrationEvery < 1) {
            throw new IllegalArgumentException("integration.every must be >= 1");
        }
        String snapshotMode = scalar(raw, "snapshot.mode", "integration");
        if (!List.of("integration", "tick", "both", "none").contains(snapshotMode)) {
            throw new IllegalArgumentException("snapshot.mode must be integration|tick|both|none");
        }
        boolean modalEnabled = bool(raw, "modal.enabled", false);
        Path outputDir = Path.of(scalar(raw, "output.dir",
            "simulation_lab/reference/reports/run_" + id));
        if (!outputDir.isAbsolute() && baseDir != null) {
            // Resolve relative to the repository root, not the config directory.
            // The runner passes the repo root as baseDir.
            outputDir = baseDir.resolve(outputDir);
        }

        List<ScheduledInput> schedule = new ArrayList<>();
        for (String value : all(raw, "input")) {
            schedule.add(parseInput(value, width, height, false));
        }
        for (String value : all(raw, "input.range")) {
            String[] p = value.split(",");
            if (p.length < 6) {
                throw new IllegalArgumentException(
                    "input.range must be start,end,interval,x,z,TYPE[,magnitude[,blockId]]: " + value);
            }
            long start = Long.parseLong(p[0].trim());
            long end = Long.parseLong(p[1].trim());
            long interval = Math.max(1, Long.parseLong(p[2].trim()));
            int x = Integer.parseInt(p[3].trim());
            int z = Integer.parseInt(p[4].trim());
            requireInBounds(x, z, width, height, "input.range");
            InputType type = InputType.valueOf(p[5].trim());
            double magnitude = p.length > 6 ? Double.parseDouble(p[6].trim()) : Double.NaN;
            String blockId = p.length > 7 ? p[7].trim() : null;
            for (long tick = start; tick <= end; tick += interval) {
                schedule.add(new ScheduledInput(tick, x, z, type, magnitude, blockId));
            }
        }
        for (String value : all(raw, "input.series")) {
            String[] p = value.split(",");
            if (p.length < 6) {
                throw new IllegalArgumentException(
                    "input.series must be start,count,interval,x,z,TYPE[,magnitude[,blockId]]: " + value);
            }
            long start = Long.parseLong(p[0].trim());
            long count = Long.parseLong(p[1].trim());
            long interval = Math.max(1, Long.parseLong(p[2].trim()));
            int x = Integer.parseInt(p[3].trim());
            int z = Integer.parseInt(p[4].trim());
            requireInBounds(x, z, width, height, "input.series");
            InputType type = InputType.valueOf(p[5].trim());
            double magnitude = p.length > 6 ? Double.parseDouble(p[6].trim()) : Double.NaN;
            String blockId = p.length > 7 ? p[7].trim() : null;
            for (long i = 0; i < count; i++) {
                schedule.add(new ScheduledInput(start + i * interval, x, z, type, magnitude, blockId));
            }
        }
        schedule.sort((a, b) -> Long.compare(a.tick, b.tick));

        Map<Long, List<ExtraAspect>> extraAspects = new LinkedHashMap<>();
        for (String value : all(raw, "aspect")) {
            String[] parts = value.split(",");
            if (parts.length != 5) {
                throw new IllegalArgumentException("aspect must be tick,x,z,ASPECT,value: " + value);
            }
            long tick = Long.parseLong(parts[0].trim());
            int x = Integer.parseInt(parts[1].trim());
            int z = Integer.parseInt(parts[2].trim());
            requireInBounds(x, z, width, height, "aspect");
            AspectType aspect = AspectType.fromId(parts[3].trim());
            if (aspect == null) {
                throw new IllegalArgumentException("unknown aspect: " + parts[3]);
            }
            double amount = Double.parseDouble(parts[4].trim());
            extraAspects.computeIfAbsent(Keys.of(x, z), k -> new ArrayList<>())
                .add(new ExtraAspect(tick, x, z, aspect, amount));
        }

        return new ReferenceConfig(id, family, experimentClass, width, height, allLoaded,
            loadedKeys, materializeLoaded, defaultInitial, initialCells, initialTimers,
            totalTicks, integrationEvery, snapshotMode, modalEnabled, outputDir,
            List.copyOf(schedule), extraAspects);
    }

    private static ScheduledInput parseInput(String value, int width, int height, boolean unused) {
        String[] p = value.split(",");
        if (p.length < 4) {
            throw new IllegalArgumentException("input must be tick,x,z,TYPE[,magnitude[,blockId]]: " + value);
        }
        long tick = Long.parseLong(p[0].trim());
        int x = Integer.parseInt(p[1].trim());
        int z = Integer.parseInt(p[2].trim());
        requireInBounds(x, z, width, height, "input");
        InputType type = InputType.valueOf(p[3].trim());
        double magnitude = p.length > 4 ? Double.parseDouble(p[4].trim()) : Double.NaN;
        String blockId = p.length > 5 ? p[5].trim() : null;
        return new ScheduledInput(tick, x, z, type, magnitude, blockId);
    }

    private static void requireInBounds(int x, int z, int width, int height, String where) {
        if (x < 0 || z < 0 || x >= width || z >= height) {
            throw new IllegalArgumentException(where + " outside grid: " + x + "," + z);
        }
    }

    private static String scalar(Map<String, List<String>> raw, String key, String fallback) {
        List<String> values = raw.get(key);
        return values == null || values.isEmpty() ? fallback : values.get(values.size() - 1);
    }

    private static int integer(Map<String, List<String>> raw, String key, int fallback) {
        String value = scalar(raw, key, Integer.toString(fallback));
        return Integer.parseInt(value.trim());
    }

    private static boolean bool(Map<String, List<String>> raw, String key, boolean fallback) {
        String value = scalar(raw, key, Boolean.toString(fallback));
        return Boolean.parseBoolean(value.trim());
    }

    private static List<String> all(Map<String, List<String>> raw, String key) {
        return raw.getOrDefault(key, List.of());
    }

    private static double[] doubles(String value, int expected) {
        String[] parts = value.split(",");
        if (parts.length < expected) {
            throw new IllegalArgumentException("expected " + expected + " values: " + value);
        }
        double[] out = new double[parts.length];
        for (int i = 0; i < parts.length; i++) {
            out[i] = Double.parseDouble(parts[i].trim());
        }
        return out;
    }

    private static int[] ints(String value, int expected) {
        String[] parts = value.split(",");
        if (parts.length != expected) {
            throw new IllegalArgumentException("expected " + expected + " ints: " + value);
        }
        int[] out = new int[expected];
        for (int i = 0; i < expected; i++) {
            out[i] = Integer.parseInt(parts[i].trim());
        }
        return out;
    }

    private static boolean valueHas(String value, int index) {
        return value.split(",").length > index;
    }

    private static String scalarAt(String value, int index) {
        return value.split(",")[index].trim();
    }

    private static double scalarDoubleAt(String value, int index) {
        return Double.parseDouble(scalarAt(value, index));
    }

    public String describe() {
        return String.format(Locale.ROOT,
            "%s [%s/%s] grid=%dx%d ticks=%d every=%d modal=%s",
            experimentId, family, experimentClass, width, height, totalTicks,
            integrationEvery, modalEnabled);
    }
}
