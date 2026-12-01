package com.utdmod.experiment.harness;

import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.*;

/**
 * A6 test 7 & 8: observation path must be read-only.
 *
 * <p>A4-remediation: {@link ServerHarnessObservationSource#observe} must not call
 * {@link com.utdmod.interpretation.InterpretationService#interpretWorld}, which
 * mutates intent-persistence counters and triggers logging.  The read-only path
 * reads from the {@link com.utdmod.interpretation.InterpretationService#get} cache
 * instead.
 *
 * <p>These tests verify the source file contract by reading the production source
 * directly.  This is a source-inspection test — it guards against regression where
 * someone re-introduces the stateful interpretWorld call.
 */
class ServerHarnessObservationReadOnlyTest {

  private static final String SOURCE_PATH =
      System.getProperty("user.dir") + "/src/main/java/com/utdmod/experiment/harness/ServerHarnessObservationSource.java";

  private String sourceText() throws Exception {
    Path path = Path.of(SOURCE_PATH);
    assertTrue(Files.exists(path),
        "Source file must exist at " + SOURCE_PATH
            + " — run tests from the project root");
    return Files.readString(path);
  }

  /**
   * A4/A6-7: the observe method must not call interpretWorld.
   *
   * <p>Regression: if the old interpretWorld call is restored, this test fails.
   */
  @Test
  void observeDoesNotCallInterpretWorld() throws Exception {
    String src = sourceText();
    // The Javadoc mentions interpretWorld in the context of "does not call interpretWorld"
    // so we need to check the actual method body, not the Javadoc.  The method body is
    // in the observe() method.  We look for a call pattern that is not inside a comment.
    // Simpler approach: the Javadoc explicitly says "does not call interpretWorld" — that's fine.
    // The actual code body should contain "InterpretationService.get" and NOT a bare
    // "interpretWorld(" call (the only occurrence of "interpretWorld" should be in comments).
    long interpretWorldInCode = src.lines()
        .filter(l -> l.contains("interpretWorld") && !l.trim().startsWith("//") && !l.trim().startsWith("*"))
        .count();
    assertEquals(0, interpretWorldInCode,
        "ServerHarnessObservationSource must not call interpretWorld outside of comments — "
            + "it must use InterpretationService.get (cache read) instead.  "
            + "interpretWorld mutates intent-persistence counters and triggers logging.");
  }

  /**
   * A4/A6-7: the observe method must use InterpretationService.get (cache read).
   *
   * <p>Regression: if the cache read is removed, observation has no semantic data.
   */
  @Test
  void observeUsesInterpretationServiceGet() throws Exception {
    String src = sourceText();
    assertTrue(src.contains("InterpretationService.get"),
        "ServerHarnessObservationSource must call InterpretationService.get "
            + "to read cached interpretation without side effects");
  }

  /**
   * A4/A6-8: the class Javadoc must document the read-only contract and the A4 fix.
   */
  @Test
  void classJavadocDocumentsReadOnlyContract() throws Exception {
    String src = sourceText();
    assertTrue(src.contains("read-only"),
        "Class Javadoc must describe the observation as read-only");
    assertTrue(src.contains("A4"),
        "Class Javadoc must reference the A4 remediation for traceability");
    assertTrue(src.contains("does not"),
        "Class Javadoc must state what observation does not do (e.g. does not advance persistence)");
  }
}
