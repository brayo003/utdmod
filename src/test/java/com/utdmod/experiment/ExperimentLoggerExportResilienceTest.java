package com.utdmod.experiment;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Comparator;
import java.util.stream.Stream;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression coverage for shutdown export durability.
 *
 * <p>The S3-B final-gate attempt logged {@code Failed to export metadata/configuration/build
 * info/...} because the run directory had been removed while the server was still running. The
 * export path now re-creates the directory and skips cleanly when no session is active.
 */
class ExperimentLoggerExportResilienceTest {

    @TempDir
    Path tempDir;

    @AfterEach
    void tearDown() {
        System.clearProperty("utd.campaign.id");
        System.clearProperty("utd.campaign.stage");
        System.clearProperty("utd.campaign.criterion");
        System.clearProperty("utd.campaign.run_label");
        ExperimentLogger.resetForTests();
    }

    @Test
    void shutdownExportsAreRecreatedWhenRunDirectoryWasRemoved() throws Exception {
        Path root = tempDir.resolve("logs");
        ExperimentLogger.setLogRootForTests(root);
        ExperimentLogger.reinitializeForWorldLoad(null);
        Path experimentDir = Path.of(ExperimentLogger.getExperimentDir());
        assertTrue(Files.isDirectory(experimentDir), "session directory should exist after init");

        deleteRecursively(experimentDir);

        assertDoesNotThrow(() -> ExperimentLogger.logRunEnd(null, 0L, "server_stop"));

        assertTrue(Files.isRegularFile(experimentDir.resolve("metadata.json")),
            "metadata export must be recreated after the directory disappeared");
        assertTrue(Files.isRegularFile(experimentDir.resolve("summary.json")));
        assertTrue(Files.isRegularFile(experimentDir.resolve("configuration.json")));
        assertTrue(Files.isRegularFile(experimentDir.resolve("build.txt")));
        assertTrue(Files.isRegularFile(experimentDir.resolve("manifest.txt")));
        assertTrue(Files.isRegularFile(experimentDir.resolve("cover_sheet.txt")));
    }

    @Test
    void campaignContextIsRecordedOnlyWhenSupplied() throws Exception {
        System.setProperty("utd.campaign.id", "campaign-2026-11");
        System.setProperty("utd.campaign.stage", "S3");
        System.setProperty("utd.campaign.criterion", "S3-B");

        Path root = tempDir.resolve("logs");
        ExperimentLogger.setLogRootForTests(root);
        ExperimentLogger.reinitializeForWorldLoad(null);
        Path experimentDir = Path.of(ExperimentLogger.getExperimentDir());
        ExperimentLogger.logRunEnd(null, 0L, "server_stop");

        String metadata = Files.readString(experimentDir.resolve("metadata.json"), StandardCharsets.UTF_8);
        assertTrue(metadata.contains("\"campaign\""), metadata);
        assertTrue(metadata.contains("campaign-2026-11"), metadata);
        assertTrue(metadata.contains("S3-B"), metadata);
    }

    private static void deleteRecursively(Path root) throws IOException {
        if (!Files.exists(root)) {
            return;
        }
        try (Stream<Path> stream = Files.walk(root)) {
            for (Path path : stream.sorted(Comparator.reverseOrder()).toList()) {
                Files.deleteIfExists(path);
            }
        }
    }
}
