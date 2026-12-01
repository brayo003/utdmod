package com.utdmod.reference;

import java.io.BufferedWriter;
import java.io.Closeable;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.function.Consumer;

/** Streaming, deterministic CSV writer. LF line endings, stable column order. */
public final class StepCsvWriter implements Consumer<StepRecord>, Closeable {
    private final Path file;
    private final BufferedWriter writer;

    public StepCsvWriter(Path file) throws IOException {
        this.file = file;
        Files.createDirectories(file.getParent());
        this.writer = Files.newBufferedWriter(file, StandardCharsets.UTF_8,
            StandardOpenOption.CREATE, StandardOpenOption.TRUNCATE_EXISTING,
            StandardOpenOption.WRITE);
        writeRow(StepRecord.header());
    }

    @Override
    public void accept(StepRecord record) {
        try {
            writeRow(record.row());
        } catch (IOException e) {
            throw new RuntimeException("failed writing " + file, e);
        }
    }

    private void writeRow(String[] cells) throws IOException {
        for (int i = 0; i < cells.length; i++) {
            if (i > 0) {
                writer.write(',');
            }
            writer.write(escape(cells[i]));
        }
        writer.write('\n');
    }

    private static String escape(String value) {
        if (value == null) {
            return "";
        }
        boolean quote = value.indexOf(',') >= 0 || value.indexOf('"') >= 0
            || value.indexOf('\n') >= 0 || value.indexOf('\r') >= 0;
        if (!quote) {
            return value;
        }
        return '"' + value.replace("\"", "\"\"") + '"';
    }

    public String sha256() throws IOException {
        return Hashing.sha256(file);
    }

    @Override
    public void close() throws IOException {
        writer.flush();
        writer.close();
    }
}
