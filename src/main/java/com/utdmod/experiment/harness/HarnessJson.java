package com.utdmod.experiment.harness;

import java.util.Map;

/**
 * Minimal deterministic JSON writer for harness records.
 *
 * <p>Deliberately dependency-free: the harness ships no JSON library, and Gson would be the only
 * other option but adds a transitive surface for a single output path. Supports {@code Map},
 * {@code Iterable}, {@code String}, {@code Number}, {@code Boolean} and {@code null}.
 */
public final class HarnessJson {

  private HarnessJson() {}

  public static String write(Object value) {
    StringBuilder sb = new StringBuilder();
    write(value, sb, 0);
    return sb.toString();
  }

  private static void write(Object value, StringBuilder sb, int indent) {
    if (value == null) {
      sb.append("null");
    } else if (value instanceof Map<?, ?> map) {
      writeMap(map, sb, indent);
    } else if (value instanceof Iterable<?> it) {
      writeIterable(it, sb, indent);
    } else if (value instanceof String s) {
      writeString(s, sb);
    } else if (value instanceof Boolean || value instanceof Integer || value instanceof Long) {
      sb.append(value);
    } else if (value instanceof Number n) {
      double d = n.doubleValue();
      if (Double.isNaN(d) || Double.isInfinite(d)) {
        sb.append("null");
      } else {
        sb.append(n);
      }
    } else {
      writeString(value.toString(), sb);
    }
  }

  private static void writeMap(Map<?, ?> map, StringBuilder sb, int indent) {
    if (map.isEmpty()) {
      sb.append("{}");
      return;
    }
    sb.append("{\n");
    int i = 0;
    for (Map.Entry<?, ?> e : map.entrySet()) {
      indent(sb, indent + 1);
      writeString(String.valueOf(e.getKey()), sb);
      sb.append(": ");
      write(e.getValue(), sb, indent + 1);
      if (++i < map.size()) {
        sb.append(',');
      }
      sb.append('\n');
    }
    indent(sb, indent);
    sb.append('}');
  }

  private static void writeIterable(Iterable<?> it, StringBuilder sb, int indent) {
    java.util.Iterator<?> iter = it.iterator();
    if (!iter.hasNext()) {
      sb.append("[]");
      return;
    }
    sb.append("[\n");
    boolean first = true;
    while (iter.hasNext()) {
      if (!first) {
        sb.append(",\n");
      }
      first = false;
      indent(sb, indent + 1);
      write(iter.next(), sb, indent + 1);
    }
    sb.append('\n');
    indent(sb, indent);
    sb.append(']');
  }

  private static void writeString(String s, StringBuilder sb) {
    sb.append('"');
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      switch (c) {
        case '"' -> sb.append("\\\"");
        case '\\' -> sb.append("\\\\");
        case '\n' -> sb.append("\\n");
        case '\r' -> sb.append("\\r");
        case '\t' -> sb.append("\\t");
        default -> {
          if (c < 0x20) {
            sb.append(String.format("\\u%04x", (int) c));
          } else {
            sb.append(c);
          }
        }
      }
    }
    sb.append('"');
  }

  private static void indent(StringBuilder sb, int level) {
    for (int i = 0; i < level; i++) {
      sb.append("  ");
    }
  }
}
